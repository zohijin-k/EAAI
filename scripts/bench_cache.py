#!/usr/bin/env python3
"""K-SURE 캐시 적용 전후 응답시간·외부 호출 수 측정 (합성 테스트).

로컬 모의 K-SURE 서버(페이지당 지연을 주입)를 상대로 /api/analyze-export 를 N번 호출한다.
- no_cache : 매 요청 전에 캐시를 비운다 (캐시가 없을 때의 동작을 흉내)
- cache    : 처음 한 번만 비우고 그대로 둔다 (실제 운영 동작: 첫 요청 cold, 이후 TTL 캐시)

    python scripts/bench_cache.py --requests 20 --latency-ms 150
    python scripts/bench_cache.py --repo-root /tmp/eaai-baseline   # 원래 커밋과 비교

수치는 모두 [합성]: 지연은 주입한 값이고, 실제 K-SURE 응답시간은 측정하지 않았다.
TestClient 로 프로세스 안에서 호출하므로 브라우저-서버 네트워크 시간은 포함되지 않는다.
"""

import argparse
import json
import os
import statistics
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PAYLOAD = {"region": "Jeonbuk", "industry": "food", "product": "kimchi",
           "company_size": "small", "export_experience": "none", "target_country": "United States"}


def _pct(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def run(client, mock, ka, n, clear_each):
    ka.reset_caches()
    mock.reset_counts()
    latencies, statuses = [], []
    for _ in range(n):
        if clear_each:
            ka.reset_caches()
        started = time.perf_counter()
        r = client.post("/api/analyze-export", json=PAYLOAD)
        latencies.append((time.perf_counter() - started) * 1000)
        src = next((s for s in r.json().get("data_sources", []) if s["name"].startswith("K-SURE")), {})
        statuses.append(src.get("data_status"))
    return {
        "requests": n,
        "upstream_calls": mock.calls,
        "calls_per_request": round(mock.calls / n, 2),
        "first_ms": round(latencies[0], 1),
        "median_ms": round(statistics.median(latencies), 1),
        "p95_ms": round(_pct(latencies, 0.95), 1),
        "median_after_first_ms": round(statistics.median(latencies[1:]), 1) if n > 1 else None,
        "data_status": sorted(set(s for s in statuses if s)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", default=os.path.dirname(SCRIPT_DIR))
    parser.add_argument("--port", type=int, default=8153)
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--latency-ms", type=int, default=150)
    parser.add_argument("--json", dest="json_path")
    args = parser.parse_args()

    os.environ.update({
        "PUBLIC_DATA_MODE": "real", "KSURE_API_KEY": "synthetic-bench-key", "AI_MODE": "mock",
        "ENABLE_STARTUP_WARMUP": "false", "ENABLE_CACHE_PERSISTENCE": "false",
        "LOG_LEVEL": "ERROR", "RATE_LIMIT_PER_MINUTE": "100000",
        "KSURE_COLD_TOTAL_TIMEOUT_SECONDS": "30", "ANALYZE_TIMEOUT_SECONDS": "120",
    })
    sys.path.insert(0, SCRIPT_DIR)
    sys.path.insert(0, os.path.abspath(args.repo_root))
    from fastapi.testclient import TestClient
    from mock_ksure_server import MockKsureServer
    import main as app_main
    from services.adapters import ksure_adapter as ka

    mock = MockKsureServer(args.port, latency_ms=args.latency_ms).start()
    ka.KSURE_RISK_INDEX_URL = mock.url
    try:
        with TestClient(app_main.app) as client:
            client.post("/api/analyze-export", json=PAYLOAD)  # import/JIT 워밍업 (측정 제외)
            no_cache = run(client, mock, ka, args.requests, clear_each=True)
            cache = run(client, mock, ka, args.requests, clear_each=False)
    finally:
        mock.stop()
    out = {
        "label": "[합성] mock K-SURE latency=%dms/page, in-process TestClient" % args.latency_ms,
        "repo_root": os.path.abspath(args.repo_root),
        "python": sys.version.split()[0],
        "no_cache": no_cache,
        "cache": cache,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
