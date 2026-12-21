"""실데이터/예시 데이터 구분, 출처·갱신 시점·캐시 상태 추적 검증."""

import re

import pytest
from fastapi.testclient import TestClient

import main
from services.adapters import ksure_adapter as ka

SAMPLE = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}

# 베트남·미국만 있는 합성 데이터 (일본·UAE 없음, 독일은 애초에 매핑 대상이 아님)
FAKE_ITEMS = [
    {"ctryNm": "베트남", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI2"},
    {"ctryNm": "미국", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI3"},
]
TZ_ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$")


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    monkeypatch.setenv("AI_MODE", "mock")
    ka.reset_caches()
    main._rate_state.clear()
    yield
    ka.reset_caches()


def _analyze():
    with TestClient(main.app) as client:
        r = client.post("/api/analyze-export", json=SAMPLE)
    assert r.status_code == 200
    return r.json()


def _by_name(body, name):
    return next(s for s in body["data_sources"] if s["name"].startswith(name))


def test_mock_mode_is_labelled_as_example_everywhere(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    body = _analyze()
    ksure = _by_name(body, "K-SURE")
    assert ksure["mode"] == "mock" and ksure["data_status"] == "mock"
    assert ksure["fallback_reason"] == "public_data_mode_mock"
    # 예전에는 예시 데이터에도 '지금 시각'이 last_updated 로 들어갔다
    assert ksure["last_updated"] is None and ksure["fetched_at"] is None
    for name in ("KOTRA", "EXIM"):
        src = _by_name(body, name)
        assert src["mode"] == "mock" and src["fallback_reason"] == "adapter_not_implemented"
        assert src["last_updated"] is None

    prov = body["provenance"]
    assert prov["public_data_mode"] == "mock"
    assert prov["ksure_dataset_sha256"] is None
    assert prov["ai_generated_fields"] == []
    assert "country_scores[].market_size" in prov["example_data_fields"]
    assert TZ_ISO.match(prov["generated_at"])
    for row in prov["country_risk_sources"]:
        assert row["risk_data_status"] == "mock"
        assert row["fallback_reason"] == "public_data_mode_mock"
        assert row["risk_index"] is None
    for score in body["country_scores"]:
        assert score["data_source"] == "mock"
        assert "데모 위험등급" in score["score_reason"]


def test_real_mode_labels_each_country_separately(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "dummy")
    monkeypatch.setattr(ka, "_fetch_ksure_page", lambda api_key, page_number: {
        "response": {"header": {"resultCode": "00"},
                     "body": {"items": {"item": FAKE_ITEMS}, "totalCount": len(FAKE_ITEMS)}}
    } if page_number == 1 else {})
    body = _analyze()
    prov = body["provenance"]
    rows = {r["country"]: r for r in prov["country_risk_sources"]}

    for country, row in rows.items():
        if country in ("Vietnam", "United States"):
            assert row["risk_data_status"] == "live"
            assert row["risk_index"] in ("RI2", "RI3")
            assert TZ_ISO.match(row["fetched_at"])
            assert row["fallback_reason"] is None
        elif country == "Germany":
            assert row["risk_data_status"] == "mock"
            assert row["fallback_reason"] == "country_not_mapped"
        else:  # Japan / UAE: 매핑은 되지만 데이터셋에 없음
            assert row["risk_data_status"] == "mock"
            assert row["fallback_reason"] == "country_not_in_dataset"

    # 점수표의 data_source 도 국가별 상태와 일치해야 한다 (예시 데이터를 K-SURE 로 표시하지 않음)
    for score in body["country_scores"]:
        expected = "K-SURE" if rows[score["country"]]["risk_data_status"] in ("live", "cached") else "mock"
        assert score["data_source"] == expected

    assert prov["ksure_dataset_sha256"] == ka.dataset_fingerprint(FAKE_ITEMS)
    ksure = _by_name(body, "K-SURE")
    if ksure["data_status"] == "live":
        assert ksure["last_updated"] == ksure["fetched_at"]


def test_real_mode_without_key_says_why(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.delenv("KSURE_API_KEY", raising=False)
    body = _analyze()
    assert {r["fallback_reason"] for r in body["provenance"]["country_risk_sources"]} <= {
        "no_api_key", "country_not_mapped"}
    assert _by_name(body, "K-SURE")["data_status"] == "mock"


def test_input_hash_tracks_input(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    with TestClient(main.app) as client:
        a = client.post("/api/analyze-export", json=SAMPLE).json()["provenance"]["input_sha256"]
        b = client.post("/api/analyze-export", json=dict(SAMPLE)).json()["provenance"]["input_sha256"]
        c = client.post("/api/analyze-export", json=dict(SAMPLE, product="ramen")).json()["provenance"]["input_sha256"]
    assert a == b != c


def test_dataset_fingerprint_is_order_and_content_sensitive():
    assert ka.dataset_fingerprint(FAKE_ITEMS) == ka.dataset_fingerprint([dict(i) for i in FAKE_ITEMS])
    changed = [dict(FAKE_ITEMS[0], riskIdx="RI5"), FAKE_ITEMS[1]]
    assert ka.dataset_fingerprint(changed) != ka.dataset_fingerprint(FAKE_ITEMS)
    assert ka.dataset_fingerprint([]) is None


def test_unmapped_country_reason(monkeypatch):
    from services import public_data_service
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "dummy")
    monkeypatch.setattr(ka, "_fetch_ksure_page", lambda api_key, page_number: (_ for _ in ()).throw(
        AssertionError("매핑되지 않은 국가는 외부 조회를 하지 않아야 한다")))
    risk = public_data_service.get_country_risk_data("Germany", industry="food", product="kimchi")
    assert risk["data_status"] == "mock" and risk["ksure_api_connected"] is False
    assert risk["fallback_reason"] == "country_not_mapped"


def test_kotra_exim_are_described_as_not_connected(monkeypatch):
    # KOTRA·EXIM 어댑터는 자리표시자다. 응답 문구가 '준비됨·연결됨'처럼 읽히면 안 된다.
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    body = _analyze()
    for name in ("KOTRA", "EXIM"):
        src = _by_name(body, name)
        assert src["status"] == "fallback"
        assert "미연동" in src["description"]
    kotra_exim_trace = [t for t in body["agent_trace"] if t.startswith(("KOTRA", "EXIM"))]
    assert len(kotra_exim_trace) == 2
    for line in kotra_exim_trace:
        assert "not connected" in line and "prepared" not in line


def _snapshot(grade):
    rows = [dict(ctryNm=name, biztypNm="식료품 제조업", biztypCd="10", riskIdx=grade)
            for name in ka.COUNTRY_NAME_MAP.values()]
    meta = ka._build_meta(123456, "live", 123455, False, None)
    return rows, dict(meta, dataset_sha256=ka.dataset_fingerprint(rows))


def test_refresh_is_visible_only_on_the_next_analysis(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    before, after = _snapshot("RI2"), _snapshot("RI5")
    monkeypatch.setattr(ka, "get_dataset", lambda: before)
    baseline = _analyze()
    snapshots = iter([before, after])
    monkeypatch.setattr(ka, "get_dataset", lambda: next(snapshots))
    first, second = _analyze(), _analyze()
    assert first["recommended_country"] == baseline["recommended_country"]
    assert first["country_scores"] == baseline["country_scores"]
    for body, snapshot, grade in [(first, before, "RI2"), (second, after, "RI5")]:
        prov = body["provenance"]
        assert prov["ksure_dataset_sha256"] == snapshot[1]["dataset_sha256"]
        sources = {s["country"]: s for s in prov["country_risk_sources"]}
        assert set(sources) == set(ka.COUNTRY_NAME_MAP) | {"Germany"}
        assert {sources[name]["risk_index"] for name in ka.COUNTRY_NAME_MAP} == {grade}
        assert sources["Germany"]["risk_index"] is None
        assert sources["Germany"]["fallback_reason"] == "country_not_mapped"
        for score in body["country_scores"]:
            if score["country"] == "Germany":
                assert (score["risk_index"], score["data_source"]) == ("RI3", "mock")
            else:
                assert (score["risk_index"], score["data_source"]) == (grade, "K-SURE")


@pytest.mark.parametrize("grade", ["RI9", "RI2.9", 2.9, "2RI", "RIRI2", None, "Infinity"])
def test_invalid_grade_does_not_claim_live_provenance(monkeypatch, grade):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setattr(ka, "get_dataset", lambda: _snapshot(grade))
    body = _analyze()
    for source in body["provenance"]["country_risk_sources"]:
        assert source["risk_data_status"] == "mock"
        assert source["risk_index"] is None
        expected = "country_not_mapped" if source["country"] == "Germany" else "invalid_risk_index"
        assert source["fallback_reason"] == expected
    assert all(c["data_source"] == "mock" for c in body["country_scores"])


def test_korean_readiness_is_the_value_used_to_score(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    request = main.AnalyzeExportRequest(**dict(SAMPLE, industry="식품", product="김치"))
    result = main._run_pipeline(request)
    assert result.provenance["company_readiness"] == 43
