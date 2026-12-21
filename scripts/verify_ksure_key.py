#!/usr/bin/env python3
"""K-SURE 실키로 운영 조회 경로(전체 조회)를 최대 2회 호출 안에서 확인한다.

사용자가 `.env`(git 추적 제외)에 KSURE_API_KEY 를 넣은 뒤 직접 실행한다.

    # 0회 호출: 키 유무(값은 출력하지 않음)·호출 계획 출력 + 합성 데이터로 오프라인 경로 시험
    python scripts/verify_ksure_key.py --dry-run

    # 실제 호출 (최대 2회). --yes 가 없으면 예상 호출 수만 보여 주고 끝난다.
    python scripts/verify_ksure_key.py --yes --json ksure_check.json

무엇을 호출하나
    운영 코드의 갱신 함수(`ksure_adapter._do_live_fetch_core` -> `_scan_pages`)를 그대로 돌린다.
    1회차 numOfRows=KSURE_PAGE_SIZE(기본 1000) -> totalCount 확인, 모자라면 2회차 numOfRows=totalCount+여유.
    이 스크립트는 KSURE_MAX_PAGES=--max-calls, KSURE_MAX_RETRIES=0 으로 실행하고, requests.get 자체에도
    호출 수 상한을 걸어 자동 재시도·숨은 추가 호출을 포함해 --max-calls(기본·최대 2)를 넘지 못하게 한다.
    조회가 끝나면 상한을 '이미 쓴 횟수'로 낮춘 뒤 분석 파이프라인을 돌린다(추가 호출 0회 강제).
    이어서 받은 실데이터 캐시가 부분 응답·조회 실패에 덮어써지지 않는지 네트워크 없이 확인한다(cache_protection).
    --serve-port 를 주면 받은 데이터를 메모리에 둔 채 로컬 앱을 띄운다(화면 확인용, 외부 호출 0회 강제).

무엇을 남기나 (값이 아니라 판정만)
    - 호출별 HTTP 상태, resultCode, 요청 numOfRows, 받은 행 수, totalCount, 걸린 시간
    - 조회 완료 여부(받은 건수 == totalCount), 캐시 반영 여부
    - 매핑 4개국 각각의 존재 여부·매칭 방식(name/code), 국가별 5개 업종 매칭 방식
    - 데이터에 없는 매핑 국가가 있으면: 이름·코드가 비슷한 국가 후보(ctryNm/ctryCd 만, 위험지수 없음)
    - 업종이 안 맞는 국가가 있으면: 그 국가의 업종명·업종코드 목록(위험지수 없음)
    - /api/ready 의 건수·완료 표시(ready_after_scan), 캐시 보호 확인 결과(cache_protection)
    응답 행 원본·위험지수 값·키는 화면·결과 파일 어디에도 쓰지 않는다. 출력 직전에 키 문자열을 다시 검사한다.

종료 코드: 0 = 전체 조회 완료 + 캐시 반영 / 1 = 호출했지만 완료하지 못함(calls[].failure_kind,
scan.incomplete_reason 참고) / 2 = 호출하지 않음(키 없음 또는 --yes 없음).
"""

import argparse
import difflib
import json
import os
import re
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, ROOT)
sys.path.insert(0, SCRIPT_DIR)

SAMPLE = {"region": "Jeonbuk", "industry": "food", "product": "kimchi",
          "company_size": "small", "export_experience": "none", "target_country": "United States"}
DATE_KEY = re.compile(r"(ym|yyyymm|date|dt$|day|기준|base|stdr|crtr)", re.IGNORECASE)
REQUIRED_FIELDS = ("ctryNm", "biztypNm", "riskIdx")
# 데이터에 없는 매핑 국가의 '후보'를 고르는 단서. 후보는 사람이 보고 확정한다(자동으로 매핑하지 않는다).
CANDIDATE_HINTS = {
    "United States": {"tokens": ("미국", "미합중국", "USA", "United States"), "codes": ("US", "USA", "840")},
    "Vietnam": {"tokens": ("베트남", "Viet"), "codes": ("VN", "VNM", "704")},
    "United Arab Emirates": {"tokens": ("아랍", "에미리트", "에미레이트", "UAE", "Emirates", "두바이"),
                             "codes": ("AE", "ARE", "784")},
    "Japan": {"tokens": ("일본", "Japan"), "codes": ("JP", "JPN", "392")},
}


class CallBudgetExceeded(RuntimeError):
    pass


def _load_key() -> str:
    """환경변수 -> 저장소 .env 순으로 키를 찾는다. 값은 돌려주기만 하고 출력하지 않는다."""
    key = os.getenv("KSURE_API_KEY", "").strip()
    if key:
        return key
    try:
        from dotenv import dotenv_values
        return (dotenv_values(os.path.join(ROOT, ".env")).get("KSURE_API_KEY") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _guard(text: str, key: str) -> str:
    """출력 직전 마지막 검사: 키 원문·URL 인코딩형이 섞였으면 지운다."""
    from services.log_safety import redact
    text = redact(text)
    if key:
        from urllib.parse import quote
        for form in {key, quote(key, safe=""), quote(key)}:
            text = text.replace(form, "***")
    return text


def _date_fields(rows):
    """날짜로 보이는 필드의 '이름'만 돌려준다. 값은 결과 파일에 남기지 않는다."""
    names = set()
    for row in rows:
        for k, v in row.items():
            if DATE_KEY.search(str(k)) and v not in (None, ""):
                names.add(str(k))
    return sorted(names)


def _install_call_counter(max_calls: int, ka):
    """requests.get 을 감싸 호출 수·상태·건수·시간을 기록하고 상한을 넘으면 네트워크에 나가기 전에 막는다."""
    import requests

    original = requests.get
    record = {"calls": [], "limit": max_calls, "blocked": 0}

    def counting_get(*args, **kwargs):
        if len(record["calls"]) >= record["limit"]:
            record["blocked"] += 1
            raise CallBudgetExceeded("call budget %d exhausted" % record["limit"])
        params = kwargs.get("params") or {}
        entry = {"page_no": params.get("pageNo"), "num_rows_requested": params.get("numOfRows"),
                 "http_status": None}
        record["calls"].append(entry)
        started = time.monotonic()
        try:
            response = original(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - 메시지에 URL(키)이 있을 수 있어 종류만
            entry["elapsed_ms"] = int((time.monotonic() - started) * 1000)
            entry["failure_kind"] = "exception_%s" % type(exc).__name__
            raise
        entry["elapsed_ms"] = int((time.monotonic() - started) * 1000)
        entry["http_status"] = response.status_code
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            entry["result_code"] = ka._result_code(payload)
            entry["rows"] = len(ka._extract_items(payload))
            entry["total_count"] = ka._total_count(payload)
        else:
            entry["result_code"] = None
            entry["rows"] = 0
            entry["total_count"] = None
        return response

    requests.get = counting_get
    return record


def _capture_scan(ka):
    """운영 _scan_pages 의 반환값(행 포함)을 메모리에만 잡아 둔다. 파일로 쓰지 않는다."""
    original = ka._scan_pages
    holder = {}

    def wrapped(*args, **kwargs):
        holder["scan"] = original(*args, **kwargs)
        return holder["scan"]

    ka._scan_pages = wrapped
    return holder, original


def _country_candidates(items, country):
    """데이터에 없는 매핑 국가의 이름·코드 후보. (ctryNm, ctryCd) 쌍만, 위험지수 없이."""
    hints = CANDIDATE_HINTS.get(country, {"tokens": (), "codes": ()})
    pairs = sorted({(str(r.get("ctryNm", "")).strip(), str(r.get("ctryCd", "")).strip()) for r in items})
    names = [n for n, _ in pairs]
    close = set()
    for token in hints["tokens"]:
        close.update(difflib.get_close_matches(token, names, n=3, cutoff=0.6))
    out = []
    for name, code in pairs:
        if (name in close or any(t.lower() in name.lower() for t in hints["tokens"])
                or code.upper() in hints["codes"]):
            out.append({"ctryNm": name, "ctryCd": code})
    return out


def _industry_names(rows):
    return sorted({(str(r.get("biztypNm", "")).strip(), str(r.get("biztypCd", "")).strip()) for r in rows})


def _coverage(items, ka):
    """국가별 존재·매칭 방식, 업종별 매칭 방식. 빠진 것이 있을 때만 후보 이름 목록을 덧붙인다."""
    coverage = ka.coverage_report(items)
    for country, entry in coverage.items():
        if not entry["found"]:
            entry["candidates_in_dataset"] = _country_candidates(items, country)
        elif any(kind != "exact_name" for kind in entry["industries"].values()):
            rows, _ = ka._country_rows(items, country)
            entry["industries_in_dataset"] = [{"biztypNm": n, "biztypCd": c} for n, c in _industry_names(rows)]
    return coverage


def _offline_pipeline_check(ka):
    """현재 어댑터 캐시로 실제 분석 파이프라인을 돌린다(외부 호출 없음)."""
    import main as app_main
    from schemas import AnalyzeExportRequest

    result = app_main._run_pipeline(AnalyzeExportRequest(**SAMPLE)).model_dump()
    risk_sources = (result.get("provenance") or {}).get("country_risk_sources", [])
    per_country = [{
        "country": s.get("country"),
        "risk_data_status": s.get("risk_data_status"),
        "industry_match_type": s.get("industry_match_type"),
        "fallback_reason": s.get("fallback_reason"),
    } for s in risk_sources]
    return {
        "countries_scored": len(risk_sources),
        "countries_reported": len(result["country_scores"]),
        "risk_status_counts": _count(s.get("risk_data_status") for s in risk_sources),
        "per_country": per_country,
    }


def _ready_snapshot():
    """/api/ready 의 K-SURE 블록(외부 호출 없음)에서 건수·완료 표시만."""
    import main as app_main
    k = app_main.readiness()["ksure"]
    return {x: k.get(x) for x in ("state", "rows_cached", "cache_total_count", "last_scan", "last_error")}


def _after_refresh(ka, accepted, kept_items):
    status = ka.get_cache_status()
    return {
        "refresh_accepted": bool(accepted),
        "incomplete_reason": (status.get("last_scan") or {}).get("incomplete_reason"),
        "cache_kept": ka._successful_dataset_cache["items"] is kept_items and ka._dataset_cache["items"] is kept_items,
        "state_after": status["state"],
        "rows_cached_after": status["rows_cached"],
    }


def _cache_protection_check(ka, rows, total, record):
    """받은 실데이터 캐시가 부분 응답·조회 실패에 덮어써지지 않는지 확인한다. 외부 호출 0회.

    - partial_response: 페이지 조회 함수를 바꿔 받은 행의 3/4 만(totalCount 는 그대로) 돌려준다(네트워크 없음).
    - upstream_failure: 운영 경로 그대로 갱신을 시도하되, 호출 카운터가 네트워크에 나가기 전에 막는다.
    """
    kept = ka._successful_dataset_cache["items"]
    calls_before, blocked_before = len(record["calls"]), record["blocked"]
    original = ka._fetch_ksure_page

    def partial(api_key, page_number):  # noqa: ARG001 - 운영 함수와 같은 인자
        items = rows[: len(rows) * 3 // 4] if page_number == 1 else []
        return {"response": {"header": {"resultCode": "0"},
                             "body": {"items": {"item": items}, "totalCount": total}}}

    try:
        ka._fetch_ksure_page = partial
        result = {"partial_response": _after_refresh(ka, ka._do_live_fetch_core(time.time()), kept)}
    finally:
        ka._fetch_ksure_page = original
    result["upstream_failure"] = _after_refresh(ka, ka._do_live_fetch_core(time.time()), kept)
    result["upstream_calls_during_check"] = len(record["calls"]) - calls_before
    result["blocked_calls_during_check"] = record["blocked"] - blocked_before
    return result


def _count(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="외부 호출 0회. 계획 출력 + 합성 데이터로 오프라인 경로 시험")
    parser.add_argument("--yes", action="store_true", help="실제 K-SURE 호출에 동의")
    # 사용자 지시: 실제 API 호출은 최대 2회(자동 재시도 포함). 3 이상은 인자 단계에서 거부한다.
    parser.add_argument("--max-calls", type=int, default=2, choices=(1, 2),
                        help="외부 호출 상한 (기본·최대 2, 재시도 포함)")
    parser.add_argument("--json", dest="json_path", help="결과 파일 (상태·건수·매칭 판정만)")
    parser.add_argument("--base-url", help="시험용: 모의 서버 주소로 바꿀 때만 사용")
    parser.add_argument("--serve-port", type=int,
                        help="확인이 끝나면 받은 데이터(메모리에만 둠)로 로컬 앱을 127.0.0.1:이 포트에 띄운다. "
                             "외부 호출은 0회로 막힌다. 화면 확인용, Ctrl+C 로 종료")
    args = parser.parse_args(argv)

    key = _load_key()
    os.environ.update({
        "PUBLIC_DATA_MODE": "real", "AI_MODE": "mock", "ENABLE_STARTUP_WARMUP": "false",
        "ENABLE_CACHE_PERSISTENCE": "false", "LOG_LEVEL": os.getenv("LOG_LEVEL", "WARNING"),
        # 재시도 0회 + 요청 상한 = --max-calls : 운영 스캔이 상한 안에서 스스로 멈추게 한다.
        "KSURE_MAX_RETRIES": "0", "KSURE_MAX_PAGES": str(args.max_calls),
    })
    if key:
        os.environ["KSURE_API_KEY"] = key  # log_safety 가 이 값을 로그에서 지우도록

    from services import log_safety
    log_safety.install()
    from services.adapters import ksure_adapter as ka
    if args.base_url:
        ka.KSURE_RISK_INDEX_URL = args.base_url

    plan = {
        "endpoint": ka.KSURE_RISK_INDEX_URL if args.base_url else "https://apis.data.go.kr/B552696/ksight/riskindex",
        "key_present": bool(key),
        "planned_upstream_calls": "1회(totalCount <= KSURE_PAGE_SIZE) 또는 2회, 최대 %d회(재시도 포함)" % args.max_calls,
        "max_upstream_calls": args.max_calls,
        "page_size": os.getenv("KSURE_PAGE_SIZE", "1000(기본)"),
    }

    def emit(obj) -> None:
        print(_guard(json.dumps(obj, ensure_ascii=False, indent=2), key))

    if args.dry_run:
        from mock_ksure_server import build_dataset
        import requests
        blocked = {"n": 0}

        def no_network(*_a, **_k):
            blocked["n"] += 1
            raise CallBudgetExceeded("dry-run: network disabled")

        requests.get = no_network
        os.environ.setdefault("KSURE_API_KEY", "dry-run-placeholder")
        rows = build_dataset(True, total_rows=1994)
        ka.reset_caches()
        now = time.time()
        for cache in (ka._dataset_cache, ka._successful_dataset_cache):
            cache.update({"items": rows, "fetched_at": now, "total_count": len(rows)})
        emit({"mode": "dry-run (외부 호출 0회, 합성 데이터 1994행)", "plan": plan,
              "coverage_synthetic": _coverage(rows, ka),
              "offline_pipeline_with_synthetic_rows": _offline_pipeline_check(ka),
              "upstream_calls_made": blocked["n"]})
        return 0

    if not key:
        emit({"error": "KSURE_API_KEY 가 환경변수나 .env 에 없습니다", "plan": plan})
        return 2
    if not args.yes:
        emit({"message": "실제 K-SURE 호출이 %s 발생합니다. 진행하려면 --yes 를 붙이세요."
              % plan["planned_upstream_calls"], "plan": plan})
        return 2

    record = _install_call_counter(args.max_calls, ka)
    holder, original_scan = _capture_scan(ka)
    ka.reset_caches()
    try:
        cached = ka._do_live_fetch_core(time.time())
    finally:
        ka._scan_pages = original_scan
    record["limit"] = len(record["calls"])  # 이후 파이프라인은 외부 호출 0회

    scan = holder.get("scan") or {"items": [], "total_count": None, "complete": False,
                                  "requests": 0, "incomplete_reason": "no_scan"}
    rows = scan["items"]
    status = ka.get_cache_status()
    report = {
        "mode": "real" if not args.base_url else "test-base-url",
        "plan": plan,
        "calls": record["calls"],
        "upstream_calls_made": len(record["calls"]),
        "scan": {
            "total_count": scan["total_count"],
            "rows_received": len(rows),
            "complete": scan["complete"],
            "requests": scan["requests"],
            "incomplete_reason": scan["incomplete_reason"],
            "cache_updated": bool(cached),
            "rows_cached": status.get("rows_cached"),
            "last_error": status.get("last_error"),
            "last_failure_kind": status.get("last_failure_kind"),
        },
        "required_fields_present": bool(rows) and all(f in rows[0] for f in REQUIRED_FIELDS),
        "date_like_fields_present": _date_fields(rows),
        "distinct_countries": len({str(r.get("ctryNm", "")).strip() for r in rows}),
    }
    if rows:
        coverage = _coverage(rows, ka)
        report["mapped_countries_found"] = "%d/%d" % (sum(1 for c in coverage.values() if c["found"]),
                                                     len(coverage))
        report["coverage"] = coverage
    if cached:
        report["ready_after_scan"] = _ready_snapshot()
        try:
            report["offline_pipeline"] = _offline_pipeline_check(ka)
        except CallBudgetExceeded:
            report["offline_pipeline"] = {"error": "파이프라인이 추가 외부 호출을 시도해 중단함"}
        report["blocked_extra_calls"] = record["blocked"]  # 조회·파이프라인 중 막힌 호출(0 이어야 함)
        report["cache_protection"] = _cache_protection_check(ka, rows, scan["total_count"], record)
        report["ready_after_protection_check"] = _ready_snapshot()
    else:
        report["blocked_extra_calls"] = record["blocked"]
    report["upstream_calls_made"] = len(record["calls"])

    emit(report)
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            fh.write(_guard(json.dumps(report, ensure_ascii=False, indent=2), key))
    if args.serve_port and cached:
        # 받은 행은 이 프로세스 메모리에만 있다. 카운터 상한이 이미 쓴 횟수라 앱의 갱신 시도도 네트워크에 나가지 않는다.
        import uvicorn
        import main as app_main
        sys.stderr.write("serving cached K-SURE data on http://127.0.0.1:%d (external calls blocked)\n" % args.serve_port)
        sys.stderr.flush()
        uvicorn.run(app_main.app, host="127.0.0.1", port=args.serve_port, log_level="warning")
    return 0 if cached else 1


if __name__ == "__main__":
    raise SystemExit(main())
