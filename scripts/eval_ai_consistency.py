#!/usr/bin/env python3
"""같은 입력을 실제 LLM 에 반복 호출해 결과 일관성을 잰다 (사용자가 키를 넣고 직접 실행).

이 저장소 작업 중에는 실제 키가 없어 실행하지 않았다 -> 결과는 [미검증].

    # 1) 키 없이 배관만 확인 (AI_MODE=mock, 외부 호출 없음)
    python scripts/eval_ai_consistency.py --dry-run

    # 2) 실제 평가 (OpenRouter 과금 발생: 요청 1회당 Strategy + Reviewer 최대 2호출)
    export AI_MODE=real OPENAI_API_KEY=sk-or-v1-...   # .env 에 두고 커밋하지 말 것
    python scripts/eval_ai_consistency.py --runs 5 --yes --json ai_consistency.json

측정 항목 (입력별):
- recommended_country 가 매번 같은가 (결정적 산식이므로 반드시 1종류여야 정상)
- LLM 성공률(source=openrouter) / fallback 사유 분포
- 근거 검사(ai_grounding) 통과율, 위반 유형 분포, 되돌려진 필드 수
- executive_summary 쌍별 문자열 유사도(difflib) 평균·최소, 요약에 나온 숫자 집합의 일치율
- 호출당 소요 시간
출력에는 프롬프트·키를 넣지 않는다. 요약 문장은 --include-text 를 줄 때만 저장한다.
"""

import argparse
import collections
import difflib
import itertools
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DEFAULT_INPUTS = [
    {"region": "Jeonbuk", "industry": "food", "product": "kimchi",
     "company_size": "small", "export_experience": "none", "target_country": "United States"},
    {"region": "Gyeonggi", "industry": "cosmetics", "product": "cosmetic cream",
     "company_size": "medium", "export_experience": "beginner", "target_country": None},
    {"region": "Gyeongnam", "industry": "machinery", "product": "industrial machine part",
     "company_size": "large", "export_experience": "advanced", "target_country": "Germany"},
]


def summarize(runs):
    """runs: [{'recommended','source','fallback_reason','grounding','summary','seconds'}]"""
    from services.ai_grounding import numbers_in

    summaries = [r["summary"] for r in runs]
    pairs = list(itertools.combinations(range(len(runs)), 2))
    sims = [difflib.SequenceMatcher(None, summaries[i], summaries[j]).ratio() for i, j in pairs]
    num_sets = [numbers_in(s) for s in summaries]
    num_agree = [len(num_sets[i] & num_sets[j]) / max(1, len(num_sets[i] | num_sets[j])) for i, j in pairs]
    violation_types = collections.Counter(
        v["type"] for r in runs for v in (r["grounding"] or {}).get("violations", []))
    return {
        "runs": len(runs),
        "recommended_countries": sorted(set(r["recommended"] for r in runs)),
        "llm_success_rate": round(sum(r["source"] == "openrouter" for r in runs) / len(runs), 3),
        "fallback_reasons": dict(collections.Counter(r["fallback_reason"] for r in runs if r["fallback_reason"])),
        "grounding_pass_rate": round(sum(bool((r["grounding"] or {}).get("passed")) for r in runs) / len(runs), 3),
        "grounding_violation_types": dict(violation_types),
        "replaced_fields_total": sum(len((r["grounding"] or {}).get("replaced_fields", [])) for r in runs),
        "summary_similarity_mean": round(statistics.mean(sims), 3) if sims else None,
        "summary_similarity_min": round(min(sims), 3) if sims else None,
        "summary_number_agreement_mean": round(statistics.mean(num_agree), 3) if num_agree else None,
        "seconds_median": round(statistics.median(r["seconds"] for r in runs), 2),
    }


def load_env(path=os.path.join(ROOT, ".env")):
    """`.env` 의 AI 설정을 읽되, 공공데이터는 항상 mock 으로 고정한다.

    이전에는 키 확인이 `.env` 를 읽기 전에 일어나 `.env` 에만 키를 둔 경우 실행을 거부했다.
    `.env` 에 PUBLIC_DATA_MODE=real 이 있어도 이 평가는 LLM 만 재므로 K-SURE 호출을 만들지 않는다.
    이미 설정된 환경변수는 덮어쓰지 않는다(python-dotenv 기본 동작).
    """
    from dotenv import load_dotenv

    load_dotenv(path)
    os.environ["PUBLIC_DATA_MODE"] = "mock"


def main():
    load_env()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true", help="AI_MODE=mock 으로 외부 호출 없이 실행")
    parser.add_argument("--yes", action="store_true", help="실제 호출(과금)에 동의")
    parser.add_argument("--json", dest="json_path")
    parser.add_argument("--include-text", action="store_true")
    args = parser.parse_args()

    os.environ["ENABLE_STARTUP_WARMUP"] = "false"
    os.environ.setdefault("LOG_LEVEL", "WARNING")
    if args.dry_run:
        os.environ["AI_MODE"] = "mock"
    else:
        if os.getenv("AI_MODE", "mock").lower() != "real" or not os.getenv("OPENAI_API_KEY"):
            print("AI_MODE=real 과 OPENAI_API_KEY 가 필요합니다. 배관만 확인하려면 --dry-run.")
            return 2
        calls = args.runs * len(DEFAULT_INPUTS) * 2
        if not args.yes:
            print("최대 %d회의 OpenRouter 호출이 발생합니다(모델 %s). 예상 비용 산정은 docs/verification.md 5절. "
                  "진행하려면 --yes 를 붙이세요." % (calls, os.getenv("OPENAI_MODEL", "openai/gpt-4o-mini")))
            return 2

    import main as app_main

    report = {"mode": "dry-run(mock)" if args.dry_run else "real",
              "model": os.getenv("OPENAI_MODEL", "openai/gpt-4o-mini"), "inputs": []}
    for payload in DEFAULT_INPUTS:
        runs = []
        for _ in range(args.runs):
            started = time.perf_counter()
            result = app_main._run_pipeline(app_main.AnalyzeExportRequest(**payload)).model_dump()
            ai = result.get("ai_metadata") or {}
            runs.append({
                "recommended": result["recommended_country"],
                "source": ai.get("source"),
                "fallback_reason": ai.get("fallback_reason"),
                "grounding": ai.get("grounding"),
                "summary": result["executive_summary"],
                "seconds": time.perf_counter() - started,
            })
        entry = {"input": payload, "metrics": summarize(runs)}
        if args.include_text:
            entry["summaries"] = [r["summary"] for r in runs]
        report["inputs"].append(entry)
        print(json.dumps(entry["metrics"], ensure_ascii=False))

    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
