"""K-SURE 전체 조회·건수 검증·캐시 보존·국가/업종 매칭 (로컬 모의 서버, 전부 합성 데이터).

실제 K-SURE 로는 요청을 보내지 않는다. 2026-12-15 실제 응답에서 확인한 규모(1,994행)를 합성 데이터로 재현한다.
"""

import json
import logging
import os
import socket
import sys
import time

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

import main  # noqa: E402
from mock_ksure_server import MockKsureServer, build_dataset  # noqa: E402
from services import log_safety  # noqa: E402
from services.adapters import ksure_adapter as ka  # noqa: E402

SAMPLE = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}
# 일본을 1,000행 뒤(76번째 국가, 1,875행째부터)에 둬서 '1,000행만 읽던' 이전 동작이면 빠지게 한다.
LATE_JAPAN = (9, 17, 21, 75)
KEY = "SYNTHETIC-KEY-must-not-leak-7731"


def _free_port(start: int = 8120, end: int = 8159) -> int:
    for port in range(start, end + 1):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    pytest.skip("8120-8159 사이에 빈 포트가 없음")


@pytest.fixture(scope="module")
def mock_server():
    server = MockKsureServer(_free_port()).start()
    yield server
    server.stop()


@pytest.fixture
def upstream(mock_server, monkeypatch):
    monkeypatch.setattr(ka, "KSURE_RISK_INDEX_URL", mock_server.url)
    for name, value in {"PUBLIC_DATA_MODE": "real", "KSURE_API_KEY": KEY, "AI_MODE": "mock",
                        "ENABLE_STARTUP_WARMUP": "false", "ENABLE_CACHE_PERSISTENCE": "false",
                        "KSURE_CONNECT_TIMEOUT_SECONDS": "1", "KSURE_READ_TIMEOUT_SECONDS": "5",
                        "KSURE_MAX_RETRIES": "2", "KSURE_FAILURE_COOLDOWN_SECONDS": "60"}.items():
        monkeypatch.setenv(name, value)
    mock_server.set(mode="ok", latency_ms=0, hang_seconds=10)
    mock_server.configure(total_rows=1994, required_positions=LATE_JAPAN)
    mock_server.reset_counts()
    ka.reset_caches()
    main._rate_state.clear()
    yield mock_server
    mock_server.set(mode="ok", latency_ms=0)
    mock_server.configure()
    ka.reset_caches()


def _refresh():
    """fresh 캐시를 만료시킨 뒤 동기로 한 번 갱신한다(백그라운드 스레드 없이)."""
    ka._dataset_cache["fetched_at"] = 0.0
    ka._state["cooldown_until"] = 0.0
    with ka._refresh_lock:
        return ka._do_live_fetch_core(time.time(), budget=30)


# ── 1. 전체 조회 ────────────────────────────────────────────────
def test_cold_scan_reads_all_1994_rows_in_two_requests(upstream):
    items, meta = ka.get_dataset()
    assert meta["status"] == "live"
    assert len(items) == 1994
    # 1회차 1000행 -> totalCount 1994 확인 -> 2회차 1994 + 여유 199 = 2193행 요청
    assert upstream.requested_rows == [1000, 2193]
    status = ka.get_cache_status()
    assert status["rows_cached"] == 1994 and status["cache_total_count"] == 1994
    assert status["last_scan"] == {**status["last_scan"], "rows_received": 1994, "total_count": 1994,
                                   "complete": True, "requests": 2, "incomplete_reason": None}
    # 1,000행 뒤에 있는 일본도 실데이터로 잡힌다(예전 '100행 x 10페이지' 상한이면 빠졌다)
    assert ka.fetch_country_risk("Japan", "food", "kimchi")["connected"] is True
    # 운영자가 /api/ready 에서 건수·완료 여부를 볼 수 있다(외부 호출 없이)
    calls = upstream.calls
    with TestClient(main.app) as client:
        ready = client.get("/api/ready").json()["ksure"]
    assert upstream.calls == calls
    assert ready["rows_cached"] == 1994 and ready["cache_total_count"] == 1994
    assert ready["last_scan"]["complete"] is True and ready["last_scan"]["rows_received"] == 1994


def test_warm_refresh_uses_known_total_and_needs_one_request(upstream):
    ka.get_dataset()
    upstream.reset_counts()
    assert _refresh() is True
    assert upstream.requested_rows == [2193]


def test_scan_does_not_stop_when_country_names_are_found(upstream):
    # 4개국이 모두 앞쪽에 있어도 나머지 행(같은 국가의 다른 업종 포함)을 끝까지 받는다
    upstream.configure(total_rows=1994)
    items, _ = ka.get_dataset()
    assert len(items) == 1994


# ── 2. 총건수 증가·감소 ─────────────────────────────────────────
def test_total_count_growth_within_headroom_still_one_request(upstream):
    ka.get_dataset()
    upstream.configure(total_rows=2100, required_positions=LATE_JAPAN)
    upstream.reset_counts()
    assert _refresh() is True
    assert upstream.requested_rows == [2193]
    assert ka.get_cache_status()["cache_total_count"] == 2100


def test_total_count_growth_beyond_headroom_takes_a_second_request(upstream):
    ka.get_dataset()
    upstream.configure(total_rows=2500, required_positions=LATE_JAPAN)
    upstream.reset_counts()
    assert _refresh() is True
    assert upstream.requested_rows == [2193, 2750]
    assert ka.get_cache_status()["rows_cached"] == 2500


def test_total_count_decrease_is_complete_with_fewer_rows(upstream):
    ka.get_dataset()
    upstream.configure(total_rows=1500, required_positions=LATE_JAPAN)
    upstream.reset_counts()
    assert _refresh() is True
    assert ka.get_cache_status()["rows_cached"] == 1500 and upstream.calls == 1


def test_total_count_change_during_scan_keeps_previous_cache(upstream):
    ka.get_dataset()
    before = ka._successful_dataset_cache["items"]
    # 1회차(2193행 요청) 직후 데이터가 3000행으로 늘어나면 2회차에서 totalCount 가 달라진다
    upstream.configure(total_rows=2400, required_positions=LATE_JAPAN, change_total_after=(1, 3000))
    upstream.reset_counts()
    assert _refresh() is False
    scan = ka.get_cache_status()["last_scan"]
    assert scan["complete"] is False
    assert ka._successful_dataset_cache["items"] is before and ka._successful_dataset_cache["total_count"] == 1994


# ── 3. 서버의 행 수 제한·부분 응답·타임아웃 ─────────────────────
def test_server_row_cap_is_paged_through(upstream):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, row_cap=500)
    items, meta = ka.get_dataset()
    assert meta["status"] == "live" and len(items) == 1994
    assert upstream.requested_rows == [1000, 500, 500, 500]


def test_row_cap_needing_too_many_requests_sends_nothing_more(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_MAX_PAGES", "10")
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, row_cap=100)
    items, meta = ka.get_dataset()
    assert items == [] and meta["status"] == "mock"
    assert upstream.calls == 1  # 20페이지가 필요하지만 상한 10 -> 나머지 요청은 보내지 않는다
    assert ka.get_cache_status()["last_scan"]["incomplete_reason"] == "request_limit"


def test_truncated_response_is_detected_and_not_cached(upstream):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, truncate_at=1500)
    items, meta = ka.get_dataset()
    assert items == [] and meta["status"] == "mock"
    scan = ka.get_cache_status()["last_scan"]
    assert scan["complete"] is False and scan["total_count"] == 1994 and scan["rows_received"] == 1500


def test_partial_response_keeps_previous_good_cache(upstream):
    ka.get_dataset()
    before_items = ka._successful_dataset_cache["items"]
    before_ts = ka._successful_dataset_cache["fetched_at"]
    upstream.configure(total_rows=2500, required_positions=LATE_JAPAN, truncate_at=2300)
    assert _refresh() is False
    assert ka._successful_dataset_cache["items"] is before_items
    assert ka._successful_dataset_cache["fetched_at"] == before_ts
    items, meta = ka.get_dataset()  # fresh 만료 + 쿨다운 -> 기존 정상 캐시를 stale 로 제공
    assert meta["status"] == "cached" and len(items) == 1994


def test_timeout_on_second_request_keeps_previous_good_cache(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_MAX_RETRIES", "0")
    ka.get_dataset()
    before = ka._successful_dataset_cache["items"]
    upstream.configure(total_rows=2500, required_positions=LATE_JAPAN, hang_after=1)
    upstream.set(hang_seconds=6)  # 남은 예산(4초)보다 길게 붙잡는다
    upstream.reset_counts()
    ka._dataset_cache["fetched_at"] = 0.0
    with ka._refresh_lock:
        assert ka._do_live_fetch_core(time.time(), budget=4) is False
    assert ka._successful_dataset_cache["items"] is before
    status = ka.get_cache_status()
    assert status["last_failure_kind"] in ("timeout", "budget_exhausted")
    assert status["last_scan"]["complete"] is False


def test_cold_timeout_falls_back_to_example_data(upstream, monkeypatch):
    monkeypatch.setenv("KSURE_COLD_TOTAL_TIMEOUT_SECONDS", "3")
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, hang_after=1)
    upstream.set(hang_seconds=6)
    started = time.time()
    items, meta = ka.get_dataset()
    assert items == [] and meta["status"] == "mock" and time.time() - started < 4.5


# ── 4. 국가·업종 매칭 ───────────────────────────────────────────
def test_country_name_mismatch_falls_back_with_reason(upstream):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN,
                       country_names={"아랍에미리트 연합": "합성-다른표기"})
    risk = ka.fetch_country_risk("United Arab Emirates", "food", "kimchi")
    assert risk == {"connected": False, "fallback_reason": "country_not_in_dataset"}
    report = ka.coverage_report(ka._successful_dataset_cache["items"])
    assert report["United Arab Emirates"]["found"] is False
    assert all(report[c]["found"] for c in ("United States", "Vietnam", "Japan"))


def test_country_found_by_confirmed_code(upstream, monkeypatch):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN,
                       country_names={"아랍에미리트 연합": "합성-다른표기"})
    code = next(r["ctryCd"] for r in build_dataset(True, total_rows=1994, required_positions=LATE_JAPAN,
                                                     country_names={"아랍에미리트 연합": "합성-다른표기"})
                if r["ctryNm"] == "합성-다른표기")
    monkeypatch.setitem(ka.COUNTRY_MAP, "United Arab Emirates", {"names": ("아랍에미리트 연합",), "codes": (code,)})
    risk = ka.fetch_country_risk("United Arab Emirates", "food", "kimchi")
    assert risk["connected"] is True and risk["country_match_type"] == "code"
    assert risk["industry_match_type"] == "exact_name"


def test_uae_uses_only_the_name_and_code_seen_in_the_real_response():
    # 2026-12-15 실제 응답: ctryNm "아랍에미리트 연합", ctryCd "AE" (docs/verification.md 10절)
    assert ka.COUNTRY_MAP["United Arab Emirates"] == {"names": ("아랍에미리트 연합",), "codes": ("AE",)}
    by_name = [{"ctryNm": "아랍에미리트 연합", "ctryCd": "AE", "biztypNm": "식료품 제조업", "biztypCd": "10"}]
    by_code = [{"ctryNm": "UAE", "ctryCd": "AE", "biztypNm": "식료품 제조업", "biztypCd": "10"}]
    unconfirmed = [{"ctryNm": "아랍에미리트", "ctryCd": "S001", "biztypNm": "식료품 제조업", "biztypCd": "10"}]
    assert ka._country_rows(by_name, "United Arab Emirates")[1] == "name"
    assert ka._country_rows(by_code, "United Arab Emirates")[1] == "code"
    assert ka._country_rows(unconfirmed, "United Arab Emirates") == ([], None)  # 비슷한 표기를 추측해 맞추지 않는다


def test_real_industry_names_with_notes_match_by_ksic_code():
    # 실제 응답의 업종명은 '; 의약품 제외' 같은 주석이 붙어 이름이 다르다 -> 코드 일치로 표시한다.
    rows = [{"ctryNm": "미국", "biztypNm": "화학물질 및 화학제품 제조업; 의약품 제외", "biztypCd": "20"}]
    item, kind = ka._select_item_for_industry(rows, {"biztypNm": "화학물질 및 화학제품 제조업", "biztypCd": "20"})
    assert kind == "code" and item is rows[0]
    assert ka.industry_match_label(kind, item["biztypNm"]) == "화학물질 및 화학제품 제조업; 의약품 제외 (업종 코드 일치)"


def test_every_mapped_country_has_all_five_industries(upstream):
    ka.get_dataset()
    report = ka.coverage_report(ka._successful_dataset_cache["items"])
    for country, row in report.items():
        assert row["found"] and row["matched_by"] == "name", country
        assert set(row["industries"].values()) == {"exact_name"}, country


def test_missing_industry_uses_country_representative_and_says_so(upstream):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, drop_industries={"미국": ["10"]})
    risk = ka.fetch_country_risk("United States", "food", "kimchi")
    assert risk["connected"] is True
    assert risk["industry_match_type"] == "representative"
    assert risk["industry_match_label"] == "업종 미일치 · 국가 대표 위험지수"
    assert ka.coverage_report(ka._successful_dataset_cache["items"])["United States"]["industries"][
        "식료품 제조업"] == "representative"


def test_representative_risk_is_not_shown_as_an_industry_match(upstream):
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, drop_industries={"미국": ["10"]})
    with TestClient(main.app) as client:
        body = client.post("/api/analyze-export", json=SAMPLE).json()
    us = next(s for s in body["country_scores"] if s["country"] == "United States")
    assert us["data_source"] == "K-SURE"
    assert "업종 미일치 · 국가 대표 위험지수, 위험점수" in us["score_reason"]  # 업종명 자리가 아니라 괄호 안
    assert "K-SURE 위험등급 RI" in us["score_reason"]
    assert "식료품 제조업" not in us["score_reason"]
    assert us["matched_industry"] == "업종 미일치 · 국가 대표 위험지수"
    prov = {r["country"]: r for r in body["provenance"]["country_risk_sources"]}
    assert prov["United States"]["industry_match_type"] == "representative"
    assert prov["Vietnam"]["industry_match_type"] == "exact_name"


# ── 5. 키 유출 방지 ─────────────────────────────────────────────
def test_key_never_reaches_logs_status_or_response(upstream, caplog, capsys):
    log_safety.install()
    caplog.set_level(logging.DEBUG)
    logging.getLogger("eaai.ksure").setLevel(logging.DEBUG)
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN, truncate_at=1500)
    ka.get_dataset()                                   # 부분 응답 경로
    upstream.configure(total_rows=1994, required_positions=LATE_JAPAN)
    ka._state["cooldown_until"] = 0.0
    with TestClient(main.app) as client:
        body = client.post("/api/analyze-export", json=SAMPLE).text
        ready = client.get("/api/ready").text
    upstream.set(mode="http401")
    _refresh()                                         # 키 오류 경로
    out = capsys.readouterr()
    for text in (caplog.text, body, ready, json.dumps(ka.get_cache_status(), ensure_ascii=False),
                 out.out, out.err):
        assert KEY not in text


# ── 6. 영속 캐시는 완전 조회 기록이 있을 때만 쓴다 ───────────────
def test_persisted_cache_requires_complete_count(upstream, monkeypatch, tmp_path):
    path = tmp_path / "ksure_cache.json"
    monkeypatch.setenv("ENABLE_CACHE_PERSISTENCE", "true")
    monkeypatch.setenv("KSURE_CACHE_FILE", str(path))
    ka.get_dataset()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["total_count"] == 1994 and len(saved["items"]) == 1994
    ka.reset_caches()
    assert ka.load_persisted_cache() is True
    saved["items"] = saved["items"][:1000]             # 부분 데이터가 든 파일
    path.write_text(json.dumps(saved), encoding="utf-8")
    ka.reset_caches()
    assert ka.load_persisted_cache() is False
