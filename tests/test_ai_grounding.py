"""LLM 응답 오류·근거 없는 결과 검증 — 실제 LLM 대신 가짜 응답으로 시험한다.

검증 대상: services/ai_grounding.py 와 이를 쓰는 strategy/reviewer 경로.
"""

import os
import sys
from types import SimpleNamespace

import pytest

import main
from services import ai_grounding, openai_service

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))
from score_grid_snapshot import grid  # noqa: E402

DEMO = dict(region="Jeonbuk", industry="food", product="kimchi",
            company_size="small", export_experience="none", target_country="United States")

EVIDENCE = {
    "recommended_country": "Vietnam",
    "company_profile": {"company_readiness_score": 38},
    "country_scores": [{"country": "Vietnam", "export_suitability_score": 75},
                       {"country": "Japan", "export_suitability_score": 72}],
    "risk_summary": [{"country": "Vietnam", "riskIdx": "RI3"}, {"country": "Japan"}],
    "regulation_analysis": {"Vietnam": {}, "Japan": {}},
    "required_certifications": ["HACCP", "Vietnamese Labeling Review"],
}
FALLBACK = {
    "executive_summary": "Vietnam 이 최종 수출 적합도 75점으로 가장 유망합니다.",
    "market_entry_strategy": {"market_entry": "Vietnam 시장에 수입유통 파트너로 진입",
                              "positioning": "품질", "channel_strategy": "수입사",
                              "pricing_strategy": "테스트 가격"},
    "key_risks": ["결제 위험"], "mitigations": ["보험 검토"],
    "certification_actions": ["HACCP", "Vietnamese Labeling Review"],
    "phased_roadmap": [{"phase": "Phase 1", "action": "준비", "expected_output": "문서"}],
    "evidence_notes": ["K-SURE 상태: mock"], "assumptions": [],
}


def _ai(**overrides):
    data = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v)
            for k, v in FALLBACK.items()}
    data.update(overrides)
    return data


def test_grounded_output_passes_unchanged():
    ai = _ai(executive_summary="Vietnam 은 75점, 준비도 38점이며 RI3 위험등급을 고려해 Phase 1 부터 진행합니다.")
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    assert report["passed"] and report["replaced_fields"] == []
    assert result == ai


def test_fabricated_number_is_replaced_field_by_field():
    ai = _ai(market_entry_strategy={"market_entry": "Vietnam 에서 2년 내 시장점유율 30% 확보",
                                    "positioning": "프리미엄 K-푸드", "channel_strategy": "온라인",
                                    "pricing_strategy": "단가 15% 인상"})
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    types = {(v["field"], v["type"]) for v in report["violations"]}
    assert ("market_entry_strategy.market_entry", "ungrounded_number") in types
    assert ("market_entry_strategy.pricing_strategy", "ungrounded_number") in types
    # 문제 필드만 되돌리고, 근거 문제가 없는 필드(positioning)는 LLM 문장을 유지한다
    assert result["market_entry_strategy"]["market_entry"] == FALLBACK["market_entry_strategy"]["market_entry"]
    assert result["market_entry_strategy"]["pricing_strategy"] == "테스트 가격"
    assert result["market_entry_strategy"]["positioning"] == "프리미엄 K-푸드"


def test_country_outside_candidates_is_rejected():
    ai = _ai(executive_summary="Vietnam 보다 중국(China) 시장이 더 유망합니다.")
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    assert any(v["type"] == "unknown_country" and "China" in v["detail"] for v in report["violations"])
    assert result["executive_summary"] == FALLBACK["executive_summary"]


def test_summary_without_recommended_country_is_replaced():
    ai = _ai(executive_summary="Japan 시장을 우선 공략하세요.",
             market_entry_strategy=dict(FALLBACK["market_entry_strategy"], market_entry="Japan 진입"))
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    assert any(v["type"] == "recommended_missing" for v in report["violations"])
    assert "Vietnam" in result["executive_summary"]


def test_missing_required_certification_is_added_back():
    ai = _ai(certification_actions=["HACCP 갱신"])
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    assert any(v["type"] == "missing_certification" for v in report["violations"])
    assert "Vietnamese Labeling Review" in result["certification_actions"]
    assert "HACCP 갱신" in result["certification_actions"]


def test_trade_term_indo_is_not_mistaken_for_india():
    ai = _ai(mitigations=["FOB 인도 조건과 결제 조건을 계약서에 명시"])
    _, report = ai_grounding.enforce_grounding(ai, FALLBACK, EVIDENCE)
    assert report["passed"]


def test_deterministic_text_has_no_false_positives(monkeypatch):
    """결정적(mock) 전략 문장 420개 입력 조합이 모두 근거 검사를 통과해야 한다 (오탐 없음)."""
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("AI_MODE", "mock")
    failures = []
    for payload in grid():
        result = main._run_pipeline(main.AnalyzeExportRequest(**payload)).model_dump()
        if not result["ai_metadata"]["grounding"]["passed"]:
            failures.append((payload, result["ai_metadata"]["grounding"]["violations"]))
    assert failures == []


def test_number_normalisation():
    assert ai_grounding.numbers_in("1,000개, 75.0점, 3.50%") == {"1000", "75", "3.5"}


# ── 파이프라인 끝까지: 가짜 OpenRouter 응답 ─────────────────────────
def _fake_response(content):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class _Completions:
    def __init__(self, contents):
        self.contents = list(contents)

    def create(self, **_kwargs):
        return _fake_response(self.contents.pop(0))


@pytest.fixture
def real_ai(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "false")


def _install(monkeypatch, *contents):
    completions = _Completions(contents)
    monkeypatch.setattr(openai_service, "_get_client",
                        lambda _key: SimpleNamespace(chat=SimpleNamespace(completions=completions)))


def _hallucinated_strategy(country="Vietnam"):
    import json
    return json.dumps({
        "executive_summary": country + " 진출 시 18개월 안에 매출 300% 성장이 확실합니다.",
        "market_entry_strategy": {"market_entry": "%s 대형마트 입점" % country, "positioning": "프리미엄",
                                  "channel_strategy": "온라인", "pricing_strategy": "고가"},
        "key_risks": ["환율"], "mitigations": ["환헤지"],
        "certification_actions": ["HACCP"],
        "phased_roadmap": [{"phase": "Phase %d" % i, "action": "a", "expected_output": "b"} for i in range(1, 6)],
        "evidence_notes": ["입력 데이터"], "assumptions": ["없음"],
    }, ensure_ascii=False)


def test_pipeline_replaces_hallucinated_summary(real_ai, monkeypatch):
    _install(monkeypatch, _hallucinated_strategy())
    result = main._run_pipeline(main.AnalyzeExportRequest(**DEMO)).model_dump()
    grounding = result["ai_metadata"]["grounding"]
    assert result["ai_metadata"]["source"] == "openrouter"
    assert not grounding["passed"]
    assert "executive_summary" in grounding["replaced_fields"]
    assert "300" not in result["executive_summary"] and "18개월" not in result["executive_summary"]
    # 근거 문제가 없는 LLM 필드는 유지
    assert result["strategy"]["positioning"] == "프리미엄"
    assert "executive_summary" in result["provenance"]["ai_fields_replaced_by_grounding"]
    # 추천 국가·점수는 LLM 과 무관하게 결정적 결과 그대로
    assert result["recommended_country"] == result["country_scores"][0]["country"]


def test_pipeline_schema_violation_falls_back(real_ai, monkeypatch):
    _install(monkeypatch, '{"executive_summary": 123, "market_entry_strategy": "not-an-object"}')
    result = main._run_pipeline(main.AnalyzeExportRequest(**DEMO)).model_dump()
    # 형식이 틀린 필드는 normalize 단계에서 결정적 값으로 대체 -> 근거 검사도 통과
    assert result["ai_metadata"]["grounding"]["passed"]
    assert result["recommended_country"] in result["executive_summary"]
    assert len(result["roadmap"]) == 5


def test_reviewer_revision_is_grounded_too(real_ai, monkeypatch):
    import json
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    clean = json.loads(_hallucinated_strategy())
    clean["executive_summary"] = "Vietnam 이 가장 유망합니다."
    revised = dict(clean, executive_summary="Vietnam 보다 Thailand 가 낫습니다.")
    review = json.dumps({"verdict": "revised", "issues": ["x"], "revised_strategy": revised,
                         "review_summary": "수정"}, ensure_ascii=False)
    _install(monkeypatch, json.dumps(clean, ensure_ascii=False), review)
    result = main._run_pipeline(main.AnalyzeExportRequest(**DEMO)).model_dump()
    assert result["review"]["verdict"] == "revised"
    assert result["review"]["grounding"]["passed"] is False
    assert "Thailand" not in result["executive_summary"]


@pytest.mark.parametrize("claim", ["5%", "10 ％", "3.50퍼센트", "75 percent", "75%"])
def test_steps_and_scores_do_not_justify_pricing_percentages(claim):
    ai = _ai()
    ai["market_entry_strategy"]["pricing_strategy"] = f"경쟁사보다 {claim} 저렴하게 판매"
    result, report = ai_grounding.enforce_grounding(ai, FALLBACK, {**EVIDENCE, "strategy": ai})
    assert report["replaced_fields"] == ["market_entry_strategy.pricing_strategy"]
    assert result == FALLBACK


def test_supported_rate_and_phase_number_are_preserved():
    ai = _ai(executive_summary="Vietnam 75점, Phase 1에서 할인율 5.0% 검토")
    assert ai_grounding.check_grounding(ai, {**EVIDENCE, "discount": "5 퍼센트"}) == []
