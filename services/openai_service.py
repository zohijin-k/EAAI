import os
from typing import Any, Dict

from dotenv import load_dotenv

from prompts.strategy_prompt import build_strategy_prompt


load_dotenv()


def get_ai_mode() -> str:
    mode = os.getenv("AI_MODE", "mock").strip().lower()
    if mode not in ["mock", "real"]:
        return "mock"
    return mode


def generate_ai_strategy_summary(context: Dict[str, Any]) -> str:
    ai_mode = get_ai_mode()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    _prompt = build_strategy_prompt(context)

    if ai_mode == "real" and api_key:
        return _generate_real_mode_placeholder(context)

    return _generate_mock_summary(context, ai_mode, api_key)


def generate_ai_roadmap_comment(context: Dict[str, Any]) -> str:
    ai_mode = get_ai_mode()
    recommended_country = context.get("recommended_country", "")
    required_certifications = context.get("required_certifications", [])
    top_risk = context.get("top_risk", "")

    if ai_mode == "real" and os.getenv("OPENAI_API_KEY", "").strip():
        return (
            "AI 코멘트: 실제 OpenAI 연동이 준비되면 %s 시장 전용 실행 조언을 동적으로 생성할 수 있습니다."
            % recommended_country
        )

    return (
        "AI 코멘트: %s 진출 전 %s 준비를 우선 완료하고, %s에 대한 대응 계획을 사전에 문서화하는 것이 좋습니다."
        % (
            recommended_country,
            ", ".join(required_certifications[:2]) if required_certifications else "핵심 인증",
            top_risk if top_risk else "핵심 리스크",
        )
    )


class OpenAIService:
    def __init__(self) -> None:
        self.enabled = get_ai_mode() == "real" and bool(
            os.getenv("OPENAI_API_KEY", "").strip()
        )
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.mode = get_ai_mode()

    def generate_structured_report(self, prompt: str) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "mode": self.mode,
            "model": self.model,
            "message": "OpenAI integration is prepared but runs in mock-safe mode by default.",
            "prompt_preview": prompt[:200],
        }


def _generate_mock_summary(
    context: Dict[str, Any], ai_mode: str, api_key: str
) -> str:
    company_profile = context.get("company_profile", {})
    recommended_country = context.get("recommended_country", "")
    required_certifications = context.get("required_certifications", [])
    country_scores = context.get("country_scores", [])
    top_country = country_scores[0] if country_scores else {}

    if ai_mode == "real" and not api_key:
        mode_note = "현재 AI_MODE는 real이지만 API 키가 없어 mock 요약으로 대체되었습니다."
    else:
        mode_note = "현재 mock 기반 AI 분석 요약입니다."

    return (
        "%s %s 기업은 준비도 %s점 수준으로 평가되며, %s이(가) 시장성·성장성·기업 적합도를 "
        "종합했을 때 가장 유망한 수출 후보로 도출되었습니다. 특히 수출 적합도 %s점과 우선순위 %s를 "
        "기록했으며, 초기 실행에서는 %s 준비와 핵심 리스크 대응 체계를 먼저 갖추는 전략이 적절합니다."
        % (
            mode_note,
            company_profile.get("company_size", ""),
            company_profile.get("company_readiness_score", ""),
            recommended_country,
            top_country.get("export_suitability_score", ""),
            top_country.get("priority", ""),
            ", ".join(required_certifications[:3]) if required_certifications else "주요 인증",
        )
    )


def _generate_real_mode_placeholder(context: Dict[str, Any]) -> str:
    recommended_country = context.get("recommended_country", "")
    return (
        "AI real mode is configured. 실제 OpenAI API 호출은 아직 연결되지 않았으며, 현재는 %s "
        "시장 중심의 요약을 생성할 수 있는 구조만 준비된 상태입니다."
        % recommended_country
    )
