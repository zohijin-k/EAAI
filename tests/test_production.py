"""STEP 14: 프로덕션 준비성 테스트 (health/ready, 캐시 계층, single-flight,
타임아웃, rate limit, CORS, 환경변수 폴백, 비밀 미노출)."""

import threading
import time

import pytest
from fastapi.testclient import TestClient

import main
from services.adapters import ksure_adapter as ka


SAMPLE = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}

FAKE_ITEMS = [
    {"ctryNm": "베트남", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI2"},
    {"ctryNm": "미국", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI3"},
]


@pytest.fixture(autouse=True)
def _mock_mode(monkeypatch):
    # 기본은 mock 모드 + 웜업 비활성 (테스트가 외부 호출/웜업 스레드에 의존하지 않도록)
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    ka.reset_caches()
    main._rate_state.clear()
    yield
    ka.reset_caches()
    main._rate_state.clear()


@pytest.fixture
def client():
    with TestClient(main.app) as c:
        yield c


# ── health / ready ──────────────────────────────────────────────
def test_health_fast_and_schema(client):
    t = time.time()
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "EAAI"
    assert "version" in body and "uptime_seconds" in body
    assert (time.time() - t) < 1.0  # 즉시 응답


def test_health_never_calls_external(client, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("health must not call K-SURE")
    monkeypatch.setattr(ka, "_fetch_ksure_page", boom)
    assert client.get("/api/health").status_code == 200


def test_ready_schema(client):
    r = client.get("/api/ready")
    assert r.status_code == 200
    body = r.json()
    for key in ["status", "backend", "public_data_mode", "ai_mode", "ksure", "uptime_seconds"]:
        assert key in body
    assert body["ksure"]["state"] in ("live", "cached", "mock", "warming", "unavailable")


def test_ready_does_not_trigger_scan(client, monkeypatch):
    called = {"n": 0}
    def counting_page(*a, **k):
        called["n"] += 1
        return {}
    monkeypatch.setattr(ka, "_fetch_ksure_page", counting_page)
    client.get("/api/ready")
    assert called["n"] == 0  # readiness 는 절대 스캔하지 않는다


# ── analyze ─────────────────────────────────────────────────────
def test_analyze_recommendation_equals_top1(client):
    r = client.post("/api/analyze-export", json=SAMPLE)
    assert r.status_code == 200
    d = r.json()
    assert d["recommended_country"] == d["country_scores"][0]["country"]
    assert d["country_scores"][0]["export_suitability_score"] == max(
        c["export_suitability_score"] for c in d["country_scores"]
    )


def test_repeated_requests_stable(client):
    outs = [client.post("/api/analyze-export", json=SAMPLE).json()["recommended_country"] for _ in range(3)]
    assert len(set(outs)) == 1


def test_request_id_header(client):
    r = client.post("/api/analyze-export", json=SAMPLE)
    assert r.headers.get("X-Request-ID")


def test_no_secret_in_response(client, monkeypatch):
    monkeypatch.setenv("KSURE_API_KEY", "SUPER_SECRET_VALUE_123")
    r = client.post("/api/analyze-export", json=SAMPLE)
    assert "SUPER_SECRET_VALUE_123" not in r.text
    assert "SUPER_SECRET_VALUE_123" not in client.get("/api/ready").text


def test_invalid_payload_returns_422(client):
    r = client.post("/api/analyze-export", json={"industry": "food"})
    assert r.status_code == 422  # pydantic 검증


# ── rate limit ──────────────────────────────────────────────────
def test_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    main._rate_state.clear()
    codes = [client.post("/api/analyze-export", json=SAMPLE).status_code for _ in range(5)]
    assert 429 in codes
    assert codes.count(200) <= 3


def test_health_not_rate_limited(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    main._rate_state.clear()
    codes = [client.get("/api/health").status_code for _ in range(10)]
    assert all(c == 200 for c in codes)


# ── CORS 파싱 ───────────────────────────────────────────────────
def test_cors_origin_parsing(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.vercel.app, https://b.com , *")
    origins = main._allowed_origins()
    assert "https://a.vercel.app" in origins
    assert "https://b.com" in origins
    assert "*" not in origins  # credentials 와 함께 와일드카드 금지

    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    assert main._allowed_origins() == ["http://localhost:5173", "http://127.0.0.1:5173"]


# ── 환경변수 폴백 ────────────────────────────────────────────────
def test_invalid_env_uses_default(monkeypatch):
    monkeypatch.setenv("KSURE_CACHE_TTL_SECONDS", "not-a-number")
    assert ka._cache_ttl() == ka._DATASET_CACHE_TTL_SECONDS
    monkeypatch.setenv("KSURE_MAX_PAGES", "-5")
    assert ka._cfg_int("KSURE_MAX_PAGES", 10, 1, 50) == 10


# ── 캐시 계층 / single-flight / bounded timeout ─────────────────
@pytest.fixture
def real_key(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "dummy")
    ka.reset_caches()
    yield
    ka.reset_caches()


def _ok_page(*_a, **_k):
    return {"response": {"header": {"resultCode": "00"},
                         "body": {"items": {"item": FAKE_ITEMS}, "totalCount": len(FAKE_ITEMS)}}}


def test_stale_immediate_return_and_bg_refresh(real_key, monkeypatch):
    # 1) 성공으로 최근 캐시 채우기
    monkeypatch.setattr(ka, "_fetch_ksure_page", _ok_page)
    items, meta = ka.get_dataset()
    assert meta["status"] == "live"
    # 2) fresh 만료시키고 조회하면 stale(cached) 이 즉시 반환되어야 한다
    ka._dataset_cache["fetched_at"] = 0.0
    slow_calls = {"n": 0}
    def slow_page(*a, **k):
        slow_calls["n"] += 1
        time.sleep(0.3)
        return _ok_page()
    monkeypatch.setattr(ka, "_fetch_ksure_page", slow_page)
    t = time.time()
    items2, meta2 = ka.get_dataset()
    elapsed = time.time() - t
    assert meta2["status"] == "cached"          # stale-while-revalidate
    assert meta2["is_stale"] is True
    assert elapsed < 0.2                          # 느린 재조회를 기다리지 않음
    time.sleep(0.6)                               # 백그라운드 갱신 완료 대기


def test_single_flight_cold_fetch(real_key, monkeypatch):
    calls = {"pages": 0}
    def counting_page(api_key, page_number):
        calls["pages"] += 1
        time.sleep(0.2)
        return _ok_page()
    monkeypatch.setattr(ka, "_fetch_ksure_page", counting_page)

    results = []
    def worker():
        results.append(ka.get_dataset()[1]["status"])
    threads = [threading.Thread(target=worker) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # single-flight: 콜드 조회는 리더 1회만 외부 호출 (page1 1회).
    # 리더는 live, 나머지는 대기 없이 즉시 반환(live 또는 mock).
    assert calls["pages"] == 1
    assert "live" in results
    assert all(s in ("live", "mock") for s in results)


def test_bounded_scan_timeout(real_key, monkeypatch):
    monkeypatch.setenv("KSURE_TOTAL_TIMEOUT_SECONDS", "3")
    monkeypatch.setenv("KSURE_MAX_PAGES", "20")
    def slow_full_page(api_key, page_number):
        time.sleep(1.0)
        # 서버가 한 요청에 100행만 주는 2,000행 데이터 -> 20페이지로 나눠 받으려 하지만 total timeout 으로 중단
        return {"response": {"header": {"resultCode": "00"},
                             "body": {"items": {"item": [{"ctryNm": "x", "riskIdx": "RI3"}] * 100},
                                      "totalCount": 2000}}}
    monkeypatch.setattr(ka, "_fetch_ksure_page", slow_full_page)
    t = time.time()
    scan = ka._scan_pages(time.time())
    elapsed = time.time() - t
    assert elapsed < 8  # total timeout(3s) 근처에서 중단, 무한 스캔 아님
    assert scan["complete"] is False and scan["incomplete_reason"] == "budget_exhausted"


def test_warmup_skips_without_key(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.delenv("KSURE_API_KEY", raising=False)
    out = ka.warm_up_cache()
    assert out["warming"] is False


def test_startup_warmup_failure_does_not_crash(monkeypatch):
    # 웜업이 예외를 던져도 앱 startup 이 죽지 않아야 한다
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "true")
    monkeypatch.setattr(ka, "warm_up_cache", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    with TestClient(main.app) as c:
        assert c.get("/api/health").status_code == 200
