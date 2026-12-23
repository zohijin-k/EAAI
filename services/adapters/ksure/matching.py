"""국가와 업종을 먼저 대조하고, 업종 일치 여부를 위험지수와 함께 전달한다."""

from collections import Counter
from typing import Any, Dict, List, Optional, Tuple


# 분석 국가 -> K-SURE 행(ctryNm 이름 또는 ctryCd 코드). 이름·코드는 실제 응답에서 확인한 값만 넣는다
# (확인 기록: docs/verification.md 10절). 어느 것과도 맞지 않으면 그 국가는 예시 데이터로 대체되고
# fallback_reason=country_not_in_dataset 으로 표시된다.
# 2026-12-15 실제 응답(1,994행) 확인: 미국·베트남·일본은 아래 이름 그대로 있었고, 아랍에미리트는
# ctryNm "아랍에미리트 연합"(띄어쓰기 포함), ctryCd "AE" 로 있었다.
COUNTRY_MAP: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "United States": {"names": ("미국",), "codes": ()},
    "Vietnam": {"names": ("베트남",), "codes": ()},
    "United Arab Emirates": {"names": ("아랍에미리트 연합",), "codes": ("AE",)},
    "Japan": {"names": ("일본",), "codes": ()},
}
# 하위호환: 국가 -> 대표 한글 이름
COUNTRY_NAME_MAP = {country: spec["names"][0] for country, spec in COUNTRY_MAP.items()}

# Simple industry -> K-SURE 업종(biztypNm/biztypCd) 매핑.
INDUSTRY_MAP = [
    {
        "keywords": ["food", "식품", "kimchi", "김치", "beverage", "snack", "sauce", "agri", "frozen"],
        "biztypNm": "식료품 제조업",
        "biztypCd": "10",
    },
    {
        "keywords": ["cosmetic", "화장품", "beauty", "chemical", "화학"],
        "biztypNm": "화학물질 및 화학제품 제조업",
        "biztypCd": "20",
    },
    {
        "keywords": ["textile", "섬유", "apparel", "clothing", "fabric"],
        "biztypNm": "섬유제품 제조업",
        "biztypCd": "13",
    },
    {
        "keywords": ["machinery", "기계", "machine", "equipment"],
        "biztypNm": "기타 기계 및 장비 제조업",
        "biztypCd": "29",
    },
    {
        "keywords": ["electronics", "전자", "electronic", "device", "semiconductor", "반도체"],
        "biztypNm": "전자부품·컴퓨터·영상·음향 및 통신장비 제조업",
        "biztypCd": "26",
    },
]


def resolve_industry_target(industry: str = "", product: str = "") -> Optional[Dict[str, str]]:
    """신고한 업종을 우선하며 해석할 수 없는 경우에만 품목으로 추정한다."""
    for field in (industry, product):
        text = (field or "").lower()
        for entry in INDUSTRY_MAP:
            if any(keyword.lower() in text for keyword in entry["keywords"]):
                return {"biztypNm": entry["biztypNm"], "biztypCd": entry["biztypCd"]}
    return None


def _country_rows(items: List[Dict[str, Any]], country: str) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """분석 국가에 해당하는 행과 매칭 방식('name' | 'code')을 돌려준다. 없으면 ([], None)."""
    spec = COUNTRY_MAP.get(country)
    if not spec:
        return [], None
    names, codes = set(spec["names"]), set(spec["codes"])
    by_name = [it for it in items if str(it.get("ctryNm", "")).strip() in names]
    if by_name:
        return by_name, "name"
    by_code = [it for it in items if codes and str(it.get("ctryCd", "")).strip() in codes]
    return (by_code, "code") if by_code else ([], None)


def _dataset_has_required(items: List[Dict[str, Any]]) -> bool:
    """분석에 필요한 매핑 국가가 최소 1개 이상 포함되어야 '사용 가능한' 실데이터로 인정."""
    return any(_country_rows(items, country)[0] for country in COUNTRY_MAP)


_INDUSTRY_MATCH_SUFFIX = {
    "exact_name": "",
    "code": " (업종 코드 일치)",
    "partial": " (업종명 부분 일치)",
}


def industry_match_label(match_type: Optional[str], biztyp_nm: Optional[str]) -> str:
    """화면·PDF·설명 문구에 쓰는 업종 표시. 국가 대표값을 업종 일치처럼 보이게 하지 않는다."""
    if match_type in _INDUSTRY_MATCH_SUFFIX and biztyp_nm:
        return "%s%s" % (biztyp_nm, _INDUSTRY_MATCH_SUFFIX[match_type])
    return "업종 미일치 · 국가 대표 위험지수"


def coverage_report(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """매핑 국가별 존재 여부와 INDUSTRY_MAP 5개 업종의 매칭 방식(값 없이 판정만)."""
    report: Dict[str, Any] = {}
    for country in COUNTRY_MAP:
        rows, how = _country_rows(items, country)
        industries = {}
        for entry in INDUSTRY_MAP:
            target = {"biztypNm": entry["biztypNm"], "biztypCd": entry["biztypCd"]}
            _, kind = _select_item_for_industry(rows, target) if rows else (None, None)
            industries[entry["biztypNm"]] = kind
        report[country] = {"found": bool(rows), "matched_by": how, "rows": len(rows), "industries": industries}
    return report


def _select_item_for_industry(
    country_items: List[Dict[str, Any]],
    industry_target: Optional[Dict[str, str]],
) -> tuple:
    if industry_target:
        target_name = industry_target["biztypNm"]
        target_code = industry_target["biztypCd"]
        for item in country_items:
            if str(item.get("biztypNm", "")).strip() == target_name:
                return item, "exact_name"
        for item in country_items:
            if str(item.get("biztypCd", "")).strip() == target_code:
                return item, "code"
        for item in country_items:
            biztyp_nm = str(item.get("biztypNm", "")).strip()
            if biztyp_nm and (target_name in biztyp_nm or biztyp_nm in target_name):
                return item, "partial"
    representative = _most_common_by_risk_index(country_items)
    return representative, "representative"


def _most_common_by_risk_index(country_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    risk_values = [
        str(item.get("riskIdx")).strip()
        for item in country_items
        if item.get("riskIdx") is not None
    ]
    if not risk_values:
        return country_items[0]
    # 빈도가 같으면 원본에서 먼저 나온 값이 대표값이므로 여기서 정렬하지 않는다.
    most_common_value = Counter(risk_values).most_common(1)[0][0]
    for item in country_items:
        if str(item.get("riskIdx")).strip() == most_common_value:
            return item
    return country_items[0]
