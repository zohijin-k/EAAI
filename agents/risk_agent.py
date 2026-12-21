from functools import lru_cache
from typing import Dict, List

from services.adapters import ksure_adapter
from schemas import AnalyzeExportRequest
from services.public_data_service import get_country_risk_data, get_exchange_data


def analyze_risks(
    candidate_countries: List[Dict[str, object]], payload: AnalyzeExportRequest
) -> List[Dict[str, str]]:
    # Local lazy snapshot. Mock mode and unmapped countries require no fetch.
    dataset = lru_cache(maxsize=1)(ksure_adapter.get_dataset)
    results = []
    for candidate in candidate_countries:
        risk = get_country_risk_data(
            candidate["country"],
            industry=payload.industry,
            product=payload.product,
            dataset_reader=dataset,
        )
        exchange = get_exchange_data(candidate["country"])
        summary = "%s 환율 기준 통화는 %s이며 변동성은 %s입니다." % (
            risk["summary"],
            exchange["currency"],
            exchange["volatility"],
        )

        if risk.get("riskIdx") is not None:
            summary = "%s K-SURE 위험지수 %s가 반영되었습니다." % (
                summary,
                risk.get("riskIdx"),
            )

        results.append(
            {
                "country": candidate["country"],
                "overall_risk": risk["overall_risk"],
                "exchange_risk": "%s (%s)" % (
                    risk["exchange_risk"],
                    exchange["trend"],
                ),
                "payment_risk": risk["payment_risk"],
                "logistics_risk": risk["logistics_risk"],
                "regulatory_risk": risk["regulatory_risk"],
                "summary": summary,
                "ksure_api_connected": risk.get("ksure_api_connected", False),
                "ksure_api_message": risk.get(
                    "ksure_api_message",
                    "K-SURE Risk Index fallback to mock data",
                ),
                "riskIdx": risk.get("riskIdx"),
                "biztypNm": risk.get("biztypNm"),
                "industry_match_type": risk.get("industry_match_type"),
                "industry_match_label": risk.get("industry_match_label"),
                "data_status": risk.get("data_status", "mock"),
                "source_state": risk.get("source_state", risk.get("data_status", "mock")),
                "is_stale": risk.get("is_stale", False),
                "fetched_at": risk.get("fetched_at"),
                "cache_age_seconds": risk.get("cache_age_seconds"),
                "cache_ttl_seconds": risk.get("cache_ttl_seconds"),
                "last_refresh_success_at": risk.get("last_refresh_success_at"),
                "fallback_reason": risk.get("fallback_reason"),
                "dataset_name": risk.get("dataset_name"),
                "dataset_sha256": risk.get("dataset_sha256"),
            }
        )

    return results
