"""운영 로그 보호: 인증키 마스킹 + 외부 라이브러리 DEBUG 로그 차단.

확인된 문제 (원래 코드, LOG_LEVEL=DEBUG 일 때):
- requests/urllib3 가 `GET /...riskindex?serviceKey=<실제 키>&...` 를 그대로 남긴다.
  어댑터 자신의 로그는 _redact_url 로 가렸지만 라이브러리 로그는 가리지 못했다.
- openai SDK 가 `Request options: {...}` 로 프롬프트 전체(기업 입력값 포함)를 남긴다.

대응 (두 겹):
1) urllib3/openai/httpx/httpcore 로거를 WARNING 으로 고정한다 -> 요청 본문·URL DEBUG 로그 자체가 생기지 않는다.
2) 모든 LogRecord 를 만들 때 메시지와 예외 텍스트에서 키 패턴과 환경변수에 있는 실제 키 값을 지운다.
   핸들러가 아니라 레코드 생성 단계(LogRecordFactory)에 걸었기 때문에 uvicorn·pytest 등
   나중에 붙는 핸들러에도 똑같이 적용된다.
"""

import logging
import os
import re
from typing import Any, List, Tuple
from urllib.parse import quote

SECRET_ENV_VARS = (
    "OPENAI_API_KEY", "KSURE_API_KEY", "KOTRA_API_KEY", "KOTRA_PRODUCT_DB_API_KEY", "EXIM_API_KEY",
    "KCS_API_KEY", "COMTRADE_API_KEY", "TARIFF_API_KEY",
)
NOISY_LOGGERS = ("urllib3", "openai", "httpx", "httpcore")

_PATTERNS: List[Tuple["re.Pattern[str]", str]] = [
    (re.compile(r"(serviceKey=)[^&\s\"'<>]+", re.IGNORECASE), r"\1***"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1***"),
    (re.compile(r"sk-or-v1-[A-Za-z0-9]+"), "sk-or-v1-***"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "sk-***"),
]

_installed = False


def redact(text: str) -> str:
    """문자열에서 키로 보이는 부분과 현재 환경변수에 설정된 키 값을 '***' 로 바꾼다."""
    if not text:
        return text
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    for name in SECRET_ENV_VARS:
        value = os.getenv(name, "").strip()
        if len(value) >= 6:
            for form in {value, quote(value, safe=""), quote(value)}:
                if form in text:
                    text = text.replace(form, "***")
    return text


def _redacted_msg_args(record: logging.LogRecord, safe_message: str) -> Tuple[Any, Any]:
    """키가 섞인 레코드의 (msg, args) 를 가린 값으로 돌려준다.

    uvicorn 접근 로그처럼 포매터가 record.args 를 직접 꺼내 쓰는 경우가 있어서, 키가 없는 레코드는
    건드리지 않고(install 참고), 키가 있으면 인자 개수를 유지한 채 문자열 인자만 가린다.
    인자를 가려도 완성된 메시지에 키가 남으면 메시지 하나로 합친다.
    """
    args = record.args
    if isinstance(args, tuple) and args and isinstance(record.msg, str):
        safe_args = tuple(redact(a) if isinstance(a, str) else a for a in args)
        safe_msg = redact(record.msg)
        try:
            formatted = safe_msg % safe_args
        except Exception:  # noqa: BLE001
            formatted = None
        if formatted is not None and redact(formatted) == formatted:
            return safe_msg, safe_args
    return safe_message, ()


def install() -> None:
    """프로세스당 한 번: 외부 라이브러리 로거 레벨 고정 + 레코드 마스킹 팩토리 설치."""
    global _installed
    for name in NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    if _installed:
        return
    previous = logging.getLogRecordFactory()

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = previous(*args, **kwargs)
        try:
            message = record.getMessage()
            safe = redact(message)
            if safe != message:
                record.msg, record.args = _redacted_msg_args(record, safe)
            if record.exc_info and not record.exc_text:
                record.exc_text = redact(logging.Formatter().formatException(record.exc_info))
        except Exception:  # noqa: BLE001 - 로깅 보호 장치가 로깅 자체를 깨뜨리면 안 된다
            pass
        return record

    logging.setLogRecordFactory(factory)
    _installed = True
