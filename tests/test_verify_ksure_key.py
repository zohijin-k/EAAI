"""scripts/verify_ksure_key.py (실키 최소 호출 확인 스크립트)를 모의 서버로 고정한다.

실제 K-SURE 로는 요청하지 않는다. 확인하는 성질:
- --dry-run 은 외부 호출 0회
- --yes 가 없으면 외부 호출 0회
- 정상 응답이면 호출 2회 이내, 매핑 4개국 확인, 파이프라인이 추가 호출 없이 live 로 동작
- 키 오류(401)면 1회 호출 후 auth 로 분류
- 화면 출력과 결과 파일에 키 문자열이 없음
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
def _isolate(monkeypatch):
    # 스크립트는 CLI 용이라 os.environ·requests.get 을 바꾼다 -> 테스트마다 원상 복구.
    saved_env = dict(os.environ)
    saved_get = requests.get
    saved_url = ka.KSURE_RISK_INDEX_URL
    monkeypatch.setenv("KSURE_API_KEY", KEY)
    monkeypatch.setenv("KSURE_CONNECT_TIMEOUT_SECONDS", "1")
    monkeypatch.setenv("KSURE_READ_TIMEOUT_SECONDS", "3")
    ka.reset_caches()
    main._rate_state.clear()
    yield
    requests.get = saved_get
    ka.KSURE_RISK_INDEX_URL = saved_url
    os.environ.clear()
    os.environ.update(saved_env)
    ka.reset_caches()


def _no_key_in(text: str) -> None:
    assert KEY not in text
    assert "Zx9_Q7" not in text


def test_dry_run_makes_no_upstream_call(server, capsys):
    server.set(mode="ok")
    server.reset_counts()
    assert verify_ksure_key.main(["--dry-run", "--base-url", server.url]) == 0
    out = capsys.readouterr().out
    assert server.calls == 0
    report = json.loads(out)
    assert report["upstream_calls_made"] == 0
    assert report["offline_pipeline_with_synthetic_rows"]["countries_with_ksure_risk"] >= 1
    _no_key_in(out)


def test_without_yes_only_prints_plan(server, capsys):
    server.set(mode="ok")
    server.reset_counts()
    assert verify_ksure_key.main(["--base-url", server.url]) == 2
    assert server.calls == 0
    _no_key_in(capsys.readouterr().out)


def test_ok_upstream_uses_at_most_two_calls(server, capsys, tmp_path):
    server.set(mode="ok")
    server.reset_counts()
    out_file = tmp_path / "check.json"
    rc = verify_ksure_key.main(["--yes", "--base-url", server.url, "--json", str(out_file)])
    out = capsys.readouterr().out
    assert rc == 0
    assert server.calls == 2  # 모의 데이터는 1페이지에 매핑 국가가 없어 2회차가 필요하다
    report = json.loads(out_file.read_text(encoding="utf-8"))
    assert report["upstream_calls_made"] == 2
    assert [c["http_status"] for c in report["calls"]] == [200, 200]
    assert report["mapped_countries_found"] == "4/4"
    assert report["rows_received"] == 1000
    assert report["required_fields_present"] is True
    assert report["offline_pipeline"]["countries_with_ksure_risk"] >= 3
    _no_key_in(out)
    _no_key_in(out_file.read_text(encoding="utf-8"))


def test_auth_error_stops_after_one_call(server, capsys):
    server.set(mode="http401")
    server.reset_counts()
    assert verify_ksure_key.main(["--yes", "--base-url", server.url]) == 1
    out = capsys.readouterr().out
    assert server.calls == 1
    report = json.loads(out)
    assert report["calls"][0]["failure_kind"] == "auth"
    assert report["calls"][0]["http_status"] == 401
    _no_key_in(out)


def test_more_than_two_calls_is_rejected(server, capsys):
    # 사용자 지시가 '최대 2회'라 상한을 3으로 올리는 인자도 받지 않는다(호출 전에 거부).
    server.reset_counts()
    with pytest.raises(SystemExit) as exc:
        verify_ksure_key.main(["--yes", "--max-calls", "3", "--base-url", server.url])
    assert exc.value.code == 2
    assert server.calls == 0


def test_result_file_holds_only_status_counts_and_field_presence(server, capsys, tmp_path):
    server.set(mode="ok")
    server.reset_counts()
    out_file = tmp_path / "check.json"
    assert verify_ksure_key.main(["--yes", "--base-url", server.url, "--json", str(out_file)]) == 0
    report = json.loads(out_file.read_text(encoding="utf-8"))
    assert set(report) <= {
        "mode", "plan", "calls", "upstream_calls_made", "total_count", "rows_received",
        "required_fields_present", "mapped_countries_found", "date_like_fields_present", "offline_pipeline",
    }
    for call in report["calls"]:
        assert set(call) <= {"purpose", "http_status", "result_code", "failure_kind", "retry_after", "rows"}
    # 날짜 필드는 이름만, 국가명·업종명 같은 행의 값은 없어야 한다
    assert all(isinstance(name, str) for name in report["date_like_fields_present"])
    text = out_file.read_text(encoding="utf-8")
    assert "riskIdx" not in text and "베트남" not in text and "식료품" not in text
