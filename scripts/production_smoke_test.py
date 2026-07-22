#!/usr/bin/env python3
"""EAAI 배포/로컬 스모크 & 경량 부하 테스트.

사용법:
    python scripts/production_smoke_test.py --base-url http://127.0.0.1:8001

- K-SURE 외부 API를 과도하게 호출하지 않도록: 콜드 1회로 캐시를 예열한 뒤
  이후 요청은 캐시를 재사용한다.
- 표준 라이브러리만 사용 (추가 의존성 없음).
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

PAYLOAD = {
    "region": "Jeonbuk", "industry": "food", "product": "kimchi",
    "company_size": "small", "export_experience": "none",
    "target_country": "United States",
}

REQUIRED_FIELDS = [
    "recommended_country", "country_scores", "required_certifications",
    "risk_summary", "strategy", "roadmap", "executive_summary", "agent_trace",
]


def _get(base, path, timeout=10):
    t = time.time()
    try:
        with urllib.request.urlopen(base + path, timeout=timeout) as r:
            return r.status, json.loads(r.read()), round((time.time() - t) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, None, round((time.time() - t) * 1000)
    except Exception as e:  # noqa: BLE001
        return None, {"error": type(e).__name__}, round((time.time() - t) * 1000)


def _post(base, path, payload, timeout=90):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(base + path, data=body, headers={"Content-Type": "application/json"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read()), round((time.time() - t) * 1000)
    except urllib.error.HTTPError as e:
        try:
            payload_err = json.loads(e.read())
        except Exception:  # noqa: BLE001
            payload_err = None
        return e.code, payload_err, round((time.time() - t) * 1000)
    except Exception as e:  # noqa: BLE001
        return None, {"error": type(e).__name__}, round((time.time() - t) * 1000)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8001")
    ap.add_argument("--concurrency", type=int, default=10)
    ap.add_argument("--sequential", type=int, default=20)
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    results = []

    def record(name, ok, note=""):
        results.append((name, ok, note))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} — {note}")

    # 1) health
    code, body, ms = _get(base, "/api/health")
    record("health", code == 200 and body and body.get("status") == "ok", f"{code} {ms}ms")

    # 2) ready
    code, body, ms = _get(base, "/api/ready")
    ks_state = (body or {}).get("ksure", {}).get("state")
    record("ready", code == 200 and "ksure" in (body or {}), f"{code} state={ks_state} {ms}ms")

    # 3) cold analysis (warms cache)
    code, body, ms = _post(base, "/api/analyze-export", PAYLOAD)
    cold_ok = code == 200 and body and all(f in body for f in REQUIRED_FIELDS)
    rec = (body or {}).get("recommended_country") if body else None
    record("cold_analysis", cold_ok, f"{code} rec={rec} {ms}ms")

    # 4) schema + recommendation == top1
    if cold_ok:
        scores = body["country_scores"]
        top1 = scores[0]["country"] if scores else None
        desc = [c["export_suitability_score"] for c in scores]
        record("recommendation_eq_top1", body["recommended_country"] == top1, f"rec={rec} top1={top1}")
        record("scores_desc", desc == sorted(desc, reverse=True), f"{desc}")
        ds = next((s for s in body.get("data_sources", []) if s["name"].startswith("K-SURE")), {})
        record("data_source_labeled", ds.get("data_status") in ("live", "cached", "mock"),
               f"data_status={ds.get('data_status')}")

    # 5) repeated warm analyses (should be fast + consistent)
    warm_recs, warm_times = [], []
    for _ in range(5):
        code, body, ms = _post(base, "/api/analyze-export", PAYLOAD)
        if code == 200 and body:
            warm_recs.append(body["recommended_country"])
            warm_times.append(ms)
    record("warm_consistency", len(set(warm_recs)) == 1 if warm_recs else False,
           f"recs={set(warm_recs)} avg={int(sum(warm_times)/len(warm_times)) if warm_times else '-'}ms")

    # 6) concurrent analyses
    def one(_):
        return _post(base, "/api/analyze-export", PAYLOAD)[0]
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        codes = list(ex.map(one, range(args.concurrency)))
    ok_or_limited = all(c in (200, 429) for c in codes)
    record("concurrent_requests", ok_or_limited, f"codes={dict((c, codes.count(c)) for c in set(codes))}")

    # 7) sequential requests
    seq_codes = [_post(base, "/api/analyze-export", PAYLOAD)[0] for _ in range(args.sequential)]
    record("sequential_requests", all(c in (200, 429) for c in seq_codes),
           f"200={seq_codes.count(200)} 429={seq_codes.count(429)}")

    # 8) invalid payload
    code, _, _ = _post(base, "/api/analyze-export", {"industry": "food"})
    record("invalid_payload_422", code == 422, f"{code}")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== SUMMARY: {passed}/{len(results)} passed ===")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
