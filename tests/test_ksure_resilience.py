"""K-SURE 외부 API 장애 대응 테스트 (로컬 모의 서버 사용, 전부 합성 데이터).

실제 K-SURE 로는 요청을 보내지 않는다. scripts/mock_ksure_server.py 를 127.0.0.1 의
8100~8199 포트에 띄우고 ksure_adapter.KSURE_RISK_INDEX_URL 을 그쪽으로 돌린다.
"""

import os
import socket
import sys
import time

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

import main  # noqa: E402
from mock_ksure_server import MockKsureServer  # noqa: E402
from services.adapters import ksure_adapter as ka  # noqa: E402

SAMPLE = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}


def _free_port(start: int = 8160, end: int = 8199) -> int:
    for port in range(start, end + 1):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    pytest.skip("8160-8199 사이에 빈 포트가 없음")


@pytest.fixture(scope="module")
def mock_server():
    server = MockKsureServer(_free_port()).start()
    yield server
    server.stop()


@pytest.fixture
def upstream(mock_server, monkeypatch):
    monkeypatch.setattr(ka, "KSURE_RISK_INDEX_URL", mock_server.url)
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "synthetic-test-key")
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    monkeypatch.setenv("KSURE_CONNECT_TIMEOUT_SECONDS", "1")
    monkeypatch.setenv("KSURE_READ_TIMEOUT_SECONDS", "5")
    monkeypatch.setenv("KSURE_MAX_RETRIES", "2")
    monkeypatch.setenv("KSURE_FAILURE_COOLDOWN_SECONDS", "60")
    mock_server.set(mode="ok", latency_ms=0, hang_seconds=10)
    mock_server.reset_counts()
    ka.reset_caches()
    main._rate_state.clear()
    yield mock_server
    mock_server.set(mode="ok", latency_ms=0)
    ka.reset_caches()


def test_ok_fetches_whole_dataset_in_one_request_then_caches(upstream):
    items, meta = ka.get_dataset()
    assert meta["status"] == "live"
    # 1000행 데이터: 첫 요청(numOfRows=1000)이 totalCount 와 같아 1회로 끝난다(예전: 100행 x 8페이지 후 조기 종료)
    assert upstream.calls == 1 and upstream.requested_rows == [1000]
    assert len(items) == 1000
    ka.get_dataset()
    assert upstream.calls == 1  # TTL 캐시 hit: 추가 호출 없음


@pytest.mark.parametrize("mode,kind", [
    ("http401", "auth"),
    ("quota", "quota"),
    ("malformed", "malformed"),
])
def test_non_retryable_failure_is_one_call_then_cooldown(upstream, mode, kind):
    upstream.set(mode=mode)
    items, meta = ka.get_dataset()
    assert items == [] and meta["status"] == "mock"
    assert meta["fallback_reason"] == "cold_fetch_failed"
    assert upstream.calls == 1                      # 재시도·다음 페이지 없음
    assert ka.get_cache_status()["last_failure_kind"] == kind

    # 쿨다운 중에는 외부 호출 없이 즉시 mock
    items, meta = ka.get_dataset()
    assert meta["fallback_reason"] == "upstream_cooldown"
    assert upstream.calls == 1


def test_rate_limited_respects_retry_after(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_FAILURE_COOLDOWN_SECONDS", "1")
    upstream.set(mode="http429")  # 모의 서버는 Retry-After: 7 을 보낸다
    ka.get_dataset()
    assert upstream.calls == 1
    status = ka.get_cache_status()
    assert status["last_failure_kind"] == "rate_limited"
    assert status["cooldown_remaining_seconds"] >= 5   # 기본 1초보다 Retry-After(7초)를 따른다


def test_server_error_is_retried_but_scan_stops(upstream, monkeypatch):
    upstream.set(mode="http500")
    ka.get_dataset()
    # page 1 에서 3번(최초 + 재시도 2) 시도하고 page 2 이후로 넘어가지 않는다
    assert upstream.calls == 3
    assert ka.get_cache_status()["last_failure_kind"] == "http_5xx"


def test_hanging_upstream_bounded_by_cold_budget(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_COLD_TOTAL_TIMEOUT_SECONDS", "3")
    upstream.set(mode="hang", hang_seconds=10)
    started = time.time()
    items, meta = ka.get_dataset()
    elapsed = time.time() - started
    assert meta["status"] == "mock"
    assert elapsed < 4.5  # read timeout(5s) x 3회가 아니라 콜드 예산(3s) 근처에서 끝난다


def test_analyze_during_outage_makes_at_most_one_scan(upstream):
    upstream.set(mode="http401")
    with TestClient(main.app) as client:
        r = client.post("/api/analyze-export", json=SAMPLE)
        assert r.status_code == 200
        ksure = r.json()["data_sources"][0]
        assert ksure["data_status"] == "mock"
        assert ksure["mode"] == "mock"
        # 후보 4개국이 각자 콜드 조회를 다시 하지 않는다 (이전 구현: 요청당 수십 회)
        assert upstream.calls == 1
        r2 = client.post("/api/analyze-export", json=SAMPLE)
        assert r2.status_code == 200
        assert upstream.calls == 1


def test_recovers_after_cooldown(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_FAILURE_COOLDOWN_SECONDS", "1")
    upstream.set(mode="http500")
    ka.get_dataset()
    upstream.set(mode="ok")
    time.sleep(1.1)
    items, meta = ka.get_dataset()
    assert meta["status"] == "live"
    assert ka.get_cache_status()["last_failure_kind"] is None


def test_stale_cache_survives_outage_without_hammering(upstream, monkeypatch):
    ka.get_dataset()                      # live 확보 (8 calls)
    ka._dataset_cache["fetched_at"] = 0.0  # fresh 만료 -> stale 구간
    upstream.set(mode="http401")
    upstream.reset_counts()
    for _ in range(5):
        items, meta = ka.get_dataset()
        assert meta["status"] == "cached" and items
        time.sleep(0.05)
    deadline = time.time() + 3
    while ka._refresh_lock.locked() and time.time() < deadline:
        time.sleep(0.05)
    # 5번 요청했지만 백그라운드 갱신은 1번만, 그 1번도 page 1 한 번으로 끝난다
    assert upstream.calls == 1


def test_mid_scan_failure_is_not_served_as_live(monkeypatch):
    # 예전에는 중간 페이지가 실패해도 받은 행만으로 live 캐시를 만들었다. 이제 부분 데이터는 쓰지 않는다.
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "dummy")
    ka.reset_caches()
    first = [{"ctryNm": "베트남", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI2"}] * 1000

    def fake_page(api_key, page_number):
        if ka._scan_ctx.num_rows == 1000:
            return {"response": {"header": {"resultCode": "00"},
                                 "body": {"items": {"item": first}, "totalCount": 1994}}}
        ka._scan_ctx.failure = "http_5xx"
        return {}

    monkeypatch.setattr(ka, "_fetch_ksure_page", fake_page)
    items, meta = ka.get_dataset()
    assert items == [] and meta["status"] == "mock"
    status = ka.get_cache_status()
    assert status["last_scan"]["complete"] is False
    assert status["last_scan"]["rows_received"] == 1000 and status["last_scan"]["total_count"] == 1994
    assert "기존 캐시 유지" in status["last_error"]
    ka.reset_caches()

