#!/usr/bin/env python3
"""외부 API 장애 시나리오별 응답시간·외부 호출 수 측정 (합성 테스트).

로컬 모의 K-SURE 서버(scripts/mock_ksure_server.py)를 띄우고, 캐시가 비어 있는
(cold) 상태에서 /api/analyze-export 를 호출해 다음을 잰다.

    1) 첫 요청의 HTTP 상태·응답시간·그동안 모의 서버가 받은 호출 수
    2) 백그라운드 스레드까지 잦아든 뒤의 총 호출 수
    3) 곧바로 보낸 두 번째 요청의 응답시간·추가 호출 수
    4) 모의 서버를 정상으로 되돌린 뒤 데이터가 다시 live 로 복구되는지

같은 스크립트를 원래 커밋과 수정 후 코드에 각각 돌려 비교한다.

    # 수정 후 (현재 작업 트리)
    python scripts/bench_resilience.py --profile fast
    # 원래 커밋: 다른 폴더에 풀어 놓고 --repo-root 로 지정
    mkdir -p /tmp/eaai-baseline && git archive f583a2f | tar -x -C /tmp/eaai-baseline
    python scripts/bench_resilience.py --profile fast --repo-root /tmp/eaai-baseline

모든 수치는 **[합성]** 이다. 실제 K-SURE API 의 지연·오류 형태와는 다를 수 있다.
"""

import argparse
import json
import os
import statistics
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

PAYLOAD = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}

PROFILES = {
    # 측정 시간을 줄이려고 타임아웃을 축소한 설정. 전후 비교에는 같은 값을 쓴다.
    "fast": {
        "env": {
            "KSURE_CONNECT_TIMEOUT_SECONDS": "1",
            "KSURE_READ_TIMEOUT_SECONDS": "1",
            "KSURE_MAX_RETRIES": "2",
            "KSURE_COLD_TOTAL_TIMEOUT_SECONDS": "3",
            "KSURE_TOTAL_TIMEOUT_SECONDS": "5",
            "ANALYZE_TIMEOUT_SECONDS": "8",
            "KSURE_FAILURE_COOLDOWN_SECONDS": "2",
        },
        "hang_seconds": 4.0,
        "recovery_wait": 2.5,
    },
    # 저장소 기본값 그대로 (hang 시나리오는 수 분이 걸릴 수 있다).
    "default": {"env": {}, "hang_seconds": 40.0, "recovery_wait": 31.0},
}

SCENARIOS = ["ok", "hang", "http500", "http429", "http401", "quota", "malformed", "partial", "empty"]


def _settle(mock, ka, max_wait: float) -> int:
    """백그라운드 호출이 잦아들 때까지(호출 수가 1초간 그대로일 때까지) 기다린다."""
    deadline = time.time() + max_wait
    last = mock.calls
    stable_since = time.time()
    while time.time() < deadline:
        time.sleep(0.2)
        now_calls = mock.calls
        if now_calls != last:
            last = now_calls
            stable_since = time.time()
        elif (time.time() - stable_since) >= 1.0 and not ka._refresh_lock.locked():
            break
    return mock.calls


def _ksure_source(body):
    for src in (body or {}).get("data_sources", []) or []:
        if str(src.get("name", "")).startswith("K-SURE"):
            return src
    return {}


def _request(client):
    started = time.perf_counter()
    response = client.post("/api/analyze-export", json=PAYLOAD)
    elapsed = time.perf_counter() - started
    body = None
    try:
        body = response.json()
    except Exception:  # noqa: BLE001
        pass
    src = _ksure_source(body) if response.status_code == 200 else {}
    return {
        "status": response.status_code,
        "seconds": round(elapsed, 3),
        "data_status": src.get("data_status"),
        "fallback_reason": src.get("fallback_reason"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", default=os.path.dirname(SCRIPT_DIR),
                        help="측정할 코드의 루트 (기본: 이 스크립트가 있는 저장소)")
    parser.add_argument("--port", type=int, default=8151)
    parser.add_argument("--profile", choices=sorted(PROFILES), default="fast")
    parser.add_argument("--scenarios", default=",".join(SCENARIOS))
    parser.add_argument("--settle-max", type=float, default=60.0)
    parser.add_argument("--json", dest="json_path", default=None, help="결과를 JSON 파일로 저장")
    args = parser.parse_args()

    profile = PROFILES[args.profile]
    os.environ.update({
        "PUBLIC_DATA_MODE": "real",
        "KSURE_API_KEY": "synthetic-bench-key",
        "AI_MODE": "mock",
        "ENABLE_STARTUP_WARMUP": "false",
        "ENABLE_CACHE_PERSISTENCE": "false",
        "LOG_LEVEL": "ERROR",
        "RATE_LIMIT_PER_MINUTE": "100000",
    })
    os.environ.update(profile["env"])

    sys.path.insert(0, SCRIPT_DIR)                     # mock_ksure_server
    sys.path.insert(0, os.path.abspath(args.repo_root))  # 측정 대상 코드
    from mock_ksure_server import MockKsureServer
    from fastapi.testclient import TestClient
    import main as app_main
    from services.adapters import ksure_adapter as ka

    mock = MockKsureServer(args.port, hang_seconds=profile["hang_seconds"]).start()
    ka.KSURE_RISK_INDEX_URL = mock.url  # 실제 K-SURE 로는 한 번도 나가지 않는다

    results = []
    with TestClient(app_main.app) as client:
        for scenario in [s for s in args.scenarios.split(",") if s]:
            ka.reset_caches()
            app_main._rate_state.clear()
            mock.set(mode=scenario)
            mock.reset_counts()

            first = _request(client)
            calls_at_response = mock.calls
            calls_settled = _settle(mock, ka, args.settle_max)

            second = _request(client)
            calls_after_second = _settle(mock, ka, args.settle_max)

            mock.set(mode="ok")
            time.sleep(profile["recovery_wait"])
            mock.reset_counts()
            recovery = _request(client)
            _settle(mock, ka, args.settle_max)
            after_recovery = _request(client)

            row = {
                "scenario": scenario,
                "first": first,
                "upstream_calls_at_response": calls_at_response,
                "upstream_calls_settled": calls_settled,
                "second": second,
                "upstream_calls_second": calls_after_second - calls_settled,
                "recovery_first": recovery,
                "recovery_second": after_recovery,
            }
            results.append(row)
            print("%-10s first: HTTP %s %6.2fs %-6s calls=%-3d(settled %-3d) | second: %6.2fs +%d calls | "
                  "recovery: %s -> %s" % (
                      scenario, first["status"], first["seconds"], first["data_status"],
                      calls_at_response, calls_settled, second["seconds"],
                      row["upstream_calls_second"], recovery["data_status"],
                      after_recovery["data_status"]), flush=True)

    mock.stop()
    summary = {
        "label": "[합성] mock K-SURE, profile=%s" % args.profile,
        "repo_root": os.path.abspath(args.repo_root),
        "profile_env": profile["env"],
        "python": sys.version.split()[0],
        "results": results,
        "median_first_seconds": round(statistics.median(r["first"]["seconds"] for r in results), 3),
    }
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
