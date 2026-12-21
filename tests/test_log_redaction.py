"""운영 로그에 인증키·프롬프트 원문이 남지 않는지 검증한다.

LOG_LEVEL=DEBUG 로 띄워도(장애 조사 때 흔히 하는 일) 다음이 로그에 찍히면 안 된다.
- K-SURE serviceKey (requests/urllib3 가 DEBUG 로 전체 URL 을 남긴다)
- OpenRouter API 키, 프롬프트에 들어간 기업 입력값 (openai SDK 가 DEBUG 로 요청 본문을 남긴다)
외부로는 나가지 않는다: 모의 K-SURE 서버와 모의 OpenAI 호환 서버를 127.0.0.1:81xx 에 띄운다.
"""

import json
import logging
import os
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

import main  # noqa: E402,F401 - import 시 로그 보호 장치가 설치된다
from mock_ksure_server import MockKsureServer  # noqa: E402
from services import log_safety, openai_service  # noqa: E402
from services.adapters import ksure_adapter as ka  # noqa: E402

KSURE_KEY = "SYNTHETIC+KSURE/KEY=="
OPENAI_KEY = "sk-or-v1-0123456789abcdefSYNTHETIC"
PRODUCT_MARKER = "SECRET_PRODUCT_MARKER_7781"


def _port(start, end):
    for port in range(start, end + 1):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    pytest.skip("빈 포트 없음")


@pytest.fixture
def debug_logging(caplog):
    root = logging.getLogger()
    old = root.level
    root.setLevel(logging.DEBUG)
    caplog.set_level(logging.DEBUG)
    yield caplog
    root.setLevel(old)


@pytest.mark.parametrize("name", ["KCS_API_KEY", "COMTRADE_API_KEY", "TARIFF_API_KEY", "KOTRA_PRODUCT_DB_API_KEY"])
def test_planned_data_keys_are_redacted(monkeypatch, name):
    monkeypatch.setenv(name, "SYNTHETIC+TRADE/KEY==")
    assert log_safety.redact("key=SYNTHETIC+TRADE/KEY==") == "key=***"
    assert log_safety.redact("key=SYNTHETIC%2BTRADE%2FKEY%3D%3D") == "key=***"


def test_redact_patterns(monkeypatch):
    monkeypatch.setenv("KSURE_API_KEY", KSURE_KEY)
    text = ("GET /x?serviceKey=abc%2Bdef&pageNo=1 Authorization: Bearer tok.en-123 "
            "key=" + OPENAI_KEY + " raw=" + KSURE_KEY)
    out = log_safety.redact(text)
    assert "abc%2Bdef" not in out and "tok.en-123" not in out
    assert OPENAI_KEY not in out and KSURE_KEY not in out
    assert "pageNo=1" in out  # 키가 아닌 부분은 남긴다


def test_ksure_key_not_logged_even_at_debug(debug_logging, monkeypatch):
    server = MockKsureServer(_port(8170, 8179), mode="http401").start()
    try:
        monkeypatch.setattr(ka, "KSURE_RISK_INDEX_URL", server.url)
        monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
        monkeypatch.setenv("KSURE_API_KEY", KSURE_KEY)
        ka.reset_caches()
        # 누군가 urllib3 로거를 DEBUG 로 다시 열어도 레코드 단계에서 가려져야 한다
        logging.getLogger("urllib3").setLevel(logging.DEBUG)
        ka.get_dataset()
    finally:
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        server.stop()
        ka.reset_caches()
    text = debug_logging.text
    assert "riskindex" in text  # 실제로 HTTP 로그가 남았는지(검증이 공허하지 않은지) 확인
    assert KSURE_KEY not in text
    assert "SYNTHETIC%2BKSURE" not in text


class _FakeOpenAI(BaseHTTPRequestHandler):
    def log_message(self, *_a):
        return

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        body = json.dumps({
            "id": "x", "object": "chat.completion", "created": 0, "model": "fake",
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "{\"ok\": true}"}}],
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_openai_prompt_and_key_not_logged_at_debug(debug_logging, monkeypatch):
    port = _port(8180, 8189)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), _FakeOpenAI)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        monkeypatch.setattr(openai_service, "OPENROUTER_BASE_URL", "http://127.0.0.1:%d/v1" % port)
        monkeypatch.setenv("AI_MODE", "real")
        monkeypatch.setenv("OPENAI_API_KEY", OPENAI_KEY)
        openai_service.reset_openai_client()
        out = openai_service.run_ai_json_task(
            "system", {"product": PRODUCT_MARKER}, "test", lambda: {"fallback": True})
    finally:
        httpd.shutdown()
        httpd.server_close()
        openai_service.reset_openai_client()
    assert out["source"] == "openrouter"  # 가짜 서버까지 실제로 호출됐다
    text = debug_logging.text
    assert OPENAI_KEY not in text
    assert PRODUCT_MARKER not in text


def test_uvicorn_access_log_keeps_args_for_its_formatter(monkeypatch):
    """uvicorn 접근 로그 포매터는 record.args 5개를 직접 꺼낸다. 키가 없는 레코드의 args 를 비우면
    요청마다 'Logging error' 트레이스백이 난다(운영 로그 오염). 키가 섞이면 인자 개수를 유지한 채 가린다."""
    from uvicorn.logging import AccessFormatter

    monkeypatch.setenv("KSURE_API_KEY", KSURE_KEY)
    fmt = AccessFormatter('%(client_addr)s - "%(request_line)s" %(status_code)s', use_colors=False)
    logger = logging.getLogger("uvicorn.access")

    clean = logger.makeRecord("uvicorn.access", logging.INFO, __file__, 1,
                              '%s - "%s %s HTTP/%s" %d', ("127.0.0.1:5000", "GET", "/api/health", "1.1", 200), None)
    assert clean.args == ("127.0.0.1:5000", "GET", "/api/health", "1.1", 200)
    assert fmt.format(clean).startswith('127.0.0.1:5000 - "GET /api/health HTTP/1.1" 200')

    leaked = logger.makeRecord("uvicorn.access", logging.INFO, __file__, 1,
                               '%s - "%s %s HTTP/%s" %d',
                               ("127.0.0.1:5000", "GET", f"/x?serviceKey={KSURE_KEY}", "1.1", 200), None)
    assert len(leaked.args) == 5
    line = fmt.format(leaked)
    assert KSURE_KEY not in line and "serviceKey=***" in line
