"""일관성 평가 스크립트의 집계 로직 검증 (가짜 실행 결과 사용, LLM 호출 없음)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
from eval_ai_consistency import summarize  # noqa: E402


def _run(summary, source="openrouter", passed=True, violations=()):
    return {"recommended": "Vietnam", "source": source, "fallback_reason": None if source == "openrouter" else "openrouter_timeouterror",
            "grounding": {"passed": passed, "violations": list(violations), "replaced_fields": [] if passed else ["executive_summary"]},
            "summary": summary, "seconds": 1.0}


def test_summarize_measures_variation_and_failures():
    runs = [
        _run("Vietnam 75점, 준비도 38점"),
        _run("Vietnam 75점으로 유망"),
        _run("Vietnam 30% 성장", passed=False, violations=[{"type": "ungrounded_number"}]),
        _run("fallback", source="fallback"),
    ]
    m = summarize(runs)
    assert m["recommended_countries"] == ["Vietnam"]
    assert m["llm_success_rate"] == 0.75
    assert m["grounding_pass_rate"] == 0.75
    assert m["grounding_violation_types"] == {"ungrounded_number": 1}
    assert m["fallback_reasons"] == {"openrouter_timeouterror": 1}
    assert 0 < m["summary_similarity_min"] < m["summary_similarity_mean"] < 1
    assert 0 <= m["summary_number_agreement_mean"] < 1
