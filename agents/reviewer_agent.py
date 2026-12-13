"""Reviewer Agent: independent, non-fatal strategy quality gate."""

from copy import deepcopy
from typing import Any, Dict, List

from agents.strategy_agent import normalize_ai_strategy
from prompts.reviewer_prompt import REVIEWER_SYSTEM_PROMPT
from services.ai_grounding import enforce_grounding
from services.openai_service import is_reviewer_enabled, run_ai_json_task


def _rule_based_review(context: Dict[str, Any], strategy: Dict[str, Any]) -> Dict[str, Any]:
    issues: List[str] = []
    recommended = context.get("recommended_country", "")
    market_entry = strategy.get("market_entry_strategy", {}).get("market_entry", "")
    if recommended and recommended not in market_entry:
        issues.append("시장 진입 전략에 추천 국가가 명시되지 않았습니다.")

    certifications = context.get("required_certifications", [])
    actions = strategy.get("certification_actions", [])
    missing = [item for item in certifications if item not in actions]
    if missing:
        issues.append("필수 인증 실행 항목이 누락되었습니다: %s" % ", ".join(missing))

    roadmap = strategy.get("phased_roadmap", [])
    if not roadmap:
        issues.append("실행 로드맵이 비어 있습니다.")

    revised = None
    if issues:
        revised = deepcopy(strategy)
        if recommended and recommended not in market_entry:
            revised["market_entry_strategy"]["market_entry"] = (
                "%s 시장을 대상으로 %s" % (recommended, market_entry)
            )
        if missing:
            revised["certification_actions"] = list(actions) + missing
    return {
        "verdict": "revised" if revised else "approved",
        "issues": issues,
        "revised_strategy": revised,
        "review_summary": (
            "규칙 기반 검토를 완료했습니다. 입력 근거 범위에서 기존 전략을 유지합니다."
            if not issues
            else "보완 필요 항목을 규칙 기반으로 수정했습니다."
        ),
    }


def review_strategy(
    company_profile: Dict[str, Any],
    candidate_countries: List[Dict[str, Any]],
    risk_analysis: List[Dict[str, Any]],
    regulation_analysis: Dict[str, Dict[str, Any]],
    strategy_result: Dict[str, Any],
) -> Dict[str, Any]:
    """Return a final strategy result; failures and disabled mode preserve the original."""
    if not is_reviewer_enabled():
        output = dict(strategy_result)
        output["agent_trace"] = list(strategy_result["agent_trace"]) + [
            "Reviewer Agent: disabled (ENABLE_REVIEWER_AGENT=false)"
        ]
        output["review"] = {
            "enabled": False,
            "verdict": "skipped",
            "issues": [],
            "review_summary": "Reviewer Agent가 비활성화되어 Strategy 결과를 유지했습니다.",
            "source": "disabled",
            "model": None,
            "fallback_reason": None,
        }
        return output

    original_ai = strategy_result["notes"]["ai_strategy"]
    context = {
        "company_profile": company_profile,
        "recommended_country": strategy_result["recommended_country"],
        "country_scores": candidate_countries,
        "risk_analysis": risk_analysis,
        "regulation_analysis": regulation_analysis,
        "required_certifications": strategy_result["required_certifications"],
        "strategy": original_ai,
    }
    strategy_ai = strategy_result["notes"].get("ai", {})
    if strategy_ai.get("source") == "fallback":
        # Do not spend a second network timeout after Strategy already fell back.
        result = {
            "data": _rule_based_review(context, original_ai),
            "source": "fallback",
            "model": strategy_ai.get("model"),
            "fallback_reason": "strategy_%s" % (
                strategy_ai.get("fallback_reason") or "fallback"
            ),
        }
    else:
        result = run_ai_json_task(
            REVIEWER_SYSTEM_PROMPT,
            context,
            "reviewer",
            lambda: _rule_based_review(context, original_ai),
        )
    review = _normalize_review(result["data"])
    if result["source"] == "fallback":
        review["verdict"] = "approved"
        review["revised_strategy"] = None
        review["review_summary"] = "Reviewer 호출 실패로 원래 Strategy 결과를 유지했습니다."
    final_ai = original_ai
    grounding = None
    reviewer_succeeded = result["source"] in ("openrouter", "mock")
    if reviewer_succeeded and review["verdict"] == "revised" and isinstance(review["revised_strategy"], dict):
        final_ai = normalize_ai_strategy(review["revised_strategy"], original_ai)
        # Reviewer 가 고친 문장도 같은 근거 검사를 거친다. 위반 필드는 원래 Strategy 값으로 되돌린다.
        final_ai, grounding = enforce_grounding(final_ai, original_ai, context)

    output = dict(strategy_result)
    output["strategy"] = final_ai["market_entry_strategy"]
    output["roadmap"] = final_ai["phased_roadmap"]
    output["executive_summary"] = final_ai["executive_summary"]
    output["notes"] = dict(strategy_result["notes"])
    output["notes"]["ai_strategy"] = final_ai
    output["review"] = {
        "enabled": True,
        "verdict": review["verdict"],
        "issues": review["issues"],
        "review_summary": review["review_summary"],
        "source": result["source"],
        "model": result["model"],
        "fallback_reason": result["fallback_reason"],
        "grounding": grounding,
    }
    output["agent_trace"] = list(strategy_result["agent_trace"]) + [
        "Reviewer Agent: %s 검토 실행" % (
            "OpenRouter" if result["source"] == "openrouter" else "규칙 기반"
        ),
        "Reviewer verdict: %s" % review["verdict"],
        "Review Summary: %s" % review["review_summary"],
    ]
    if result["fallback_reason"]:
        output["agent_trace"].append(
            "Reviewer fallback: %s (원래 Strategy 결과 유지)"
            % result["fallback_reason"]
        )
    return output


def _normalize_review(data: object) -> Dict[str, Any]:
    if not isinstance(data, dict):
        return {"verdict": "approved", "issues": [], "revised_strategy": None,
                "review_summary": "유효한 검토 결과가 없어 원래 전략을 유지했습니다."}
    verdict = data.get("verdict")
    if verdict not in ("approved", "revised"):
        verdict = "approved"
    revised = data.get("revised_strategy")
    if verdict == "revised" and not isinstance(revised, dict):
        verdict = "approved"
        revised = None
    issues = data.get("issues")
    if not isinstance(issues, list):
        issues = []
    issues = [str(item)[:500] for item in issues[:20]]
    summary = data.get("review_summary")
    if not isinstance(summary, str) or not summary.strip():
        summary = "검토를 완료했으며 원래 전략을 유지했습니다."
    return {
        "verdict": verdict,
        "issues": issues,
        "revised_strategy": revised,
        "review_summary": summary.strip(),
    }
