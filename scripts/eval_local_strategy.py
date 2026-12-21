"""Run only the Strategy prompt against a local Ollama model on three synthetic cases.
No paid provider, customer data, or external data calls. Output contains counts only.
"""
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import requests
from eval_ai_consistency import DEFAULT_INPUTS, ROOT


def evaluate():
    os.environ.update(AI_MODE="mock", PUBLIC_DATA_MODE="mock", ENABLE_REVIEWER_AGENT="false",
                      ENABLE_STARTUP_WARMUP="false")
    sys.path.insert(0, ROOT)
    import main
    from agents import strategy_agent
    from services.ai_grounding import enforce_grounding, check_grounding
    from services.openai_service import _response_format, _safe_payload

    model = "qwen3:4b"
    client = requests.Session()
    client.trust_env = False
    url = "http://127.0.0.1:11434/api"
    models = client.get(url + "/tags", timeout=10).json()["models"]
    digest = next(m["digest"] for m in models if m["name"] == model)
    rows = []

    def local(system_prompt, user_payload, task_name, fallback_factory):
        assert task_name == "strategy"
        response = client.post(url + "/chat", json={
            "model": model, "stream": False, "think": False,
            "messages": [{"role": "system", "content": system_prompt},
                         {"role": "user", "content": _safe_payload(user_payload)}],
            "format": _response_format(task_name)["json_schema"]["schema"],
            "options": {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 1800},
        }, timeout=240)
        response.raise_for_status()
        body = response.json()
        if not body["done"] or body.get("done_reason") == "length":
            raise RuntimeError("Incomplete model response")
        rows.append({"input_tokens": body["prompt_eval_count"], "output_tokens": body["eval_count"],
                     "seconds": round(body["total_duration"] / 1e9, 2)})
        return dict(data=json.loads(body["message"]["content"]), source="ollama", model=model,
                    fallback_reason=None)

    def record(strategy, fallback, evidence):
        adjusted, report = enforce_grounding(strategy, fallback, evidence)
        rows[-1].update(violations=[v["type"] for v in report["violations"]],
                        replaced_fields=report["replaced_fields"],
                        remaining=[v["type"] for v in check_grounding(adjusted, evidence)])
        return adjusted, report

    for payload in DEFAULT_INPUTS:
        request = main.AnalyzeExportRequest(**payload)
        expected = main._run_pipeline(request)
        with patch.object(strategy_agent, "run_ai_json_task", local), \
             patch.object(strategy_agent, "enforce_grounding", record):
            result = main._run_pipeline(request)
        if expected.country_scores != result.country_scores or expected.recommended_country != result.recommended_country:
            raise RuntimeError("Model changed ranking")
        rows[-1].update(industry=payload["industry"], recommended=result.recommended_country)
        print(rows[-1], flush=True)
    return {"model": model, "digest": digest, "reviewer": False, "data": "mock",
            "paid_api_requests": 0, "cases": rows}


if __name__ == "__main__":
    report = evaluate()
    Path(sys.argv[1]).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
