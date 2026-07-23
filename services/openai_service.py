"""OpenRouter JSON task runner using the OpenAI SDK."""

import json
import logging
import os
from threading import Lock
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("eaai.openrouter")

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-4o-mini"
_client: Any = None
_client_key: Optional[str] = None
_client_lock = Lock()


def get_ai_mode() -> str:
    mode = os.getenv("AI_MODE", "mock").strip().lower()
    return mode if mode in ("mock", "real") else "mock"


def get_openai_model() -> str:
    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def get_ai_status() -> Dict[str, Any]:
    mode = get_ai_mode()
    has_key = bool(os.getenv("OPENAI_API_KEY", "").strip())
    state = "mock" if mode == "mock" else ("configured" if has_key else "unavailable")
    return {
        "state": state,
        "provider": "openrouter",
        "model": get_openai_model(),
        "reviewer_enabled": is_reviewer_enabled(),
    }


def is_reviewer_enabled() -> bool:
    return os.getenv("ENABLE_REVIEWER_AGENT", "true").strip().lower() not in {
        "0", "false", "no", "off",
    }


def _env_number(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return value if minimum <= value <= maximum else default


def _create_openai_client(api_key: str, timeout: float) -> Any:
    # Import is deliberately deferred: mock mode and missing-key startup do not need the SDK.
    from openai import OpenAI

    return OpenAI(
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        timeout=timeout,
        max_retries=0,
    )


def _get_client(api_key: str) -> Any:
    global _client, _client_key
    with _client_lock:
        if _client is None or _client_key != api_key:
            timeout = _env_number("OPENAI_TIMEOUT_SECONDS", 30.0, 1.0, 120.0)
            _client = _create_openai_client(api_key, timeout)
            _client_key = api_key
        return _client


def reset_openai_client() -> None:
    """Test helper; also useful after runtime credential rotation."""
    global _client, _client_key
    with _client_lock:
        _client = None
        _client_key = None


def _safe_payload(payload: Any) -> str:
    """Serialize bounded input without leaking arbitrary object representations."""
    max_chars = int(_env_number("OPENAI_MAX_INPUT_CHARS", 24000, 1000, 100000))
    text = json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":"))
    if len(text) <= max_chars:
        return text
    return json.dumps(
        {"truncated": True, "payload_prefix": text[:max_chars]},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _fallback(
    fallback_factory: Callable[[], Dict[str, Any]],
    task_name: str,
    model: str,
    source: str,
    reason: Optional[str],
) -> Dict[str, Any]:
    if reason:
        logger.warning("AI task fallback task=%s reason=%s", task_name, reason)
    return {
        "data": fallback_factory(),
        "source": source,
        "model": model,
        "fallback_reason": reason,
    }


def _response_format(task_name: str) -> Dict[str, Any]:
    """Use strict Structured Outputs for the two production agents."""
    if task_name == "strategy":
        from prompts.strategy_prompt import STRATEGY_JSON_SCHEMA
        schema = STRATEGY_JSON_SCHEMA
    elif task_name == "reviewer":
        from prompts.reviewer_prompt import REVIEWER_JSON_SCHEMA
        schema = REVIEWER_JSON_SCHEMA
    else:
        return {"type": "json_object"}
    return {
        "type": "json_schema",
        "json_schema": {"name": "%s_result" % task_name, "strict": True, "schema": schema},
    }


def run_ai_json_task(
    system_prompt: str,
    user_payload: Dict[str, Any],
    task_name: str,
    fallback_factory: Callable[[], Dict[str, Any]],
) -> Dict[str, Any]:
    """Run one synchronous JSON-only task and always return usable data."""
    mode = get_ai_mode()
    model = get_openai_model()
    if mode == "mock":
        return _fallback(fallback_factory, task_name, model, "mock", None)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return _fallback(
            fallback_factory, task_name, model, "fallback", "missing_api_key"
        )

    try:
        client = _get_client(api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": _safe_payload(user_payload)},
            ],
            response_format=_response_format(task_name),
            temperature=0.2,
            max_tokens=int(
                _env_number("OPENAI_MAX_OUTPUT_TOKENS", 1800, 200, 8000)
            ),
            # OpenRouter should only route to providers that support response_format.
            extra_body={"provider": {"require_parameters": True}},
        )
        content = _extract_response_content(response)
        parsed = json.loads(content or "")
        if not isinstance(parsed, dict):
            raise ValueError("response_not_json_object")
        logger.info("OpenRouter task completed task=%s model=%s", task_name, model)
        return {
            "data": parsed,
            "source": "openrouter",
            "model": model,
            "fallback_reason": None,
        }
    except (json.JSONDecodeError, ValueError, TypeError, IndexError, AttributeError):
        return _fallback(
            fallback_factory, task_name, model, "fallback", "invalid_json_response"
        )
    except Exception as exc:  # SDK/network errors must never fail the analysis pipeline.
        return _fallback(
            fallback_factory,
            task_name,
            model,
            "fallback",
            "openrouter_%s" % type(exc).__name__.lower(),
        )


def _extract_response_content(response: Any) -> str:
    """Normalize OpenRouter's OpenAI-compatible message content."""
    content = response.choices[0].message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(getattr(block, "text", None), str):
                parts.append(block.text)
        return "".join(parts)
    raise TypeError("unsupported_message_content")


class OpenAIService:
    """Backward-compatible facade for older callers."""

    def __init__(self) -> None:
        self.mode = get_ai_mode()
        self.model = get_openai_model()
        self.enabled = get_ai_status()["state"] == "configured"

    def generate_structured_report(self, prompt: str) -> Dict[str, Any]:
        return run_ai_json_task(
            "Return a JSON object for the supplied export-analysis request.",
            {"prompt": prompt},
            "structured_report",
            lambda: {"message": "mock-safe structured report"},
        )


def generate_ai_strategy_summary(context: Dict[str, Any]) -> str:
    """Backward-compatible wrapper; the production pipeline uses one unified task."""
    from prompts.strategy_prompt import STRATEGY_SYSTEM_PROMPT

    country = str(context.get("recommended_country", "추천 국가"))
    fallback = lambda: {
        "executive_summary": "%s 진출 시 입력된 위험·인증 근거를 우선 확인해야 합니다." % country
    }
    result = run_ai_json_task(
        STRATEGY_SYSTEM_PROMPT,
        context,
        "legacy_strategy_summary",
        fallback,
    )
    value = result["data"].get("executive_summary")
    return value if isinstance(value, str) and value else fallback()["executive_summary"]


def generate_ai_roadmap_comment(context: Dict[str, Any]) -> str:
    """Backward-compatible deterministic helper retained for older imports."""
    country = str(context.get("recommended_country", "추천 국가"))
    certifications = context.get("required_certifications", [])
    certification_text = ", ".join(certifications[:2]) if isinstance(certifications, list) else "핵심 인증"
    return "%s 진출 전 %s 준비와 핵심 리스크 대응 계획을 문서화하세요." % (
        country,
        certification_text or "핵심 인증",
    )
