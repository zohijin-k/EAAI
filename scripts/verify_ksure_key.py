#!/usr/bin/env python3
"""K-SURE 인증키 유효성과 실데이터 경로를 최소 호출(기본 최대 2회)로 확인한다.

사용자가 `.env`(git 추적 제외)에 KSURE_API_KEY 를 넣은 뒤 직접 실행한다. 이 저장소 작업 중에는
키가 없어 실제 K-SURE 로는 실행하지 않았다(로컬 모의 서버로만 시험).

    # 0회 호출: 키 유무(값은 출력하지 않음)·호출 계획 출력 + 합성 데이터로 오프라인 경로 시험
    python scripts/verify_ksure_key.py --dry-run

    # 실제 호출 (기본 최대 2회). --yes 가 없으면 예상 호출 수만 보여 주고 끝난다.
    python scripts/verify_ksure_key.py --yes --json ksure_check.json

호출 계획
    1회차  운영 코드와 같은 요청(`ksure_adapter._request_page_once`, pageNo=1, numOfRows=100)
           -> 키 유효성, 응답 형식, 실패 분류(auth/quota/malformed/...)를 확인
    2회차  (1회차가 성공했고 1페이지에 매핑 4개국이 다 없을 때만) numOfRows=전체 건수(상한 --max-rows)로
           한 번 더 받아 매핑 4개국 행이 데이터셋에 있는지 확인
    이후   받은 행을 어댑터의 fresh 캐시에 넣고 `main._run_pipeline` 을 돌려 응답의 국가별
           data_source/data_status 가 live 로 나오는지 확인 (추가 외부 호출 0회 — 호출 수 상한으로 강제)

키 보호: 키 값은 화면·로그·결과 파일 어디에도 쓰지 않는다. 결과 파일에는 HTTP 상태 코드, resultCode,
실패 분류, 건수, 필드 존재 여부(필수 필드·날짜로 보이는 필드의 이름)만 남기고 응답 행의 값은 남기지 않는다.
출력 직전에 키 문자열이 섞였는지 다시 검사한다.

종료 코드: 0 = 행을 받음 / 1 = 호출했지만 행을 못 받음(키 오류·한도·형식 오류 등, calls[].failure_kind 참고)
/ 2 = 호출하지 않음(키 없음 또는 --yes 없음).
"""

import argparse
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


def _install_call_counter(max_calls: int):
    """requests.get 을 감싸 호출 수·HTTP 상태를 기록하고 상한을 넘으면 막는다."""
    import requests

    original = requests.get
    record = {"calls": []}

    def counting_get(*args, **kwargs):
        if len(record["calls"]) >= max_calls:
            raise CallBudgetExceeded("call budget %d exhausted" % max_calls)
        entry = {"http_status": None}
        record["calls"].append(entry)
        response = original(*args, **kwargs)
        entry["http_status"] = response.status_code
        return response

    requests.get = counting_get
    return record


def _offline_pipeline_check(rows, ka):
    """받은 행을 fresh 캐시에 넣고 실제 분석 파이프라인을 돌린다(외부 호출 없음)."""
    import main as app_main
    from schemas import AnalyzeExportRequest

    ka.reset_caches()
    now = time.time()
    ka._dataset_cache.update({"items": rows, "fetched_at": now})
    ka._successful_dataset_cache.update({"items": rows, "fetched_at": now})
    result = app_main._run_pipeline(AnalyzeExportRequest(**SAMPLE)).model_dump()
    per_country = [
        {"country": s.get("country"), "data_source": s.get("data_source")}
        for s in result.get("country_scores", [])
    ]
    risk_sources = (result.get("provenance") or {}).get("country_risk_sources", [])
    return {
        "countries_scored": len(per_country),
        "countries_with_ksure_risk": sum(1 for c in per_country if c["data_source"] == "K-SURE"),
        "risk_status_counts": _count(s.get("risk_data_status") for s in risk_sources),
        "fallback_reason_counts": _count(s.get("fallback_reason") for s in risk_sources
                                         if s.get("fallback_reason")),
    }


def _count(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="외부 호출 0회. 계획 출력 + 합성 데이터로 오프라인 경로 시험")
    parser.add_argument("--yes", action="store_true", help="실제 K-SURE 호출에 동의")
    # 사용자 지시: 실제 API 호출은 최대 2회. 3 이상은 인자 단계에서 거부한다.
    parser.add_argument("--max-calls", type=int, default=2, choices=(1, 2),
                        help="외부 호출 상한 (기본·최대 2)")
    parser.add_argument("--max-rows", type=int, default=3000, help="2회차 요청의 numOfRows 상한")
    parser.add_argument("--json", dest="json_path", help="결과 파일 (상태 코드·건수·기준일만)")
    parser.add_argument("--base-url", help="시험용: 모의 서버 주소로 바꿀 때만 사용")
    args = parser.parse_args(argv)

    key = _load_key()
    os.environ.update({"PUBLIC_DATA_MODE": "real", "AI_MODE": "mock", "ENABLE_STARTUP_WARMUP": "false",
                       "ENABLE_CACHE_PERSISTENCE": "false", "LOG_LEVEL": os.getenv("LOG_LEVEL", "WARNING")})
    if key:
        os.environ["KSURE_API_KEY"] = key  # log_safety 가 이 값을 로그에서 지우도록

    from services import log_safety
    log_safety.install()
    from services.adapters import ksure_adapter as ka
    if args.base_url:
        ka.KSURE_RISK_INDEX_URL = args.base_url

    planned = "1회(1페이지가 매핑 4개국을 모두 포함하면) ~ %d회" % args.max_calls
    plan = {
        "endpoint": ka.KSURE_RISK_INDEX_URL if args.base_url else "https://apis.data.go.kr/B552696/ksight/riskindex",
        "key_present": bool(key),
        "planned_upstream_calls": planned,
        "max_upstream_calls": args.max_calls,
    }

    def emit(obj) -> None:
        print(_guard(json.dumps(obj, ensure_ascii=False, indent=2), key))

    if args.dry_run:
        from mock_ksure_server import build_dataset
        import requests
        calls_before = {"n": 0}

        def no_network(*_a, **_k):
            calls_before["n"] += 1
            raise CallBudgetExceeded("dry-run: network disabled")

        requests.get = no_network
        os.environ.setdefault("KSURE_API_KEY", "dry-run-placeholder")
        offline = _offline_pipeline_check(build_dataset(True), ka)
        emit({"mode": "dry-run (외부 호출 0회, 합성 데이터)", "plan": plan,
              "offline_pipeline_with_synthetic_rows": offline,
              "upstream_calls_made": calls_before["n"]})
        return 0

    if not key:
        emit({"error": "KSURE_API_KEY 가 환경변수나 .env 에 없습니다", "plan": plan})
        return 2
    if not args.yes:
        emit({"message": "실제 K-SURE 호출이 %s 발생합니다. 진행하려면 --yes 를 붙이세요." % planned, "plan": plan})
        return 2

    record = _install_call_counter(args.max_calls)
    report = {"mode": "real" if not args.base_url else "test-base-url", "plan": plan, "calls": []}
    connect_to = float(os.getenv("KSURE_CONNECT_TIMEOUT_SECONDS", "5"))
    read_to = float(os.getenv("KSURE_READ_TIMEOUT_SECONDS", "12"))

    # 1회차: 운영 코드와 같은 요청
    rows, total_count = [], None
    try:
        payload = ka._request_page_once(key, 1, (connect_to, read_to))
        rows = ka._extract_items(payload)
        body = (payload.get("response") or {}).get("body") or payload.get("body") or {}
        total_count = body.get("totalCount")
        report["calls"].append({"purpose": "page1_numOfRows100", "result_code": ka._result_code(payload),
                                "failure_kind": None, "rows": len(rows)})
    except ka._PageFailure as failure:
        report["calls"].append({"purpose": "page1_numOfRows100", "failure_kind": failure.kind,
                                "retry_after": failure.retry_after})
    except Exception as exc:  # noqa: BLE001 - 예외 메시지에 URL(키)이 들어갈 수 있어 종류만 남긴다
        report["calls"].append({"purpose": "page1_numOfRows100", "failure_kind": "exception_%s" % type(exc).__name__})

    wanted = set(ka.COUNTRY_NAME_MAP.values())
    found = {str(r.get("ctryNm", "")).strip() for r in rows} & wanted

    # 2회차: 필요할 때만 전체 건수를 한 번에
    if rows and len(found) < len(wanted) and args.max_calls >= 2:
        try:
            n = int(total_count or args.max_rows)
        except (TypeError, ValueError):
            n = args.max_rows
        n = max(1, min(n, args.max_rows))
        try:
            import requests
            response = requests.get(ka.KSURE_RISK_INDEX_URL,
                                    params={"serviceKey": key, "pageNo": 1, "numOfRows": n, "_type": "json"},
                                    timeout=(connect_to, max(read_to, 30.0)))
            payload = response.json()
            more = ka._extract_items(payload) if ka._is_success_response(payload) else []
            report["calls"].append({"purpose": "page1_numOfRows%d" % n, "result_code": ka._result_code(payload),
                                    "rows": len(more)})
            if len(more) > len(rows):
                rows = more
        except Exception as exc:  # noqa: BLE001
            report["calls"].append({"purpose": "page1_numOfRows%d" % n, "failure_kind": "exception_%s" % type(exc).__name__})
        found = {str(r.get("ctryNm", "")).strip() for r in rows} & wanted

    for entry, rec in zip(report["calls"], record["calls"]):
        entry["http_status"] = rec["http_status"]
    report["upstream_calls_made"] = len(record["calls"])
    report["total_count"] = total_count
    report["rows_received"] = len(rows)
    report["required_fields_present"] = bool(rows) and all(f in rows[0] for f in REQUIRED_FIELDS)
    report["mapped_countries_found"] = "%d/%d" % (len(found), len(wanted))
    report["date_like_fields_present"] = _date_fields(rows)

    if rows:
        try:
            report["offline_pipeline"] = _offline_pipeline_check(rows, ka)
        except CallBudgetExceeded:
            report["offline_pipeline"] = {"error": "파이프라인이 추가 외부 호출을 시도해 중단함"}
        report["upstream_calls_made"] = len(record["calls"])

    emit(report)
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            fh.write(_guard(json.dumps(report, ensure_ascii=False, indent=2), key))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
