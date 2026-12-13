#!/usr/bin/env python3
"""점수 산식 v1(부동소수점 + round) 과 정확한 정수 산식의 차이를 센다.

    python scripts/rounding_audit.py --samples 500000 --seed 0

입력 범위: 시장규모·성장성·적합도·경쟁도 0~100, 위험점수 {100,85,65,40,20}, 준비도 35~100.
무작위 표본이므로 결과는 [합성] 이며, 실제 사용자 입력 분포와는 다를 수 있다.
"""

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.score_engine import WEIGHT_PERCENT, weighted_score  # noqa: E402

KEYS = list(WEIGHT_PERCENT)


def v1(components):
    return int(round(sum(components[k] * (WEIGHT_PERCENT[k] / 100) for k in KEYS)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=500000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    exact_half = v1_vs_v2 = v1_vs_half_up = 0
    for _ in range(args.samples):
        c = {
            "market_size": rng.randint(0, 100), "growth_potential": rng.randint(0, 100),
            "export_fit": rng.randint(0, 100), "competition_score": rng.randint(0, 100),
            "risk_score": rng.choice([100, 85, 65, 40, 20]), "company_readiness": rng.randint(35, 100),
        }
        total = sum(c[k] * WEIGHT_PERCENT[k] for k in KEYS)
        exact_half += total % 100 == 50
        old = v1(c)
        v1_vs_v2 += old != weighted_score(c)
        v1_vs_half_up += old != (total + 50) // 100
    print("samples=%d seed=%d" % (args.samples, args.seed))
    print("exact .5 cases            : %d (%.2f%%)" % (exact_half, 100 * exact_half / args.samples))
    print("v1 != v2 (exact half-even): %d (%.2f%%)" % (v1_vs_v2, 100 * v1_vs_v2 / args.samples))
    print("v1 != exact half-up       : %d (%.2f%%)" % (v1_vs_half_up, 100 * v1_vs_half_up / args.samples))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
