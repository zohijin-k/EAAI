from typing import Dict, List

from schemas import AnalyzeExportRequest
from services.input_terms import is_food_related
from services.public_data_service import get_country_market_data


def recommend_markets(
    company_profile: Dict[str, object], payload: AnalyzeExportRequest
) -> List[Dict[str, object]]:
    countries = get_country_market_data(
        industry=payload.industry,
        product=payload.product,
        target_country=payload.target_country,
    )

    candidate_countries = []
    for country in countries:
        components = _fit_components(company_profile, country, payload)
        candidate_countries.append(
            {
                "country": country["country"],
                "market_size": country["market_size"],
                "growth_potential": country["growth_potential"],
                "competition_intensity": country["competition_intensity"],
                "export_fit": sum(components.values()),
                "fit_components": components,
                "market_keywords": country["market_keywords"],
                "summary": country["summary"],
                "preferred": payload.target_country == country["country"],
                "distribution_maturity": country["distribution_maturity"],
                "entry_barrier": country["entry_barrier"],
                "certification_difficulty": country["certification_difficulty"],
            }
        )

    candidate_countries.sort(
        key=lambda item: (
            item["preferred"],
            item["market_size"] + item["growth_potential"] + item["export_fit"],
        ),
        reverse=True,
    )
    # 위 순서는 최종 점수·적합성·성장성이 모두 같을 때만 사용한다.
    # 경쟁 강도와 위험등급을 반영하기 전에 후보를 탈락시키지 않는다.
    return candidate_countries


BASE_FIT = 45
SIZE_POINTS = {"small": 8, "medium": 12, "large": 15}
# 같은 100점 척도에서 기본점과 최대 규모 점수를 제외한 시장 여건 배점.
MARKET_POINTS = 100 - BASE_FIT - max(SIZE_POINTS.values())


def _fit_components(
    company_profile: Dict[str, object], country: Dict[str, object], payload: AnalyzeExportRequest
) -> Dict[str, int]:
    """항목별 적용 점수의 합이 API의 export_fit 과 같도록 상한 조정도 남긴다."""
    if company_profile["export_stage"] in ("pre-export", "export-entry"):
        market = int(country["ease_of_entry"]) + int(country["small_business_fit"])
    else:
        # 유통 성숙도는 0~100 지표이며 기업 준비도에 따라 중복 가산하지 않는다.
        market = int(country["distribution_maturity"]) * MARKET_POINTS // 100

    points = {
        "base": BASE_FIT,
        "company_size": SIZE_POINTS[payload.company_size],
        "market": min(market, MARKET_POINTS),
        "entry_barrier": -(int(country["entry_barrier"]) // 4)
        if int(company_profile["company_readiness_score"]) < 60 else 0,
        "food": int(country.get("food_fit_bonus", 0))
        if is_food_related(payload.industry, payload.product) else 0,
        "target": 10 if payload.target_country == country["country"] else 0,
    }
    points["cap_adjustment"] = min(0, 100 - sum(points.values()))
    return points
