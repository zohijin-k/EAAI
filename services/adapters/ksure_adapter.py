import json
import os
import time
import logging
import threading
from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests


KSURE_RISK_INDEX_URL = "https://apis.data.go.kr/B552696/ksight/riskindex"
DATASET_NAME = "한국무역보험공사_국가별 업종별 위험지수"
logger = logging.getLogger("eaai.ksure")

COUNTRY_NAME_MAP = {
    "United States": "미국",
    "Vietnam": "베트남",
    "United Arab Emirates": "아랍에미리트",
    "Japan": "일본",
}

# Simple industry -> K-SURE 업종(biztypNm/biztypCd) 매핑.
INDUSTRY_MAP = [
    {
        "keywords": ["food", "식품", "kimchi", "김치", "beverage", "snack", "sauce", "agri", "frozen"],
        "biztypNm": "식료품 제조업",
        "biztypCd": "10",
    },
    {
        "keywords": ["cosmetic", "화장품", "beauty", "chemical", "화학"],
        "biztypNm": "화학물질 및 화학제품 제조업",
        "biztypCd": "20",
    },
    {
        "keywords": ["textile", "섬유", "apparel", "clothing", "fabric"],
        "biztypNm": "섬유제품 제조업",
        "biztypCd": "13",
    },
    {
        "keywords": ["machinery", "기계", "machine", "equipment"],
        "biztypNm": "기타 기계 및 장비 제조업",
        "biztypCd": "29",
    },
    {
        "keywords": ["electronics", "전자", "electronic", "device", "semiconductor", "반도체"],
        "biztypNm": "전자부품·컴퓨터·영상·음향 및 통신장비 제조업",
        "biztypCd": "26",
    },
]

# ── 기본값 (환경변수로 조정 가능) ───────────────────────────────
_DATASET_CACHE_TTL_SECONDS = 1800        # fresh(=LIVE) 캐시 유효시간 30분
_RECENT_SUCCESS_TTL_SECONDS = 86400      # stale 재사용 최대 24시간

# fresh 캐시: 이 시간 안에서는 LIVE로 즉시 반환
_dataset_cache: Dict[str, Any] = {"items": None, "fetched_at": 0.0}
# 최근 성공(stale 재사용 가능) 캐시
_successful_dataset_cache: Dict[str, Any] = {"items": None, "fetched_at": 0.0}

# 갱신 상태(안전한 요약 값만 보관 — 원문 예외/키 미보관)
_state: Dict[str, Any] = {
    "last_refresh_attempt_at": None,
    "last_refresh_success_at": None,
    "last_refresh_error": None,
    # 실패 분류(timeout/http_5xx/rate_limited/auth/quota/malformed/...)와 재시도 금지 시각.
    "last_failure_kind": None,
    "cooldown_until": 0.0,
}

# single-flight: 캐시 만료/콜드 시 외부 조회를 한 번만 수행하도록 보호
_refresh_lock = threading.Lock()

# 한 번의 스캔(=refresh) 동안의 문맥. 스캔은 항상 _refresh_lock 을 쥔 한 스레드에서만
# 돌기 때문에 thread-local 로 충분하다. _fetch_ksure_page 의 시그니처(api_key, page_number)를
# 바꾸지 않으려고(테스트 대역과 호환) 마감 시각과 실패 정보를 여기로 주고받는다.
_scan_ctx = threading.local()

# 재시도해도 결과가 같을 실패: 즉시 스캔을 멈추고 쿨다운에 들어간다.
NON_RETRYABLE_FAILURES = {"auth", "rate_limited", "quota", "malformed", "http_4xx", "upstream_error"}

# data.go.kr 공통 resultCode 중 '키/권한' 과 '호출 한도' 에 해당하는 값
_AUTH_RESULT_CODES = {"20", "30", "31", "32", "33"}
_QUOTA_RESULT_CODES = {"22"}


class _PageFailure(Exception):
    """단일 페이지 조회 실패 분류 (원문 메시지/URL 을 담지 않는다)."""

    def __init__(self, kind: str, retry_after: Optional[int] = None) -> None:
        super().__init__(kind)
        self.kind = kind
        self.retry_after = retry_after


# ── 환경변수 설정 (검증 + 안전한 기본값) ─────────────────────────
def _cfg_int(name: str, default: int, minimum: int = 1, maximum: int = 100000) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(float(raw))
    except (TypeError, ValueError):
        logger.warning("Invalid %s=%r, using default %s", name, raw, default)
        return default
    if value < minimum or value > maximum:
        logger.warning("Out-of-range %s=%s, using default %s", name, value, default)
        return default
    return value


def _cache_ttl() -> int:
    return _cfg_int("KSURE_CACHE_TTL_SECONDS", _DATASET_CACHE_TTL_SECONDS)


def _stale_max_age() -> int:
    return _cfg_int("KSURE_STALE_CACHE_MAX_AGE_SECONDS", _RECENT_SUCCESS_TTL_SECONDS)


def _failure_cooldown() -> int:
    """실패 후 외부 재조회를 멈추는 시간(초). 0 이면 쿨다운을 쓰지 않는다."""
    return _cfg_int("KSURE_FAILURE_COOLDOWN_SECONDS", 60, minimum=0, maximum=3600)


def _iso(timestamp: float) -> str:
    # 타임존 오프셋을 붙여(예: +09:00) 서버 위치가 바뀌어도 시각을 오해하지 않게 한다.
    return datetime.fromtimestamp(timestamp).astimezone().isoformat(timespec="seconds")


def _in_cooldown(now: float) -> bool:
    return now < float(_state.get("cooldown_until") or 0.0)


def reset_caches() -> None:
    """테스트/재시작용 캐시 초기화."""
    _dataset_cache["items"] = None
    _dataset_cache["fetched_at"] = 0.0
    _successful_dataset_cache["items"] = None
    _successful_dataset_cache["fetched_at"] = 0.0
    _state["last_refresh_attempt_at"] = None
    _state["last_refresh_success_at"] = None
    _state["last_refresh_error"] = None
    _state["last_failure_kind"] = None
    _state["cooldown_until"] = 0.0


def resolve_industry_target(industry: str = "", product: str = "") -> Optional[Dict[str, str]]:
    text = ("%s %s" % (industry or "", product or "")).lower()
    for entry in INDUSTRY_MAP:
        if any(keyword.lower() in text for keyword in entry["keywords"]):
            return {"biztypNm": entry["biztypNm"], "biztypCd": entry["biztypCd"]}
    return None


# ── 캐시 상태 판정 ───────────────────────────────────────────────
def _fresh_valid(now: float) -> bool:
    items = _dataset_cache.get("items")
    return items is not None and (now - _dataset_cache.get("fetched_at", 0.0)) < _cache_ttl()


def _success_valid(now: float) -> bool:
    items = _successful_dataset_cache.get("items")
    return items is not None and (now - _successful_dataset_cache.get("fetched_at", 0.0)) < _stale_max_age()


def _build_meta(now: float, status: str, fetched_at_ts: Optional[float], is_stale: bool,
                fallback_reason: Optional[str]) -> Dict[str, Any]:
    return {
        "status": status,
        "source_state": status,
        "fetched_at": _iso(fetched_at_ts) if fetched_at_ts else None,
        "cache_age_seconds": int(now - fetched_at_ts) if fetched_at_ts else None,
        "cache_ttl_seconds": _cache_ttl(),
        "is_stale": is_stale,
        "last_refresh_attempt_at": _state["last_refresh_attempt_at"],
        "last_refresh_success_at": _state["last_refresh_success_at"],
        "last_refresh_error": _state["last_refresh_error"],
        "last_failure_kind": _state["last_failure_kind"],
        "fallback_reason": fallback_reason,
    }


def _serve_recent_or_empty(now: float, fallback_reason: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if _success_valid(now):
        logger.info("K-SURE recent-success cache used (stale)")
        items = _successful_dataset_cache["items"]
        meta = _build_meta(now, "cached", _successful_dataset_cache["fetched_at"], True, "stale_cache")
        meta["dataset_sha256"] = dataset_fingerprint(items)
        return items, meta
    return [], _build_meta(now, "mock", None, False, fallback_reason)


# id() 만 비교하면 해제된 리스트의 id 가 재사용될 때 엉뚱한 지문을 돌려준다(테스트로 확인).
# 그래서 리스트 객체 자체를 붙잡아 두고 'is' 로 비교한다. 캐시 리스트는 제자리 수정하지 않는다.
_fingerprint_memo: Dict[str, Any] = {"obj": None, "sha256": None}


def dataset_fingerprint(items: Optional[List[Dict[str, Any]]]) -> Optional[str]:
    """분석에 쓴 K-SURE 데이터셋의 SHA-256 (키 정렬 JSON 기준).

    같은 지문이면 같은 원천 데이터로 계산했다는 뜻이라, 나중에 결과를 재현·대조할 때 쓴다.
    캐시된 리스트 객체가 바뀔 때만 다시 계산한다.
    """
    if not items:
        return None
    if _fingerprint_memo["obj"] is items and _fingerprint_memo["sha256"]:
        return _fingerprint_memo["sha256"]
    import hashlib
    canonical = json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    _fingerprint_memo["obj"], _fingerprint_memo["sha256"] = items, digest
    return digest


# ── 외부 조회 (bounded timeout + retry) ─────────────────────────
def _dataset_has_required(items: List[Dict[str, Any]]) -> bool:
    """분석에 필요한 매핑 국가가 최소 1개 이상 포함되어야 '사용 가능한' 실데이터로 인정."""
    have = {str(it.get("ctryNm", "")).strip() for it in items}
    return len(have & set(COUNTRY_NAME_MAP.values())) >= 1


def _scan_pages(start_ts: float, budget: Optional[int] = None) -> List[Dict[str, Any]]:
    api_key = os.getenv("KSURE_API_KEY", "").strip()
    if not api_key:
        return []
    max_pages = _cfg_int("KSURE_MAX_PAGES", 10, minimum=1, maximum=50)
    total_timeout = budget if budget is not None else _cfg_int(
        "KSURE_TOTAL_TIMEOUT_SECONDS", 60, minimum=3, maximum=180
    )
    wanted = set(COUNTRY_NAME_MAP.values())

    # 페이지 조회 함수가 재시도·타임아웃을 이 마감 시각 안에서만 쓰도록 문맥을 넘긴다.
    _scan_ctx.deadline = start_ts + total_timeout
    _scan_ctx.failure = None
    _scan_ctx.retry_after = None

    all_items: List[Dict[str, Any]] = []
    seen_countries = set()
    for page_number in range(1, max_pages + 1):
        if (time.time() - start_ts) > total_timeout:
            logger.warning("K-SURE scan hit total timeout (%ss) at page %s", total_timeout, page_number)
            if not all_items and not _scan_ctx.failure:
                _scan_ctx.failure = "budget_exhausted"
            break
        payload = _fetch_ksure_page(api_key=api_key, page_number=page_number)
        if not payload:
            # 이전 구현은 실패한 페이지를 건너뛰고(continue) 다음 페이지를 계속 호출했다.
            # 401·429·한도초과처럼 모든 페이지가 똑같이 실패하는 상황에서 요청 1건이
            # 최대 10페이지 x 3회를 두드리게 되므로, 실패하면 스캔을 멈춘다.
            if not _scan_ctx.failure:
                _scan_ctx.failure = "page_failed"
            logger.warning("K-SURE scan stopped at page %s (%s)", page_number, _scan_ctx.failure)
            break
        items = _extract_items(payload)
        if not items:
            break
        all_items.extend(items)
        for it in items:
            seen_countries.add(str(it.get("ctryNm", "")).strip())
        # 필요한 국가를 모두 찾으면 조기 종료 (스캔 시간 단축)
        if wanted.issubset(seen_countries):
            logger.info("K-SURE early stop: all required countries found by page %s", page_number)
            break
        if len(items) < 100:
            break
    return all_items


def _do_live_fetch_core(now: float, budget: Optional[int] = None) -> bool:
    """실제 외부 조회 + 캐시 원자적 갱신. 호출자가 _refresh_lock을 보유한다고 가정.

    필수 국가가 없는 '부분 응답'은 live로 인정하지 않고 이전 캐시를 보존한다
    (부분 데이터를 live로 잘못 라벨링하는 것을 방지).
    """
    _state["last_refresh_attempt_at"] = _iso(now)
    _scan_ctx.failure = None
    _scan_ctx.retry_after = None
    try:
        items = _scan_pages(now, budget)
    except Exception as exc:  # noqa: BLE001 - 외부 호출 방어
        _state["last_refresh_error"] = "K-SURE 조회 예외 (%s)" % type(exc).__name__
        logger.warning("K-SURE refresh exception: %s", type(exc).__name__)
        _start_cooldown("exception", None)
        return False

    failure = getattr(_scan_ctx, "failure", None)
    if items and _dataset_has_required(items):
        ts = time.time()
        _dataset_cache["items"] = items
        _dataset_cache["fetched_at"] = ts
        _successful_dataset_cache["items"] = items
        _successful_dataset_cache["fetched_at"] = ts
        _state["last_refresh_success_at"] = _iso(ts)
        # 중간 페이지에서 멈췄더라도 받은 행은 실제 데이터다. 국가별로 행이 없으면
        # fetch_country_risk 가 {} 를 돌려 그 국가만 mock 으로 표시된다.
        _state["last_refresh_error"] = (
            None if not failure else "일부 페이지 조회 실패 (%s) — 받은 행만 사용" % failure
        )
        _state["last_failure_kind"] = None
        _state["cooldown_until"] = 0.0
        _persist_cache(items, ts)
        logger.info("K-SURE refresh success (%s items, required countries present)", len(items))
        return True

    if items:
        # 데이터는 받았지만 필수 국가 누락 -> 이전 캐시 보존, live로 승격하지 않음
        _state["last_refresh_error"] = "부분 응답 (필수 국가 누락 %s items)" % len(items)
        logger.warning("K-SURE refresh incomplete: required countries missing (%s items)", len(items))
        _start_cooldown(failure or "partial", getattr(_scan_ctx, "retry_after", None))
        return False

    _state["last_refresh_error"] = "K-SURE 조회 실패 (%s)" % (failure or "데이터 없음")
    logger.warning("K-SURE refresh returned no data (%s)", failure or "empty")
    _start_cooldown(failure or "empty", getattr(_scan_ctx, "retry_after", None))
    return False


def _start_cooldown(kind: str, retry_after: Optional[int]) -> None:
    """실패 직후 일정 시간 외부 재조회를 막는다 (negative caching / circuit-open).

    쿨다운이 없으면 한 분석 요청 안에서 후보 4개국이 각각 콜드 조회를 다시 시도하고,
    stale 구간에서는 요청마다 백그라운드 갱신을 새로 띄워 장애 난 API 를 계속 두드린다.
    429 의 Retry-After 가 더 길면 그 값을 따른다.
    """
    _state["last_failure_kind"] = kind
    cooldown = _failure_cooldown()
    if retry_after:
        cooldown = max(cooldown, min(int(retry_after), 3600))
    _state["cooldown_until"] = time.time() + cooldown if cooldown > 0 else 0.0


def _background_budget() -> int:
    # 백그라운드/웜업 조회는 아무도 대기하지 않으므로 넉넉하게(완전한 데이터 확보 우선)
    return _cfg_int("KSURE_TOTAL_TIMEOUT_SECONDS", 60, minimum=3, maximum=180)


def _cold_budget() -> int:
    # 콜드 포그라운드(드묾)는 심사위원이 잠깐 대기할 수 있으므로 짧게 제한
    return _cfg_int("KSURE_COLD_TOTAL_TIMEOUT_SECONDS", 15, minimum=3, maximum=60)


def _trigger_background_refresh() -> bool:
    """single-flight 백그라운드 갱신. 이미 갱신 중이면 아무것도 하지 않는다."""
    if not _refresh_lock.acquire(blocking=False):
        logger.info("K-SURE refresh already in progress (single-flight)")
        return False

    def worker() -> None:
        try:
            _do_live_fetch_core(time.time(), budget=_background_budget())
        finally:
            _refresh_lock.release()

    threading.Thread(target=worker, name="ksure-refresh", daemon=True).start()
    return True


def _fresh_result(now: float) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    meta = _build_meta(now, "live", _dataset_cache["fetched_at"], False, None)
    meta["dataset_sha256"] = dataset_fingerprint(_dataset_cache["items"])
    return _dataset_cache["items"], meta


def get_dataset() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """공개 진입점: (items, meta) 반환. 판단 요청을 30~60초 블로킹하지 않는다.

    - fresh 캐시 유효 -> LIVE 즉시 반환
    - fresh 만료 + 이전 성공 캐시 존재 -> stale(CACHED) 즉시 반환 + 백그라운드 갱신 (stale-while-revalidate)
    - 캐시 전무(콜드) -> single-flight 로 bounded 동기 조회 (없으면 mock)
    """
    now = time.time()
    api_key = os.getenv("KSURE_API_KEY", "").strip()

    if _fresh_valid(now):
        return _fresh_result(now)

    if not api_key:
        return _serve_recent_or_empty(now, "no_api_key")

    # 직전 갱신이 실패했다면 쿨다운 동안 외부 호출 없이 즉시 stale/mock 으로 응답한다.
    if _in_cooldown(now):
        return _serve_recent_or_empty(now, "upstream_cooldown")

    # stale-while-revalidate: 이전 성공 데이터가 있으면 즉시 반환하고 백그라운드로 갱신
    if _success_valid(now):
        _trigger_background_refresh()
        return _serve_recent_or_empty(now, "stale_while_revalidate")

    # 콜드(캐시 전무): single-flight. 리더 요청만 bounded 동기 조회를 수행하고,
    # 이미 갱신(예: 기동 웜업)이 진행 중이면 기다리지 않고 즉시 mock 폴백한다.
    # -> 심사위원 요청이 웜업 완료를 30~60초 대기하는 상황을 방지.
    if _refresh_lock.acquire(blocking=False):
        try:
            now = time.time()
            if _fresh_valid(now):
                return _fresh_result(now)
            if _success_valid(now):
                return _serve_recent_or_empty(now, "stale_cache")
            if _in_cooldown(now):
                return _serve_recent_or_empty(now, "upstream_cooldown")
            _do_live_fetch_core(now, budget=_cold_budget())
            now = time.time()
            if _fresh_valid(now):
                return _fresh_result(now)
            return _serve_recent_or_empty(now, "cold_fetch_failed")
        finally:
            _refresh_lock.release()
    # 다른 갱신 진행 중 -> 대기 없이 즉시 폴백 (있으면 stale, 없으면 mock)
    return _serve_recent_or_empty(time.time(), "refresh_in_progress")


def fetch_risk_index_dataset(
    max_pages: int = 10, force_refresh: bool = False
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """하위호환 래퍼. 내부적으로 get_dataset()을 사용한다."""
    if force_refresh:
        with _refresh_lock:
            _do_live_fetch_core(time.time(), budget=_background_budget())
    return get_dataset()


def warm_up_cache() -> Dict[str, Any]:
    """서버 기동 시 백그라운드로 공공데이터 캐시를 예열한다 (비블로킹).

    - PUBLIC_DATA_MODE != real 또는 키 없음 -> 스킵 (readiness는 mock으로 표시)
    - 실패해도 서버 기동을 막지 않는다.
    """
    mode = os.getenv("PUBLIC_DATA_MODE", "mock").strip().lower()
    api_key = os.getenv("KSURE_API_KEY", "").strip()
    if mode != "real" or not api_key:
        logger.info("K-SURE warm-up skipped (mode=%s, key=%s)", mode, "present" if api_key else "absent")
        return {"warming": False, "reason": "disabled_or_no_key"}
    started = _trigger_background_refresh()
    logger.info("K-SURE warm-up %s", "started" if started else "already-running")
    return {"warming": True, "started": started}


def get_cache_status() -> Dict[str, Any]:
    """readiness 용 스냅샷 — 외부 조회를 절대 트리거하지 않는다."""
    now = time.time()
    mode = os.getenv("PUBLIC_DATA_MODE", "mock").strip().lower()
    api_key_present = bool(os.getenv("KSURE_API_KEY", "").strip())
    refreshing = _refresh_lock.locked()

    if _fresh_valid(now):
        state = "live"
        cache_ready = True
        fetched_at = _dataset_cache["fetched_at"]
    elif _success_valid(now):
        state = "cached"
        cache_ready = True
        fetched_at = _successful_dataset_cache["fetched_at"]
    elif mode != "real" or not api_key_present:
        state = "mock"
        cache_ready = False
        fetched_at = None
    elif refreshing:
        state = "warming"
        cache_ready = False
        fetched_at = None
    else:
        state = "unavailable"
        cache_ready = False
        fetched_at = None

    return {
        "state": state,
        "cache_ready": cache_ready,
        "is_stale": state == "cached",
        "cache_age_seconds": int(now - fetched_at) if fetched_at else None,
        "cache_ttl_seconds": _cache_ttl(),
        "refreshing": refreshing,
        "last_success_at": _state["last_refresh_success_at"],
        "last_refresh_attempt_at": _state["last_refresh_attempt_at"],
        "last_error": _state["last_refresh_error"],
        "last_failure_kind": _state["last_failure_kind"],
        "cooldown_remaining_seconds": max(0, int(float(_state["cooldown_until"] or 0.0) - now)),
        "public_data_mode": mode,
    }


# ── 국가/업종 필터링 ─────────────────────────────────────────────
def fetch_country_risk(
    country: str,
    industry: str = "",
    product: str = "",
    max_pages: int = 10,
) -> Dict[str, Any]:
    # 실데이터를 쓰지 못한 경우에도 '왜' 못 썼는지(fallback_reason)를 돌려줘
    # 응답에서 예시 데이터로 대체된 이유를 국가별로 구분할 수 있게 한다.
    korean_country_name = COUNTRY_NAME_MAP.get(country)
    if not korean_country_name:
        return {"connected": False, "fallback_reason": "country_not_mapped"}

    all_items, meta = get_dataset()
    if not all_items:
        return {"connected": False, "fallback_reason": meta.get("fallback_reason") or "no_data"}

    country_items = [
        item for item in all_items
        if str(item.get("ctryNm", "")).strip() == korean_country_name
    ]
    if not country_items:
        logger.info("K-SURE target country not found in dataset: %s", country)
        return {"connected": False, "fallback_reason": "country_not_in_dataset"}

    industry_target = resolve_industry_target(industry, product)
    selected_item, match_type = _select_item_for_industry(country_items, industry_target)

    return {
        "connected": True,
        "country": country,
        "country_kor": korean_country_name,
        "risk_index": selected_item.get("riskIdx"),
        "country_code": selected_item.get("ctryCd"),
        "country_name": selected_item.get("ctryNm"),
        "industry_code": selected_item.get("biztypCd"),
        "industry_name": selected_item.get("biztypNm"),
        "industry_match_type": match_type,
        "source": "K-SURE",
        "dataset_name": DATASET_NAME,
        "data_status": meta["status"],
        "source_state": meta["source_state"],
        "is_stale": meta["is_stale"],
        "fetched_at": meta["fetched_at"],
        "cache_age_seconds": meta["cache_age_seconds"],
        "cache_ttl_seconds": meta["cache_ttl_seconds"],
        "last_refresh_success_at": meta["last_refresh_success_at"],
        "fallback_reason": meta["fallback_reason"],
        "dataset_sha256": meta.get("dataset_sha256"),
        "riskIdx": selected_item.get("riskIdx"),
        "ctryCd": selected_item.get("ctryCd"),
        "ctryNm": selected_item.get("ctryNm"),
        "biztypCd": selected_item.get("biztypCd"),
        "biztypNm": selected_item.get("biztypNm"),
        "raw_items_count": len(country_items),
        "scanned_items_count": len(all_items),
    }


def _select_item_for_industry(
    country_items: List[Dict[str, Any]],
    industry_target: Optional[Dict[str, str]],
) -> tuple:
    if industry_target:
        target_name = industry_target["biztypNm"]
        target_code = industry_target["biztypCd"]
        for item in country_items:
            if str(item.get("biztypNm", "")).strip() == target_name:
                return item, "exact_name"
        for item in country_items:
            if str(item.get("biztypCd", "")).strip() == target_code:
                return item, "code"
        for item in country_items:
            biztyp_nm = str(item.get("biztypNm", "")).strip()
            if biztyp_nm and (target_name in biztyp_nm or biztyp_nm in target_name):
                return item, "partial"
    representative = _most_common_by_risk_index(country_items)
    return representative, "representative"


def _most_common_by_risk_index(country_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    risk_values = [
        str(item.get("riskIdx")).strip()
        for item in country_items
        if item.get("riskIdx") is not None
    ]
    if not risk_values:
        return country_items[0]
    most_common_value = Counter(risk_values).most_common(1)[0][0]
    for item in country_items:
        if str(item.get("riskIdx")).strip() == most_common_value:
            return item
    return country_items[0]


def fetch_credit_rating(country: str) -> Dict[str, Any]:
    return {}


def fetch_buyer_risk(country: str) -> Dict[str, Any]:
    return {}


# ── 선택적 캐시 영속화 (기본 OFF) ────────────────────────────────
def _persistence_path() -> Optional[str]:
    if os.getenv("ENABLE_CACHE_PERSISTENCE", "false").strip().lower() != "true":
        return None
    return os.getenv("KSURE_CACHE_FILE", "").strip() or os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        ".ksure_cache.json",
    )


def _persist_cache(items: List[Dict[str, Any]], ts: float) -> None:
    path = _persistence_path()
    if not path:
        return
    try:  # 원자적 쓰기 (tmp + rename). 비밀키는 저장하지 않음.
        tmp = "%s.tmp" % path
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"items": items, "fetched_at": ts}, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("K-SURE cache persist failed: %s", type(exc).__name__)


def load_persisted_cache() -> bool:
    """서버 기동 시 영속 캐시를 로드해 stale(재사용 가능) 캐시로 표시한다."""
    path = _persistence_path()
    if not path or not os.path.exists(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        items = data.get("items")
        ts = float(data.get("fetched_at", 0.0))
        if not isinstance(items, list) or not items:
            return False
        if (time.time() - ts) >= _stale_max_age():
            return False
        # 로드 데이터는 LIVE가 아니라 stale(재사용 가능) 캐시로만 취급
        _successful_dataset_cache["items"] = items
        _successful_dataset_cache["fetched_at"] = ts
        logger.info("K-SURE persisted cache loaded (%s items, stale)", len(items))
        return True
    except Exception as exc:  # noqa: BLE001 - 손상 파일이 기동을 막지 않도록
        logger.warning("K-SURE persisted cache load failed: %s", type(exc).__name__)
        return False


# ── HTTP / 파싱 유틸 ────────────────────────────────────────────
def _redact_url(url: str) -> str:
    """로그에서 serviceKey(비밀키)를 제거한다."""
    import re
    return re.sub(r"serviceKey=[^&]+", "serviceKey=***", url)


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
    except (TypeError, ValueError):
        return None  # HTTP-date 형식은 지원하지 않고 기본 쿨다운을 쓴다


def _request_page_once(api_key: str, page_number: int, timeout: Tuple[float, float]) -> Dict[str, Any]:
    """HTTP 1회 시도. 성공 시 payload, 실패 시 분류된 _PageFailure 를 던진다."""
    try:
        response = requests.get(
            KSURE_RISK_INDEX_URL,
            params={"serviceKey": api_key, "pageNo": page_number, "numOfRows": 100, "_type": "json"},
            timeout=timeout,
        )
    except requests.Timeout:
        raise _PageFailure("timeout")
    except requests.RequestException:
        raise _PageFailure("connection")

    status = response.status_code
    logger.debug("K-SURE page %s -> HTTP %s (%s)", page_number, status, _redact_url(response.url))
    if status == 429:
        raise _PageFailure("rate_limited", _parse_retry_after(response.headers.get("Retry-After")))
    if status in (401, 403):
        raise _PageFailure("auth")
    if status >= 500:
        raise _PageFailure("http_5xx")
    if status >= 400:
        raise _PageFailure("http_4xx")
    try:
        payload = response.json()
    except ValueError:
        # data.go.kr 은 키 오류 등을 HTTP 200 + XML 본문으로 돌려주기도 한다.
        logger.warning("K-SURE page %s JSON parse failed (xml=%s)",
                       page_number, _looks_like_xml(response.text))
        raise _PageFailure("malformed")
    if not isinstance(payload, dict):
        raise _PageFailure("malformed")
    if not _is_success_response(payload):
        code = _result_code(payload)
        if code in _QUOTA_RESULT_CODES:
            raise _PageFailure("quota")
        if code in _AUTH_RESULT_CODES:
            raise _PageFailure("auth")
        raise _PageFailure("upstream_error")
    return payload


def _fetch_ksure_page(api_key: str, page_number: int) -> Dict[str, Any]:
    """단일 페이지 조회 — bounded (connect/read) timeout + 제한된 재시도. 비밀키는 로그에 노출하지 않는다.

    - timeout/연결 오류/5xx 만 재시도한다. 401·429·한도초과·형식 오류는 재시도해도 같으므로 즉시 포기.
    - 스캔 마감 시각(_scan_ctx.deadline)이 있으면 그 안에서만 시도하고 read timeout 도 남은 시간으로 줄인다.
    - 실패 시 {} 를 돌려주고 분류를 _scan_ctx.failure / retry_after 에 남긴다.
    """
    connect_to = _cfg_int("KSURE_CONNECT_TIMEOUT_SECONDS", 5, minimum=1, maximum=60)
    read_to = _cfg_int("KSURE_READ_TIMEOUT_SECONDS", 12, minimum=1, maximum=60)
    max_retries = _cfg_int("KSURE_MAX_RETRIES", 2, minimum=0, maximum=5)
    deadline = getattr(_scan_ctx, "deadline", None)

    kind = "unknown"
    for attempt in range(max_retries + 1):
        remaining = (deadline - time.time()) if deadline else None
        if remaining is not None and remaining <= 0.2:
            kind = "budget_exhausted" if attempt == 0 else kind
            break
        read_budget = read_to if remaining is None else max(0.2, min(read_to, remaining))
        try:
            return _request_page_once(api_key, page_number, (connect_to, read_budget))
        except _PageFailure as failure:
            kind = failure.kind
            _scan_ctx.retry_after = failure.retry_after
            if kind in NON_RETRYABLE_FAILURES:
                break
        except Exception as exc:  # noqa: BLE001 - 예상 밖 오류도 키 없이 분류만 남긴다
            kind = "exception_%s" % type(exc).__name__.lower()
        if attempt < max_retries:
            pause = min(0.5 * (attempt + 1), 2.0)
            if deadline and time.time() + pause >= deadline:
                break
            time.sleep(pause)

    _scan_ctx.failure = kind
    logger.warning("K-SURE page %s failed (%s)", page_number, kind)
    return {}
