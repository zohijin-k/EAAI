"""LLM 이 쓴 전략 문장이 입력 근거 안에 있는지 검사하고, 벗어난 필드는 결정적 문장으로 되돌린다.

이미 있던 장치 (다시 만들지 않음):
- 추천 국가는 LLM 이 정하지 않는다. score_engine 점수 1위를 strategy_agent 가 확정한다.
- OpenRouter 호출은 strict JSON Schema(Structured Outputs)를 요구하고, 형식이 틀리면
  normalize_ai_strategy 가 필드 단위로 결정적 fallback 을 쓴다 (형식 검증).

여기서 더하는 것 (내용 검증):
1. ungrounded_number      — 문장 속 숫자가 입력 근거(JSON) 어디에도 없으면 근거 없는 수치로 본다.
                            (예: "시장점유율 30%", "18개월 내 손익분기")
2. unknown_country        — 후보 국가가 아닌 다른 나라를 언급하면 근거 밖 추천으로 본다.
3. recommended_missing    — 요약/진입 전략에 추천 국가가 빠져 있으면 다른 나라 이야기일 수 있다.
4. missing_certification  — 필수 인증이 실행 항목에서 빠지면 결정적 목록에서 채운다.

한계: 규칙 기반이라 '숫자 없는 사실 왜곡'(예: 없는 규제를 지어냄)은 잡지 못한다.
"""

import json
import re
from copy import deepcopy
from typing import Any, Dict, Iterable, List, Set, Tuple

# 영문명 -> 한국어 표기. 후보 밖 국가 언급을 찾는 데 쓴다.
# '인도'는 무역 용어 '인도(引渡) 조건'과 겹쳐 한국어 표기를 넣지 않았다.
KNOWN_COUNTRIES: Dict[str, List[str]] = {
    "United States": ["United States", "USA", "U.S.", "미국"],
    "Vietnam": ["Vietnam", "베트남"],
    "Japan": ["Japan", "일본"],
    "Germany": ["Germany", "독일"],
    "United Arab Emirates": ["United Arab Emirates", "UAE", "아랍에미리트"],
    "China": ["China", "중국"],
    "India": ["India"],
    "Thailand": ["Thailand", "태국"],
    "Indonesia": ["Indonesia", "인도네시아"],
    "Philippines": ["Philippines", "필리핀"],
    "Malaysia": ["Malaysia", "말레이시아"],
    "Singapore": ["Singapore", "싱가포르"],
    "Australia": ["Australia", "호주"],
    "Canada": ["Canada", "캐나다"],
    "Mexico": ["Mexico", "멕시코"],
    "Brazil": ["Brazil", "브라질"],
    "France": ["France", "프랑스"],
    "United Kingdom": ["United Kingdom", "영국"],
    "Saudi Arabia": ["Saudi Arabia", "사우디"],
    "Taiwan": ["Taiwan", "대만"],
    "Hong Kong": ["Hong Kong", "홍콩"],
    "Russia": ["Russia", "러시아"],
    "Italy": ["Italy", "이탈리아"],
    "Spain": ["Spain", "스페인"],
    "Netherlands": ["Netherlands", "네덜란드"],
}

_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
# A stage number or a country score is not evidence for an invented discount rate.
_PERCENT = re.compile(r"(" + _NUMBER.pattern + r")\s*(?:[%％]|퍼센트|percent\b)", re.IGNORECASE)
SMALL_INTEGERS_ALLOWED = 10  # 단계 번호·개수 표현(1~10)은 근거 없이도 허용

TEXT_FIELDS = ("executive_summary",)
STRATEGY_KEYS = ("market_entry", "positioning", "channel_strategy", "pricing_strategy")
LIST_FIELDS = ("key_risks", "mitigations", "certification_actions", "evidence_notes", "assumptions")


def _normalize_number(token: str) -> str:
    token = token.replace(",", "")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
    return token


def numbers_in(text: str) -> Set[str]:
    return {_normalize_number(t) for t in _NUMBER.findall(text or "")}


def percentages_in(text: str) -> Set[str]:
    return {_normalize_number(n) + "%" for n in _PERCENT.findall(text or "")}


def _allowed_numbers(text: str) -> Set[str]:
    allowed = numbers_in(text)
    allowed.update(str(i) for i in range(0, SMALL_INTEGERS_ALLOWED + 1))
    return allowed


def _candidate_countries(evidence: Dict[str, Any]) -> Set[str]:
    names: Set[str] = set()
    for key in ("country_scores", "risk_summary", "risk_analysis"):
        for row in evidence.get(key) or []:
            if isinstance(row, dict) and row.get("country"):
                names.add(str(row["country"]))
    names.update(str(k) for k in (evidence.get("regulation_analysis") or {}).keys())
    if evidence.get("recommended_country"):
        names.add(str(evidence["recommended_country"]))
    return names


def _mentions(text: str, alias: str) -> bool:
    if re.fullmatch(r"[A-Za-z .]+", alias):
        return re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(alias), text) is not None
    return alias in text


def _countries_mentioned(text: str) -> Set[str]:
    return {name for name, aliases in KNOWN_COUNTRIES.items() if any(_mentions(text, a) for a in aliases)}


def _mentions_country(text: str, country: str) -> bool:
    aliases = KNOWN_COUNTRIES.get(country, [country])
    return any(_mentions(text, a) for a in aliases)


def _field_texts(strategy: Dict[str, Any]) -> Iterable[Tuple[str, str]]:
    yield "executive_summary", str(strategy.get("executive_summary", ""))
    section = strategy.get("market_entry_strategy") or {}
    for key in STRATEGY_KEYS:
        yield "market_entry_strategy.%s" % key, str(section.get(key, ""))
    for key in LIST_FIELDS:
        yield key, " ".join(str(x) for x in strategy.get(key) or [])
    roadmap = strategy.get("phased_roadmap") or []
    yield "phased_roadmap", " ".join(
        "%s %s" % (step.get("action", ""), step.get("expected_output", ""))
        for step in roadmap if isinstance(step, dict))


def check_grounding(strategy: Dict[str, Any], evidence: Dict[str, Any]) -> List[Dict[str, str]]:
    """위반 목록을 돌려준다. evidence 는 LLM 에 준 입력(근거) 그 자체여야 한다."""
    evidence = {k: v for k, v in evidence.items() if k != "strategy"}  # 검토 대상 문장은 근거가 아니다
    source = json.dumps(evidence, ensure_ascii=False, default=str)
    allowed = _allowed_numbers(source)
    percentages = percentages_in(source)
    candidates = _candidate_countries(evidence)
    recommended = str(evidence.get("recommended_country") or "")
    violations: List[Dict[str, str]] = []

    for field, text in _field_texts(strategy):
        # Remove percentage tokens first, so an unsupported 30% is reported only once.
        extra = sorted((numbers_in(_PERCENT.sub(" ", text)) - allowed)
                       | (percentages_in(text) - percentages))
        if extra:
            violations.append({"field": field, "type": "ungrounded_number", "detail": ", ".join(extra[:5])})
        foreign = sorted(_countries_mentioned(text) - candidates)
        if foreign:
            violations.append({"field": field, "type": "unknown_country", "detail": ", ".join(foreign)})

    if recommended:
        headline = "%s %s" % (strategy.get("executive_summary", ""),
                              (strategy.get("market_entry_strategy") or {}).get("market_entry", ""))
        if not _mentions_country(headline, recommended):
            violations.append({"field": "executive_summary", "type": "recommended_missing",
                               "detail": recommended})

    required = [str(c) for c in evidence.get("required_certifications") or []]
    actions = " ".join(str(a) for a in strategy.get("certification_actions") or [])
    missing = [c for c in required if c not in actions]
    if missing:
        violations.append({"field": "certification_actions", "type": "missing_certification",
                           "detail": ", ".join(missing)})
    return violations


def enforce_grounding(
    strategy: Dict[str, Any], fallback: Dict[str, Any], evidence: Dict[str, Any]
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """위반이 있는 필드만 결정적 fallback 값으로 바꾼다. (결과, 보고서)"""
    violations = check_grounding(strategy, evidence)
    result = deepcopy(strategy)
    replaced: List[str] = []
    for field in sorted({v["field"] for v in violations}):
        if field == "certification_actions":
            missing = [c for c in evidence.get("required_certifications") or []
                       if c not in " ".join(result.get("certification_actions") or [])]
            numeric_bad = any(v["field"] == field and v["type"] != "missing_certification" for v in violations)
            base = list(fallback.get(field) or []) if numeric_bad else list(result.get(field) or [])
            result[field] = base + [c for c in missing if c not in base]
        elif field.startswith("market_entry_strategy."):
            key = field.split(".", 1)[1]
            section = dict(result.get("market_entry_strategy") or {})
            section[key] = (fallback.get("market_entry_strategy") or {}).get(key, section.get(key, ""))
            result["market_entry_strategy"] = section
        else:
            result[field] = deepcopy(fallback.get(field))
        replaced.append(field)
    report = {
        "checked": True,
        "passed": not violations,
        "violations": violations,
        "replaced_fields": replaced,
    }
    return result, report
