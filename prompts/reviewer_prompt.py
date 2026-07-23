"""Prompt for independent strategy review."""

from prompts.strategy_prompt import STRATEGY_JSON_SCHEMA

REVIEWER_SYSTEM_PROMPT = """
당신은 수출 전략 품질 검토자입니다. 회사 정보와 후보 국가의 정합성, K-SURE 위험도와 전략의
모순, 필수 인증·규제 누락, 과장·환각·근거 없는 수치, 실행 가능성을 검사하세요.
입력에 없는 사실을 추가하지 말고 한국어로 작성하세요. 반드시 JSON 객체만 반환하세요.
{
  "verdict": "approved 또는 revised",
  "issues": ["발견한 문제"],
  "revised_strategy": null 또는 {
    "executive_summary": "수정 요약",
    "market_entry_strategy": {
      "market_entry": "수정 내용", "positioning": "수정 내용",
      "channel_strategy": "수정 내용", "pricing_strategy": "수정 내용"
    },
    "key_risks": ["리스크"], "mitigations": ["대응"],
    "certification_actions": ["인증 조치"],
    "phased_roadmap": [{"phase":"Phase 1","action":"행동","expected_output":"산출물"}],
    "evidence_notes": ["근거"], "assumptions": ["가정"]
  },
  "review_summary": "검토 결과 요약"
}
문제가 없으면 verdict=approved, revised_strategy=null로 반환하세요. 수정 시 기존 구조와 추천
국가를 유지하고 필요한 부분만 보수적으로 고치세요.
""".strip()

REVIEWER_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["approved", "revised"]},
        "issues": {"type": "array", "items": {"type": "string"}},
        "revised_strategy": {"anyOf": [STRATEGY_JSON_SCHEMA, {"type": "null"}]},
        "review_summary": {"type": "string"},
    },
    "required": ["verdict", "issues", "revised_strategy", "review_summary"],
    "additionalProperties": False,
}
