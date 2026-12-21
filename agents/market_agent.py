from typing import Dict, List

from schemas import AnalyzeExportRequest
from services.input_terms import FOOD_KO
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
        export_fit = _calculate_export_fit(company_profile, country, payload)
        candidate_countries.append(
            {
                "country": country["country"],
                "market_size": country["market_size"],
                "growth_potential": country["growth_potential"],
                "competition_intensity": country["competition_intensity"],
                "export_fit": export_fit,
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
    return candidate_countries[:4]


def _calculate_export_fit(
    company_profile: Dict[str, object], country: Dict[str, object], payload: AnalyzeExportRequest
) -> int:
    fit_score = 45
    export_stage = company_profile["export_stage"]
    readiness_score = int(company_profile["company_readiness_score"])

    if export_stage in ["pre-export", "export-entry"]:
        fit_score += int(country["ease_of_entry"])
        fit_score += int(country["small_business_fit"])
    else:
        fit_score += int(country["distribution_maturity"]) // 2

    if payload.company_size == "small":
        fit_score += 8
    elif payload.company_size == "medium":
        fit_score += 12
    else:
        fit_score += 15

    if readiness_score < 60:
        fit_score -= int(country["entry_barrier"]) // 4
    else:
        fit_score += int(country["distribution_maturity"]) // 4

    if payload.target_country and payload.target_country == country["country"]:
        fit_score += 10

    if _is_food_related(payload.industry, payload.product):
        fit_score += int(country.get("food_fit_bonus", 0))

    return min(fit_score, 100)


def _is_food_related(industry: str, product: str) -> bool:
    text = "%s %s" % (industry.lower(), product.lower())
    return any(keyword in text for keyword in ["food", "kimchi", "beverage", "snack", *FOOD_KO])
