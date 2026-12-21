"""Offline three-field probe. This is a short task, not the full Strategy prompt."""
import argparse
import json
import os
import statistics
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.score_grid_snapshot import PRODUCTS, SIZES, TARGETS, EXPERIENCES

PROMPT = """수출 전략 보고서에 들어갈 한국어 문장을 작성하세요. 제공된 예시 자료만 사용하세요.
executive_summary에는 추천국과 선정 근거를 한 문장으로, pricing_strategy에는 가격 전략을
한 문장으로 쓰세요. 자료에 없는 숫자나 국가를 만들지 마세요. certification_actions에는
필수 인증명을 원문 그대로 포함해 인증별로 확인할 일을 짧게 쓰세요."""
SCHEMA = {"type": "object", "properties": {
    "executive_summary": {"type": "string"},
    "pricing_strategy": {"type": "string"},
    "certification_actions": {"type": "array", "items": {"type": "string"}},
}, "required": ["executive_summary", "pricing_strategy", "certification_actions"],
    "additionalProperties": False}
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 512}
MODEL = "qwen3:4b"


def inputs():
    for index, target in enumerate(TARGETS[:6]):
        for sector, (industry, product) in enumerate(PRODUCTS):
            yield dict(region="Jeonbuk", industry=industry, product=product,
                       company_size=SIZES[(index + sector) % len(SIZES)],
                       export_experience=EXPERIENCES[(index + sector) % len(EXPERIENCES)],
                       target_country=target)


def fixture(payload):
    import main
    from agents import strategy_agent
    captured = {}

    def capture(system_prompt, context, task, fallback):
        assert task == "strategy"
        template = fallback()
        captured.update(evidence={
            "company_profile": payload,
            "recommended_country": context["recommended_country"],
            "required_certifications": context["required_certifications"],
            "country_scores": [{k: c[k] for k in ("country", "export_suitability_score")}
                               for c in context["country_scores"]],
            "data_status": "mock",
        }, fallback={
            "executive_summary": context["recommended_country"] + "의 예시 점수가 가장 높습니다.",
            "market_entry_strategy": {"pricing_strategy": template["market_entry_strategy"]["pricing_strategy"]},
            "certification_actions": template["certification_actions"],
        })
        return dict(data=template, source="mock", model=None, fallback_reason=None)

    with patch.object(strategy_agent, "run_ai_json_task", capture):
        main._run_pipeline(main.AnalyzeExportRequest(**payload))
    return captured


def probe(client, example):
    evidence = example["evidence"]
    response = client.post("http://127.0.0.1:11434/api/chat", json={
        "model": MODEL, "stream": False, "think": False, "format": SCHEMA, "options": OPTIONS,
        "messages": [{"role": "system", "content": PROMPT},
                     {"role": "user", "content": json.dumps(evidence, ensure_ascii=False)}],
    }, timeout=180)
    response.raise_for_status()
    body = response.json()
    if not body.get("done") or body.get("done_reason") == "length":
        raise ValueError("Incomplete output")
    raw = json.loads(body["message"]["content"])
    strategy = {"executive_summary": raw["executive_summary"],
                "market_entry_strategy": {"pricing_strategy": raw["pricing_strategy"]},
                "certification_actions": raw["certification_actions"]}
    return dict(evidence=evidence, raw=strategy,
                input_tokens=body["prompt_eval_count"], output_tokens=body["eval_count"],
                seconds=round(body["total_duration"] / 1e9, 3))


# The committed v2 run predates versioned checkpoints. Its original prompts and
# fallback text were verified against 55ff8d9. Never score old answers against a
# newly recommended country or use new certifications to repair an old answer.
V2_FIXTURE_SHA256 = "23839bd2874549afae8dabe3d8156cd5fbd82c1542023880ada6e319a00511f1"


def _archived_fixture(evidence):
    return {"evidence": evidence, "fallback": {
        "executive_summary": evidence["recommended_country"] + "의 예시 점수가 가장 높습니다.",
        "market_entry_strategy": {"pricing_strategy": "초기에는 테스트 물량 중심의 진입 가격을 제시하되, 인증 완료와 재주문 가능성이 확인되면 물류비와 프로모션 비용을 반영한 정상 마진 체계로 전환합니다."},
        "certification_actions": evidence["required_certifications"],
    }}


def replay(report):
    """Compare a frozen set of generated responses, without invoking a model."""
    from services.ai_grounding import enforce_grounding, check_grounding
    from services.provenance import canonical_sha256
    from services.score_engine import SCORE_ENGINE_VERSION
    expected = list(inputs())
    cases = report["cases"]
    if len(cases) != len(expected):
        raise ValueError("Incomplete run")
    version = report.get("score_engine_version", "2")
    if version == "2":
        examples = [_archived_fixture(case["evidence"]) for case in cases]
        if canonical_sha256(examples) != V2_FIXTURE_SHA256:
            raise ValueError("Fixture drift in archived run")
    elif version == SCORE_ENGINE_VERSION:
        examples = [fixture(payload) for payload in expected]
    else:
        raise ValueError("Unsupported score engine version")
    baseline, current, remaining, changed = Counter(), Counter(), Counter(), []
    for i, (case, example) in enumerate(zip(cases, examples), 1):
        if case["evidence"] != example["evidence"]:
            raise ValueError(f"Fixture drift in case {i}")
        adjusted, checks = enforce_grounding(case["raw"], example["fallback"], case["evidence"])
        baseline.update(v["type"] for v in case.get("baseline_violations", []))
        current.update(v["type"] for v in checks["violations"])
        remaining.update(v["type"] for v in check_grounding(adjusted, case["evidence"]))
        if checks["replaced_fields"]:
            changed.append(dict(case=i, fields=checks["replaced_fields"]))
    return {
        "cases": len(cases), "baseline_commit": report.get("baseline_commit"),
        "baseline_violations": dict(baseline) if "baseline_commit" in report else None,
        "detected": dict(current), "remaining": dict(remaining), "changed": changed,
        "input_tokens": sum(row["input_tokens"] for row in cases),
        "output_tokens": sum(row["output_tokens"] for row in cases),
        "median_seconds": statistics.median(row["seconds"] for row in cases),
    }


def run(path):
    from services.score_engine import SCORE_ENGINE_VERSION
    client = requests.Session()
    client.trust_env = False
    models = client.get("http://127.0.0.1:11434/api/tags", timeout=10).json()["models"]
    digest = next(m["digest"] for m in models if m["name"] == MODEL)
    header = dict(score_engine_version=SCORE_ENGINE_VERSION, model=MODEL, digest=digest, options=OPTIONS, prompt=PROMPT,
                  schema=SCHEMA, data="mock", paid_api_requests=0)
    report = json.loads(path.read_text()) if path.exists() else dict(**header, cases=[])
    if any(report.get(k) != v for k, v in header.items()):
        raise ValueError("Incompatible checkpoint")
    for index, payload in enumerate(inputs()):
        example = fixture(payload)
        if index < len(report["cases"]):
            if report["cases"][index]["evidence"] != example["evidence"]:
                raise ValueError("Input changed")
            continue
        row = probe(client, example)
        report["cases"].append(row)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        tmp.replace(path)
        print(index + 1, payload["industry"], row["seconds"], flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--replay", action="store_true", help="Score a completed run offline")
    args = parser.parse_args()
    os.environ.update(AI_MODE="mock", PUBLIC_DATA_MODE="mock", ENABLE_REVIEWER_AGENT="false",
                      ENABLE_STARTUP_WARMUP="false")
    result = json.loads(args.output.read_text(encoding="utf8")) if args.replay else run(args.output)
    print(json.dumps(replay(result), ensure_ascii=False, indent=2))
