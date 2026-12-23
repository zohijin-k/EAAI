"""K-SURE 응답 형식 해석. HTTP 호출이나 캐시 상태에 의존하지 않는다."""

from typing import Any, Dict, List, Optional


def _total_count(payload: Dict[str, Any]) -> Optional[int]:
    body = (payload.get("response") or {}).get("body") or payload.get("body") or {}
    try:
        value = int(str(body.get("totalCount")).strip())
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def _extract_items(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    response_wrapper = payload.get("response", {})
    body = response_wrapper.get("body", {})
    items = body.get("items", {})
    item = items.get("item") if isinstance(items, dict) else None
    if item is None:
        body = payload.get("body", {})
        items = body.get("items", {})
        item = items.get("item") if isinstance(items, dict) else None
    if isinstance(item, dict):
        return [item]
    if isinstance(item, list):
        return item
    return []


def _looks_like_xml(text: str) -> bool:
    preview = text.lstrip()[:100]
    return preview.startswith("<?xml") or preview.startswith("<OpenAPI_ServiceResponse")


def _is_success_response(payload: Dict[str, Any]) -> bool:
    response_wrapper = payload.get("response", {})
    header = response_wrapper.get("header", {})
    result_code = header.get("resultCode")
    if result_code in [0, "0", "00"]:
        return True
    legacy_header = payload.get("header", {})
    legacy_result_code = legacy_header.get("resultCode")
    return legacy_result_code in [0, "0", "00"]


def _result_code(payload: Dict[str, Any]) -> str:
    header = payload.get("response", {}).get("header", {}) or payload.get("header", {})
    return str(header.get("resultCode", "")).strip()


def _parse_retry_after(value: Optional[str]) -> Optional[int]:
    try:
        return max(0, int(float(value))) if value else None
    except (TypeError, ValueError, OverflowError):
        return None  # HTTP-date 형식은 지원하지 않고 기본 쿨다운을 쓴다
