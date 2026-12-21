"""분석 응답의 출처·재현 정보(provenance).

한 응답 안에 섞여 있는 세 종류의 값을 구분해 남긴다.
- 실제 공공데이터(K-SURE 위험지수, 국가별로 live/cached/mock 이 다를 수 있음)
- 예시(데모) 데이터: 시장 지표·규제/인증·환율 — KOTRA/EXIM 어댑터는 미연동 자리표시자라 항상 예시값
- AI 생성 문장: AI_MODE=real 로 OpenRouter 호출이 성공한 경우에만

input_sha256 + score_engine_version + ksure_dataset_sha256 이 같으면 country_scores 와
recommended_country 는 같아야 한다(결정적 계산). tests/test_reproducibility.py 가 이를 고정한다.
"""

import hashlib
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from services.score_engine import SCORE_ENGINE_VERSION, WEIGHTS

# KOTRA/EXIM 미연동(자리표시자)이라 항상 예시값인 응답 항목
EXAMPLE_DATA_FIELDS = [
    "country_scores[].market_size",
    "country_scores[].growth_potential",
    "country_scores[].competition_intensity",
    "country_scores[].export_fit",
    "country_scores[].market_keywords",
    "required_certifications",
    "risk_summary[].exchange_risk",
    "risk_summary[].payment_risk",
    "risk_summary[].logistics_risk",
    "risk_summary[].regulatory_risk",
]


def canonical_sha256(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_provenance(
    request_payload: Dict[str, Any],
    company_readiness: int,
    risk_analysis: List[Dict[str, Any]],
    ranked: List[Dict[str, Any]],
    public_data_mode: str,
    ai_mode: str,
    ai_metadata: Optional[Dict[str, Any]],
    review: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    country_sources = []
    dataset_sha = None
    for risk in risk_analysis:
        status = risk.get("data_status", "mock")
        country_sources.append({
            "country": risk.get("country"),
            "risk_data_status": status,
            "risk_index": risk.get("riskIdx") if status in ("live", "cached") else None,
            "fetched_at": risk.get("fetched_at"),
            "fallback_reason": risk.get("fallback_reason") if status == "mock" else None,
            # exact_name | code | partial | representative(업종 미일치, 국가 대표값). 예시 데이터면 None.
            "industry_match_type": risk.get("industry_match_type") if status in ("live", "cached") else None,
        })
        dataset_sha = dataset_sha or risk.get("dataset_sha256")

    ai_source = (ai_metadata or {}).get("source")
    review_source = (review or {}).get("source")
    ai_fields = []
    if ai_source == "openrouter":
        ai_fields = ["executive_summary", "strategy", "roadmap"]
    elif review_source == "openrouter" and (review or {}).get("verdict") == "revised":
        ai_fields = ["executive_summary", "strategy", "roadmap"]

    replaced = []
    for report in ((ai_metadata or {}).get("grounding"), (review or {}).get("grounding")):
        if isinstance(report, dict):
            replaced.extend(f for f in report.get("replaced_fields", []) if f not in replaced)

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input_sha256": canonical_sha256(request_payload),
        "score_engine_version": SCORE_ENGINE_VERSION,
        "example_data_version": "2026-12-21.1",
        "risk_mapping_version": "2026-12-21.1",
        "score_weights": dict(WEIGHTS),
        "company_readiness": company_readiness,
        "public_data_mode": public_data_mode,
        "ai_mode": ai_mode,
        "ksure_dataset_sha256": dataset_sha,
        "country_risk_sources": country_sources,
        # 화면 표시 대상 밖의 나라까지 포함해 탈락 이유와 적용된 가산점을 재현한다.
        "candidate_ranking": [
            {key: row[key] for key in (
                "country", "market_size", "growth_potential", "competition_intensity",
                "export_fit", "fit_components", "risk_score", "export_suitability_score", "preferred",
            )}
            for row in ranked
        ],
        "example_data_fields": list(EXAMPLE_DATA_FIELDS),
        "deterministic_fields": ["recommended_country", "country_scores", "required_certifications"],
        "ai_generated_fields": ai_fields,
        # 근거 검사(services/ai_grounding.py)에서 걸려 결정적 문장으로 되돌린 필드
        "ai_fields_replaced_by_grounding": replaced if ai_fields else [],
    }
