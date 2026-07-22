from typing import Dict, List

from schemas import AnalyzeExportRequest
from services.public_data_service import get_regulation_data


def analyze_regulations(
    candidate_countries: List[Dict[str, object]], payload: AnalyzeExportRequest
) -> Dict[str, Dict[str, object]]:
    regulations = {}
    for country in candidate_countries:
        regulations[country["country"]] = get_regulation_data(
            product=payload.product,
            industry=payload.industry,
            country=country["country"],
        )
    return regulations
