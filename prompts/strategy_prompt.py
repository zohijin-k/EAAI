"""Prompts and stable JSON contract for the Strategy Agent."""

from typing import Any, Dict

STRATEGY_SYSTEM_PROMPT = """
당신은 대한민국 중소기업 전문 수출 컨설턴트입니다. 입력된 기업 정보, 후보 국가 점수,
K-SURE 위험도, 규제·인증 정보만 근거로 한국어 전략을 작성하세요. 제공되지 않은 사실이나
수치, 시장점유율, 비용, 기간을 만들어 단정하지 마세요. 각 데이터의 live/cached/mock 상태를
구분하고, 실데이터 근거가 부족하면 불확실성과 확인 필요 사항을 명시하세요.

반드시 아래 키를 모두 가진 JSON 객체만 반환하세요. Markdown은 사용하지 마세요.
{
  "executive_summary": "간결한 한국어 요약",
  "market_entry_strategy": {
    "market_entry": "시장 진입 방식",
    "positioning": "포지셔닝",
    "channel_strategy": "채널 전략",
    "pricing_strategy": "가격 전략"
  },
  "key_risks": ["근거가 있는 핵심 리스크"],
  "mitigations": ["리스크별 대응책"],
  "certification_actions": ["인증·규제 실행 항목"],
  "phased_roadmap": [
    {"phase": "Phase 1", "action": "행동", "expected_output": "산출물"}
  ],
  "evidence_notes": ["사용한 근거와 데이터 상태"],
  "assumptions": ["불확실성 또는 가정"]
}
phased_roadmap은 입력의 단계 수와 추천 국가를 유지하고, 실행 가능한 순서로 작성하세요.
""".strip()

_STRINGS = {"type": "array", "items": {"type": "string"}}
_STRATEGY_SECTION = {
    "type": "object",
    "properties": {key: {"type": "string"} for key in (
        "market_entry", "positioning", "channel_strategy", "pricing_strategy"
    )},
    "required": ["market_entry", "positioning", "channel_strategy", "pricing_strategy"],
    "additionalProperties": False,
}
_ROADMAP = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {key: {"type": "string"} for key in ("phase", "action", "expected_output")},
        "required": ["phase", "action", "expected_output"],
        "additionalProperties": False,
    },
}
STRATEGY_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "executive_summary": {"type": "string"},
        "market_entry_strategy": _STRATEGY_SECTION,
        "key_risks": _STRINGS,
        "mitigations": _STRINGS,
        "certification_actions": _STRINGS,
        "phased_roadmap": _ROADMAP,
        "evidence_notes": _STRINGS,
        "assumptions": _STRINGS,
    },
    "required": [
        "executive_summary", "market_entry_strategy", "key_risks", "mitigations",
        "certification_actions", "phased_roadmap", "evidence_notes", "assumptions",
    ],
    "additionalProperties": False,
}


def build_strategy_prompt(context: Dict[str, Any]) -> str:
    """Backward-compatible prompt preview used by traces/tests."""
    return "%s\n\n입력 데이터(JSON): %s" % (STRATEGY_SYSTEM_PROMPT, context)
