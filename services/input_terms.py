"""사용자가 적은 국가명·품목을 내부 기준으로 맞춘다. 같은 뜻의 한글과 영문은 같은 결과를 내야 한다."""

from typing import Optional

from services.adapters.ksure.matching import resolve_industry_target
from services.ai_grounding import KNOWN_COUNTRIES

# 문장 속 언급을 찾는 KNOWN_COUNTRIES 에 넣으면 오탐이 나는 표기. 입력값 전체가 일치할 때만 쓴다.
_INPUT_ONLY_ALIASES = {
    "us": "United States",
    "united states of america": "United States",
    "uk": "United Kingdom",
    "인도": "India",
    "사우디아라비아": "Saudi Arabia",
    "아랍에미리트연합": "United Arab Emirates",
}
_COUNTRY_BY_ALIAS = {
    alias.casefold(): name for name, aliases in KNOWN_COUNTRIES.items() for alias in [name, *aliases]
}
_COUNTRY_BY_ALIAS.update(_INPUT_ONLY_ALIASES)

FOOD_KO = ["식품", "김치", "음료", "과자", "스낵", "소스"]
BEAUTY_KO = ["화장품", "뷰티"]
MACHINE_KO = ["기계", "부품"]


def canonical_country(value: Optional[str]) -> Optional[str]:
    """'일본'·'japan' -> 'Japan'. 모르는 국가는 적은 그대로, 빈 값은 None."""
    text = " ".join((value or "").split())
    if not text:
        return None
    return _COUNTRY_BY_ALIAS.get(text.casefold()) or _COUNTRY_BY_ALIAS.get(text.casefold().replace(" ", "")) or text


_FOOD_WORDS = ("food", "kimchi", "beverage", "snack", "agri", "frozen", "sauce", *FOOD_KO)


def is_food_related(industry: str, product: str) -> bool:
    """기업 준비도, 국가별 식품 적합도, 인증 안내에 같은 기준을 적용한다.

    위험등급처럼 신고한 업종을 먼저 보고, 업종을 해석할 수 없을 때만 품목으로 추정한다.
    그래야 기계 업종의 '식품 포장기계'가 식품으로 처리되지 않는다.
    """
    if any(word in industry.casefold() for word in _FOOD_WORDS):
        return True
    if resolve_industry_target(industry):
        return False
    return any(word in product.casefold() for word in _FOOD_WORDS)


def is_food_or_beauty_product(industry: str, product: str) -> bool:
    """품목 이름의 식품·화장품 표현은 업종이 식품·화장품이거나 해석할 수 없을 때만 인정한다."""
    sector = resolve_industry_target(industry)
    if sector and sector["biztypCd"] not in ("10", "20"):
        return False
    return any(word in product.casefold() for word in ("food", "cosmetic", "beauty", "식품", *BEAUTY_KO))
