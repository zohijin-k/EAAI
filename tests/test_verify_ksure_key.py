"""scripts/verify_ksure_key.py (실키 확인 스크립트)를 모의 서버로 고정한다.

실제 K-SURE 로는 요청하지 않는다. 확인하는 성질:
- --dry-run 과 --yes 없는 실행은 외부 호출 0회
- 1,994행이면 운영 전체 조회 경로로 2회(1000 -> 2193), 완료·캐시 반영, 4개국·5업종 판정
- 어떤 경우에도(5xx·타임아웃·행 수 제한·키 오류) 재시도·추가 호출을 포함해 2회를 넘지 않음
- 국가 표기가 다르면 그 국가를 매핑하지 않고 이름·코드 후보만 보여 줌 / 업종이 빠지면 업종명 목록만 보여 줌
- 화면 출력과 결과 파일에 키·위험지수 값이 없음
"""

import json
import os
import socket
import sys

import pytest
import requests

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import main  # noqa: E402
import verify_ksure_key  # noqa: E402
from mock_ksure_server import MockKsureServer  # noqa: E402
from services.adapters import ksure_adapter as ka  # noqa: E402

KEY = "synthetic-verify-key-Zx9_Q7"
LATE = (9, 17, 21, 75)  # 일본을 1000행 뒤(1875~)에 둔다
FIVE = [entry["biztypNm"] for entry in ka.INDUSTRY_MAP]


def _free_port(start: int = 8160, end: int = 8199) -> int:
    for port in range(end, start - 1, -1):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    pytest.skip("8160-8199 사이에 빈 포트가 없음")


@pytest.fixture(scope="module")
def server():
    srv = MockKsureServer(_free_port()).start()
    yield srv
    srv.stop()


@pytest.fixture(autouse=True)
def _isolate(monkeypatch, server):
    # 스크립트는 CLI 용이라 os.environ·requests.get·ka._scan_pages 를 바꾼다 -> 테스트마다 원상 복구.
    saved_env = dict(os.environ)
    saved_get = requests.get
    saved_url = ka.KSURE_RISK_INDEX_URL
    saved_scan = ka._scan_pages
    monkeypatch.setenv("KSURE_API_KEY", KEY)
    monkeypatch.setenv("KSURE_CONNECT_TIMEOUT_SECONDS", "1")
    monkeypatch.setenv("KSURE_READ_TIMEOUT_SECONDS", "3")
    monkeypatch.delenv("KSURE_PAGE_SIZE", raising=False)
    ka.reset_caches()
    main._rate_state.clear()
    server.set(mode="ok", hang_seconds=6)
    server.configure(total_rows=1994, required_positions=LATE)
    server.reset_counts()
    yield
    requests.get = saved_get
    ka.KSURE_RISK_INDEX_URL = saved_url
    ka._scan_pages = saved_scan
    os.environ.clear()
    os.environ.update(saved_env)
    ka.reset_caches()


def _run(server, tmp_path, *extra):
    out_file = tmp_path / "check.json"
    rc = verify_ksure_key.main(["--yes", "--base-url", server.url, "--json", str(out_file), *extra])
    text = out_file.read_text(encoding="utf-8")
    return rc, json.loads(text), text


def _no_secret_or_values_in(text: str) -> None:
    assert KEY not in text and "Zx9_Q7" not in text
    assert "riskIdx" not in text and '"RI' not in text  # 위험지수 필드·값(합성 RI1~RI5)이 없어야 한다


def test_dry_run_makes_no_upstream_call(server, capsys):
    assert verify_ksure_key.main(["--dry-run", "--base-url", server.url]) == 0
    out = capsys.readouterr().out
    assert server.calls == 0
    report = json.loads(out)
    assert report["upstream_calls_made"] == 0
    assert all(c["found"] for c in report["coverage_synthetic"].values())
    assert report["offline_pipeline_with_synthetic_rows"]["risk_status_counts"] == {"live": 4, "mock": 1}
    _no_secret_or_values_in(out)


def test_without_yes_only_prints_plan(server, capsys):
    assert verify_ksure_key.main(["--base-url", server.url]) == 2
    assert server.calls == 0
    out = capsys.readouterr().out
    assert "최대 2회" in out
    _no_secret_or_values_in(out)


def test_full_1994_rows_in_two_calls_with_country_and_industry_coverage(server, capsys, tmp_path):
    server.configure(total_rows=1994, required_positions=LATE, result_code="0")  # 실제 API 와 같은 "0"
    rc, report, text = _run(server, tmp_path)
    assert rc == 0
    assert server.calls == 2 and server.requested_rows == [1000, 2193]
    assert report["upstream_calls_made"] == 2 and report["blocked_extra_calls"] == 0
    assert [(c["num_rows_requested"], c["rows"], c["total_count"], c["result_code"]) for c in report["calls"]] == [
        (1000, 1000, 1994, "0"), (2193, 1994, 1994, "0")]
    assert all(isinstance(c["elapsed_ms"], int) for c in report["calls"])
    scan = report["scan"]
    assert scan["complete"] is True and scan["rows_received"] == scan["total_count"] == 1994
    assert scan["cache_updated"] is True and scan["rows_cached"] == 1994
    assert report["mapped_countries_found"] == "4/4"
    for country, entry in report["coverage"].items():
        assert entry["found"] and entry["matched_by"] == "name", country
        assert entry["industries"] == {name: "exact_name" for name in FIVE}, country
        assert "candidates_in_dataset" not in entry and "industries_in_dataset" not in entry
    assert report["offline_pipeline"]["risk_status_counts"] == {"live": 4, "mock": 1}
    pipeline = report["offline_pipeline"]
    assert pipeline["countries_scored"] == 5
    assert pipeline["countries_reported"] in (3, 4)
    sources = {row["country"]: row for row in pipeline["per_country"]}
    assert set(sources) == set(report["coverage"]) | {"Germany"}
    for country in report["coverage"]:
        assert sources[country]["industry_match_type"] == "exact_name"
        assert sources[country]["risk_data_status"] == "live"
    assert sources["Germany"]["industry_match_type"] is None
    assert sources["Germany"]["fallback_reason"] == "country_not_mapped"
    ready = report["ready_after_scan"]
    assert ready["state"] == "live" and ready["rows_cached"] == ready["cache_total_count"] == 1994
    assert ready["last_scan"]["complete"] is True
    # 받은 캐시는 부분 응답·조회 실패에 덮어써지지 않는다 (확인 중 외부 호출 0회, 실패 경로는 네트워크 전에 막힘)
    guard = report["cache_protection"]
    for case in ("partial_response", "upstream_failure"):
        assert guard[case]["refresh_accepted"] is False and guard[case]["cache_kept"] is True, case
        assert guard[case]["state_after"] == "live" and guard[case]["rows_cached_after"] == 1994, case
    assert guard["partial_response"]["incomplete_reason"] == "count_mismatch"
    assert guard["upstream_calls_during_check"] == 0 and guard["blocked_calls_during_check"] == 1
    assert server.calls == 2
    assert report["ready_after_protection_check"]["rows_cached"] == 1994
    assert report["ready_after_protection_check"]["last_scan"]["complete"] is False
    _no_secret_or_values_in(text)
    _no_secret_or_values_in(capsys.readouterr().out)


def test_small_dataset_needs_one_call(server, tmp_path):
    server.configure(total_rows=1000)
    rc, report, _ = _run(server, tmp_path)
    assert rc == 0 and server.calls == 1 and report["scan"]["complete"] is True


def test_missing_country_reports_name_code_candidates_without_mapping_them(server, tmp_path):
    # 표기가 다르면 자동으로 맞추지 않는다: 매핑 3/4, 후보(이름·코드)만 보여 준다.
    server.configure(total_rows=1994, required_positions=LATE,
                     country_names={"아랍에미리트 연합": "아랍에미리트연합"})
    rc, report, text = _run(server, tmp_path)
    assert rc == 0
    assert report["mapped_countries_found"] == "3/4"
    uae = report["coverage"]["United Arab Emirates"]
    assert uae["found"] is False and uae["matched_by"] is None
    assert [c["ctryNm"] for c in uae["candidates_in_dataset"]] == ["아랍에미리트연합"]
    assert set(uae["candidates_in_dataset"][0]) == {"ctryNm", "ctryCd"}
    per = {c["country"]: c for c in report["offline_pipeline"]["per_country"]}
    assert per["United Arab Emirates"]["risk_data_status"] == "mock"
    assert per["United Arab Emirates"]["fallback_reason"] == "country_not_in_dataset"
    _no_secret_or_values_in(text)


def test_missing_industry_lists_country_industries_only(server, tmp_path):
    server.configure(total_rows=1994, required_positions=LATE, drop_industries={"미국": ["10"]})
    rc, report, text = _run(server, tmp_path)
    assert rc == 0
    us = report["coverage"]["United States"]
    assert us["industries"]["식료품 제조업"] != "exact_name"
    assert "식료품 제조업" not in [i["biztypNm"] for i in us["industries_in_dataset"]]
    assert all(set(i) == {"biztypNm", "biztypCd"} for i in us["industries_in_dataset"])
    per = {c["country"]: c for c in report["offline_pipeline"]["per_country"]}
    assert per["United States"]["industry_match_type"] != "exact_name"
    _no_secret_or_values_in(text)


@pytest.mark.parametrize("mode,kind", [("http401", "auth"), ("http500", None), ("quota", None)])
def test_failure_stops_after_one_call_without_retry(server, tmp_path, mode, kind):
    server.set(mode=mode)
    rc, report, text = _run(server, tmp_path)
    assert rc == 1
    assert server.calls == 1  # 운영 기본은 5xx 를 재시도하지만 이 스크립트는 KSURE_MAX_RETRIES=0
    assert report["scan"]["complete"] is False and report["scan"]["cache_updated"] is False
    if kind:
        assert report["scan"]["last_failure_kind"] == kind
    _no_secret_or_values_in(text)


def test_second_call_timeout_is_not_retried(server, tmp_path):
    server.configure(total_rows=1994, required_positions=LATE, hang_after=1)
    rc, report, _ = _run(server, tmp_path)
    assert rc == 1
    assert server.calls == 2
    assert report["scan"]["complete"] is False and report["scan"]["rows_cached"] == 0
    assert "기존 캐시 유지" in report["scan"]["last_error"]


def test_server_row_cap_stops_without_pointless_calls(server, tmp_path):
    # 서버가 한 번에 500행만 준다면 전체를 받으려면 4회가 필요하다 -> 1회 뒤 더 보내지 않고 미완료로 끝낸다.
    server.configure(total_rows=1994, required_positions=LATE, row_cap=500)
    rc, report, _ = _run(server, tmp_path)
    assert rc == 1
    assert server.calls == 1
    assert report["scan"]["incomplete_reason"] == "request_limit"
    assert report["calls"][0]["rows"] == 500 and report["scan"]["rows_received"] == 500
    assert report["scan"]["cache_updated"] is False


def test_max_calls_one(server, tmp_path):
    rc, report, _ = _run(server, tmp_path, "--max-calls", "1")
    assert rc == 1 and server.calls == 1
    assert report["scan"]["incomplete_reason"] == "request_limit"


def test_more_than_two_calls_is_rejected(server):
    with pytest.raises(SystemExit) as exc:
        verify_ksure_key.main(["--yes", "--max-calls", "3", "--base-url", server.url])
    assert exc.value.code == 2
    assert server.calls == 0


def test_serve_port_keeps_data_in_memory_and_blocks_network(server, tmp_path, monkeypatch):
    import uvicorn

    seen = {}

    def fake_run(app, host, port, **_kw):
        seen.update(host=host, port=port, state=ka.get_cache_status()["state"])
        with pytest.raises(verify_ksure_key.CallBudgetExceeded):
            requests.get(server.url, params={"pageNo": 1}, timeout=1)  # 앱의 추가 호출도 네트워크 전에 막힌다

    monkeypatch.setattr(uvicorn, "run", fake_run)
    rc, _, _ = _run(server, tmp_path, "--serve-port", "8765")
    assert rc == 0
    assert seen == {"host": "127.0.0.1", "port": 8765, "state": "live"}
    assert server.calls == 2

