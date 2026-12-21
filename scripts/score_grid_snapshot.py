#!/usr/bin/env python3
"""입력 조합 전체에 대한 결정적 산출물(추천 국가·국가별 점수)을 JSON 으로 덤프한다.

용도: 산식 변경 전후 비교, 서로 다른 프로세스/해시 시드 간 재현성 확인.
PUBLIC_DATA_MODE=mock, AI_MODE=mock 로 외부 호출 없이 돈다 (K-SURE 실데이터가 아님).

    python scripts/score_grid_snapshot.py --out after.json
    python scripts/score_grid_snapshot.py --repo-root /tmp/eaai-baseline --out before.json
    python scripts/score_grid_snapshot.py --compare before.json after.json
"""

import argparse
from collections import Counter
import itertools
import json
import os
import sys

PRODUCTS = [
    ("food", "kimchi"),
    ("cosmetics", "cosmetic cream"),
    ("machinery", "industrial machine part"),
    ("electronics", "electronic device"),
    ("textile", "apparel"),
]
SIZES = ["small", "medium", "large"]
EXPERIENCES = ["none", "beginner", "intermediate", "advanced"]
TARGETS = [None, "United States", "Vietnam", "Japan", "Germany", "United Arab Emirates", "Canada"]


def grid():
    for (industry, product), size, exp, target in itertools.product(PRODUCTS, SIZES, EXPERIENCES, TARGETS):
        yield {"region": "Jeonbuk", "industry": industry, "product": product,
               "company_size": size, "export_experience": exp, "target_country": target}


def snapshot(repo_root, reports=False):
    os.environ.update({"PUBLIC_DATA_MODE": "mock", "AI_MODE": "mock",
                       "ENABLE_STARTUP_WARMUP": "false", "LOG_LEVEL": "ERROR"})
    sys.path.insert(0, os.path.abspath(repo_root))
    import main as app_main

    rows = []
    for payload in grid():
        result = app_main._run_pipeline(app_main.AnalyzeExportRequest(**payload)).model_dump()
        if reports:
            rows.append({key: result[key] for key in ("recommended_country", "country_scores", "provenance")})
            continue
        rows.append({
            "input": payload,
            "recommended_country": result["recommended_country"],
            "scores": [[c["country"], c["export_suitability_score"]] for c in result["country_scores"]],
        })
    return rows


def compare(before_path, after_path):
    before = json.load(open(before_path, encoding="utf-8"))
    after = json.load(open(after_path, encoding="utf-8"))
    assert len(before) == len(after)
    score_diffs = rec_diffs = top_three_diffs = 0
    examples = []
    for b, a in zip(before, after):
        assert b["input"] == a["input"]
        if {c for c, _ in b["scores"][:3]} != {c for c, _ in a["scores"][:3]}:
            top_three_diffs += 1
        if b["scores"] != a["scores"]:
            score_diffs += 1
            if len(examples) < 5:
                examples.append({"input": a["input"], "before": b["scores"], "after": a["scores"]})
        if b["recommended_country"] != a["recommended_country"]:
            rec_diffs += 1
    print(json.dumps({"inputs": len(after), "inputs_with_score_change": score_diffs,
                      "inputs_with_top_three_set_change": top_three_diffs,
                      "inputs_with_recommendation_change": rec_diffs, "examples": examples},
                     ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--out")
    parser.add_argument("--reports", action="store_true", help="화면 점수 검증용 국가별 산식 입력과 출처 출력")
    parser.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"))
    args = parser.parse_args()
    if args.compare:
        compare(*args.compare)
        return 0
    rows = snapshot(args.repo_root, reports=args.reports)
    if args.reports:
        # stdout은 프런트엔드 검사로 바로 전달할 수 있도록 JSON만 출력한다.
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(rows, fh, ensure_ascii=False)
        else:
            json.dump(rows, sys.stdout, ensure_ascii=False)
        return 0
    print(json.dumps({
        "inputs": len(rows),
        "winners": dict(Counter(row["recommended_country"] for row in rows)),
        "top_two_ties": sum(row["scores"][0][1] == row["scores"][1][1] for row in rows),
    }), file=sys.stderr)
    text = json.dumps(rows, ensure_ascii=False, indent=1)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
