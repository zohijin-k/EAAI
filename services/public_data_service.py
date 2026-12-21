import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from schemas import (
    NormalizedExchangeData,
    NormalizedMarketData,
    NormalizedRegulationData,
    NormalizedRiskData,
)
from services.score_engine import parse_risk_index
from services.input_terms import BEAUTY_KO, FOOD_KO, MACHINE_KO
from services.adapters.exim_adapter import fetch_exchange_rate
from services.adapters.kotra_adapter import (
    fetch_certifications,
    fetch_country_info,
    fetch_import_regulations,
    fetch_market_news,
    fetch_product_db,
)
from services.adapters.ksure_adapter import (
    DatasetReader,
    fetch_buyer_risk,
    fetch_country_risk,
    fetch_credit_rating,
)


load_dotenv()


def get_public_data_mode() -> str:
    mode = os.getenv("PUBLIC_DATA_MODE", "mock").strip().lower()
    if mode not in ["mock", "real"]:
        return "mock"
    return mode


def get_country_market_data(
    product: str, industry: str, target_country: Optional[str] = None
) -> List[Dict[str, Any]]:
    if get_public_data_mode() == "real":
        country_info = fetch_country_info(product, industry, target_country)
        market_news = fetch_market_news(product, industry, target_country)
        product_db = fetch_product_db(product, industry)
        if country_info or market_news or product_db:
            return _normalize_market_data_from_real_sources(
                product=product,
                industry=industry,
                target_country=target_country,
                country_info=country_info,
                market_news=market_news,
                product_db=product_db,
            )

    return _get_mock_country_market_data(
        industry=industry,
        product=product,
        target_country=target_country,
    )


def get_regulation_data(product: str, industry: str, country: str) -> Dict[str, Any]:
    if get_public_data_mode() == "real":
        regulation_data = fetch_import_regulations(product, industry, country)
        certification_data = fetch_certifications(product, industry, country)
        if regulation_data or certification_data:
            return _normalize_regulation_data_from_real_sources(
                country=country,
                regulation_data=regulation_data,
                certification_data=certification_data,
            )

    return _get_mock_single_regulation_data(
        country=country,
        product=product,
        industry=industry,
    )


def get_country_risk_data(
    country: str, industry: str = "", product: str = "", *,
    dataset_reader: Optional[DatasetReader] = None,
) -> Dict[str, Any]:
    if get_public_data_mode() == "real":
        risk_data = fetch_country_risk(country, industry=industry, product=product, dataset_reader=dataset_reader)
        credit_data = fetch_credit_rating(country)
        buyer_data = fetch_buyer_risk(country)
        if risk_data or credit_data or buyer_data:
            normalized_risk = _normalize_risk_data_from_real_sources(
                country=country,
                risk_data=risk_data,
                credit_data=credit_data,
                buyer_data=buyer_data,
            )
            if normalized_risk.get("ksure_api_connected"):
                return normalized_risk

        fallback_reason = ("invalid_risk_index" if risk_data and risk_data.get("connected")
                           else (risk_data or {}).get("fallback_reason") or "ksure_no_data")
    else:
        fallback_reason = "public_data_mode_mock"

    mock_risk = _get_mock_single_country_risk_data(country)
    mock_risk["ksure_api_connected"] = False
    mock_risk["ksure_api_message"] = "K-SURE Risk Index fallback to mock data"
    mock_risk["data_status"] = "mock"
    mock_risk["source_state"] = "mock"
    mock_risk["is_stale"] = False
    mock_risk["fetched_at"] = None
    mock_risk["cache_age_seconds"] = None
    # 예시(데모) 위험 데이터로 대체된 이유: public_data_mode_mock / country_not_mapped /
    # country_not_in_dataset / no_api_key / cold_fetch_failed / upstream_cooldown ...
    mock_risk["fallback_reason"] = fallback_reason
    return mock_risk


def _ksure_message_for_status(data_status: Optional[str]) -> str:
    if data_status == "cached":
        return "K-SURE Risk Index served from recent cache"
    return "K-SURE Risk Index API connected"


def get_exchange_data(country: str) -> Dict[str, Any]:
    if get_public_data_mode() == "real":
        exchange_data = fetch_exchange_rate(country)
        if exchange_data:
            return _normalize_exchange_data_from_real_sources(country, exchange_data)

    return _get_mock_exchange_data(country)


def _get_mock_country_market_data(
    industry: str, product: str, target_country: Optional[str] = None
) -> List[Dict[str, Any]]:
    product_hint = product.lower()
    industry_hint = industry.lower()
    is_food = any(
        keyword in "%s %s" % (industry_hint, product_hint)
        for keyword in ["food", "kimchi", "beverage", "snack", "sauce", *FOOD_KO]
    )

    base_countries = [
        {
            "country": "Vietnam",
            "market_size": 82,
            "growth_potential": 88,
            "competition_intensity": 54,
            "ease_of_entry": 18,
            "distribution_maturity": 70,
            "small_business_fit": 16,
            "entry_barrier": 42,
            "certification_difficulty": 52,
            "food_fit_bonus": 8,
            "market_keywords": ["ASEAN growth", "K-food friendly", "urban retail"],
            "summary": "%s 및 %s 수요가 빠르게 성장 중인 동남아 거점 시장" % (industry, product),
            "source": "mock-kotra",
        },
        {
            "country": "United States",
            "market_size": 96,
            "growth_potential": 78,
            "competition_intensity": 82,
            "ease_of_entry": 8,
            "distribution_maturity": 94,
            "small_business_fit": 8,
            "entry_barrier": 76,
            "certification_difficulty": 78,
            "food_fit_bonus": 12,
            "market_keywords": ["large diaspora demand", "premium retail", "strict compliance"],
            "summary": "%s의 시장 규모는 매우 크지만 경쟁과 규제가 높은 프리미엄 시장" % product,
            "source": "mock-kotra",
        },
        {
            "country": "Japan",
            "market_size": 84,
            "growth_potential": 72,
            "competition_intensity": 66,
            "ease_of_entry": 14,
            "distribution_maturity": 88,
            "small_business_fit": 12,
            "entry_barrier": 58,
            "certification_difficulty": 64,
            "food_fit_bonus": 7,
            "market_keywords": ["quality-driven", "fast logistics", "labeling precision"],
            "summary": "품질 중심의 %s 수요가 안정적이며 한국 기업 진출 장벽이 상대적으로 낮은 시장" % industry,
            "source": "mock-kotra",
        },
        {
            "country": "Germany",
            "market_size": 86,
            "growth_potential": 74,
            "competition_intensity": 76,
            "ease_of_entry": 10,
            "distribution_maturity": 90,
            "small_business_fit": 9,
            "entry_barrier": 72,
            "certification_difficulty": 74,
            "food_fit_bonus": 4,
            "market_keywords": ["EU gateway", "compliance heavy", "high-value buyers"],
            "summary": "EU 진출 교두보로 활용 가능한 고부가가치 %s 시장" % product,
            "source": "mock-kotra",
        },
        {
            "country": "United Arab Emirates",
            "market_size": 73,
            "growth_potential": 81,
            "competition_intensity": 48,
            "ease_of_entry": 17,
            "distribution_maturity": 68,
            "small_business_fit": 15,
            "entry_barrier": 46,
            "certification_difficulty": 57,
            "food_fit_bonus": 10,
            "market_keywords": ["re-export hub", "premium import", "halal demand"],
            "summary": "중동 재수출 허브로서 %s 테스트 마켓으로 유리한 시장" % product,
            "source": "mock-kotra",
        },
    ]

    if any(
        keyword in product_hint for keyword in ["food", "cosmetic", "beauty", "consumer", "식품", *BEAUTY_KO]
    ):
        base_countries[0]["growth_potential"] += 4
        base_countries[2]["small_business_fit"] += 3
        base_countries[4]["market_size"] += 4

    if any(
        keyword in product_hint for keyword in ["machine", "part", "industrial", "component", *MACHINE_KO]
    ):
        base_countries[1]["market_size"] += 3
        base_countries[3]["growth_potential"] += 5
        base_countries[3]["distribution_maturity"] += 2

    if is_food:
        for country in base_countries:
            country["summary"] = (
                "%s. 식품 수출 기준 라벨링 및 통관 대응을 함께 검토해야 함"
                % country["summary"]
            )

    if target_country and target_country not in [item["country"] for item in base_countries]:
        base_countries.append(
            {
                "country": target_country,
                "market_size": 70,
                "growth_potential": 68,
                "competition_intensity": 60,
                "ease_of_entry": 12,
                "distribution_maturity": 72,
                "small_business_fit": 12,
                "entry_barrier": 55,
                "certification_difficulty": 60,
                "food_fit_bonus": 6 if is_food else 0,
                "market_keywords": ["user selected", "custom review", "market validation needed"],
                "summary": "%s은(는) 사용자가 지정한 우선 검토 국가로 mock 후보군에 포함되었습니다."
                % target_country,
                "source": "mock-kotra",
            }
        )

    return [NormalizedMarketData(**country).model_dump() for country in base_countries]


def _get_mock_single_country_risk_data(country: str) -> Dict[str, Any]:
    risk_map = {
        "Vietnam": {
            "country": "Vietnam",
            "overall_risk": "Medium",
            "exchange_risk": "Medium",
            "payment_risk": "Medium",
            "logistics_risk": "Low",
            "regulatory_risk": "Medium",
            "summary": "성장성은 높지만 바이어 신용, 냉장유통 여부, 인증 준비 수준 점검이 필요합니다.",
            "source": "mock-ksure",
        },
        "United States": {
            "country": "United States",
            "overall_risk": "Medium-High",
            "exchange_risk": "Low",
            "payment_risk": "Low",
            "logistics_risk": "Medium",
            "regulatory_risk": "High",
            "summary": "시장성은 크지만 제품책임, 인증, 통관 규정 대응 역량이 중요합니다.",
            "source": "mock-ksure",
        },
        "Japan": {
            "country": "Japan",
            "overall_risk": "Low-Medium",
            "exchange_risk": "Medium",
            "payment_risk": "Low",
            "logistics_risk": "Low",
            "regulatory_risk": "Medium",
            "summary": "품질 및 납기 요구가 높아 사전 품질관리 체계가 중요합니다.",
            "source": "mock-ksure",
        },
        "Germany": {
            "country": "Germany",
            "overall_risk": "Medium",
            "exchange_risk": "Medium",
            "payment_risk": "Low",
            "logistics_risk": "Medium",
            "regulatory_risk": "High",
            "summary": "EU 규격 적합성 검토와 문서화 대응이 핵심 리스크입니다.",
            "source": "mock-ksure",
        },
        "United Arab Emirates": {
            "country": "United Arab Emirates",
            "overall_risk": "Medium",
            "exchange_risk": "Low",
            "payment_risk": "Medium",
            "logistics_risk": "Medium",
            "regulatory_risk": "Medium",
            "summary": "현지 파트너 의존도가 높아 계약 구조와 유통권 설정이 중요합니다.",
            "source": "mock-ksure",
        },
    }

    if country not in risk_map:
        risk_map[country] = {
            "country": country,
            "overall_risk": "Medium",
            "exchange_risk": "Medium",
            "payment_risk": "Medium",
            "logistics_risk": "Medium",
            "regulatory_risk": "Medium",
            "summary": "%s 국가는 mock 기본 리스크 데이터를 사용합니다." % country,
            "source": "mock-ksure",
        }

    return NormalizedRiskData(**risk_map[country]).model_dump()


def _get_mock_single_regulation_data(
    country: str, product: str, industry: str
) -> Dict[str, Any]:
    product_hint = product.lower()
    industry_hint = industry.lower()
    is_food = any(
        keyword in "%s %s" % (industry_hint, product_hint)
        for keyword in ["food", "kimchi", "beverage", "snack", "sauce", *FOOD_KO]
    )

    default_certifications = [
        "Commercial Invoice",
        "Packing List",
        "Certificate of Origin",
    ]
    if any(keyword in product_hint for keyword in ["food", "cosmetic", "beauty", "식품", *BEAUTY_KO]):
        default_certifications.append("Product Safety / Labeling Review")
    if any(keyword in product_hint for keyword in ["electronic", "battery", "device"]):
        default_certifications.append("Electrical Safety Certification")

    regulation_map = {
        "Vietnam": {
            "country": "Vietnam",
            "required_certifications": default_certifications + ["Vietnamese Labeling Review"],
            "regulation_notes": "%s 품목의 현지 라벨링 및 수입자 등록 여부를 우선 점검해야 합니다."
            % industry,
            "source": "mock-kotra",
        },
        "United States": {
            "country": "United States",
            "required_certifications": default_certifications + ["FDA or FCC Review"],
            "regulation_notes": "제품군에 따라 FDA, FCC, CPSIA 등 개별 규제 검토가 필요합니다.",
            "source": "mock-kotra",
        },
        "Japan": {
            "country": "Japan",
            "required_certifications": default_certifications + ["Japanese Labeling Review"],
            "regulation_notes": "일본어 표시사항, 품질기준, 현지 유통 파트너 요구사항 검토가 필요합니다.",
            "source": "mock-kotra",
        },
        "Germany": {
            "country": "Germany",
            "required_certifications": default_certifications + ["CE / EU Compliance Review"],
            "regulation_notes": "CE 적합성 및 REACH/RoHS 등 EU 공통 규제 검토가 중요합니다.",
            "source": "mock-kotra",
        },
        "United Arab Emirates": {
            "country": "United Arab Emirates",
            "required_certifications": default_certifications + ["G-Mark or Local Registration Review"],
            "regulation_notes": "품목별 현지 등록과 아랍어 라벨링 요건을 함께 점검해야 합니다.",
            "source": "mock-kotra",
        },
    }

    if is_food:
        regulation_map["United States"]["required_certifications"] = [
            "HACCP",
            "FDA Food Facility Registration",
            "Nutrition Facts Label",
            "Country of Origin Labeling",
            "Import food safety inspection",
        ]
        regulation_map["United States"]["regulation_notes"] = (
            "미국 식품 수출 기준으로 FDA 시설등록, 영양성분표, 원산지 표시, 식품 안전 검사 대응이 필요합니다."
        )
        regulation_map["Vietnam"]["required_certifications"] = [
            "HACCP",
            "Vietnamese Labeling Review",
            "Ingredient Specification",
            "Shelf-life Verification",
        ]
        regulation_map["Japan"]["required_certifications"] = [
            "HACCP",
            "Japanese Labeling Review",
            "Ingredient and Allergen Review",
            "Import food sanitation compliance",
        ]
        regulation_map["United Arab Emirates"]["required_certifications"] = [
            "HACCP",
            "Arabic Labeling Review",
            "Import food safety inspection",
            "Halal Review if applicable",
        ]

    if country not in regulation_map:
        regulation_map[country] = {
            "country": country,
            "required_certifications": list(default_certifications),
            "regulation_notes": "%s 시장은 mock 기본 규제 정보를 사용합니다." % country,
            "source": "mock-kotra",
        }

    return NormalizedRegulationData(**regulation_map[country]).model_dump()


def _get_mock_exchange_data(country: str) -> Dict[str, Any]:
    exchange_map = {
        "United States": {
            "country": "United States",
            "currency": "USD",
            "exchange_rate": 1385.5,
            "trend": "stable",
            "volatility": "low",
            "source": "mock-exim",
        },
        "Japan": {
            "country": "Japan",
            "currency": "JPY",
            "exchange_rate": 9.55,
            "trend": "mixed",
            "volatility": "medium",
            "source": "mock-exim",
        },
        "Vietnam": {
            "country": "Vietnam",
            "currency": "VND",
            "exchange_rate": 0.053,
            "trend": "stable",
            "volatility": "medium",
            "source": "mock-exim",
        },
        "Germany": {
            "country": "Germany",
            "currency": "EUR",
            "exchange_rate": 1485.2,
            "trend": "mixed",
            "volatility": "medium",
            "source": "mock-exim",
        },
        "United Arab Emirates": {
            "country": "United Arab Emirates",
            "currency": "AED",
            "exchange_rate": 377.2,
            "trend": "stable",
            "volatility": "low",
            "source": "mock-exim",
        },
    }

    if country not in exchange_map:
        exchange_map[country] = {
            "country": country,
            "currency": "N/A",
            "exchange_rate": 1.0,
            "trend": "unknown",
            "volatility": "medium",
            "source": "mock-exim",
        }

    return NormalizedExchangeData(**exchange_map[country]).model_dump()


def _normalize_market_data_from_real_sources(
    product: str,
    industry: str,
    target_country: Optional[str],
    country_info: List[Dict[str, Any]],
    market_news: List[Dict[str, Any]],
    product_db: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    return _get_mock_country_market_data(industry, product, target_country)


def _normalize_regulation_data_from_real_sources(
    country: str,
    regulation_data: Dict[str, Any],
    certification_data: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "country": country,
        "required_certifications": certification_data.get(
            "required_certifications", ["Commercial Invoice", "Packing List"]
        ),
        "regulation_notes": regulation_data.get(
            "regulation_notes", "%s 시장의 실제 규제 데이터 정규화 준비 중입니다." % country
        ),
        "source": "real-kotra",
    }


def _normalize_risk_data_from_real_sources(
    country: str,
    risk_data: Dict[str, Any],
    credit_data: Dict[str, Any],
    buyer_data: Dict[str, Any],
) -> Dict[str, Any]:
    if risk_data.get("connected") and parse_risk_index(risk_data.get("riskIdx")) is not None:
        summary = (
            "%s 시장의 K-SURE 위험지수는 %s이며, 업종 기준은 %s입니다."
            % (
                country,
                risk_data.get("riskIdx"),
                risk_data.get("industry_match_label") or risk_data.get("biztypNm", "기본"),
            )
        )
        return {
            "country": country,
            "overall_risk": _map_risk_index_to_level(risk_data.get("riskIdx")),
            "exchange_risk": "Medium",
            "payment_risk": buyer_data.get("payment_risk", "Medium"),
            "logistics_risk": risk_data.get("logistics_risk", "Medium"),
            "regulatory_risk": credit_data.get("regulatory_risk", "Medium"),
            "summary": summary,
            "source": "real-ksure",
            "ksure_api_connected": True,
            "ksure_api_message": _ksure_message_for_status(risk_data.get("data_status")),
            "riskIdx": risk_data.get("riskIdx"),
            "biztypNm": risk_data.get("biztypNm"),
            "biztypCd": risk_data.get("biztypCd"),
            "industry_match_type": risk_data.get("industry_match_type"),
            "industry_match_label": risk_data.get("industry_match_label"),
            "data_status": risk_data.get("data_status", "live"),
            "source_state": risk_data.get("source_state", risk_data.get("data_status", "live")),
            "is_stale": risk_data.get("is_stale", False),
            "fetched_at": risk_data.get("fetched_at"),
            "cache_age_seconds": risk_data.get("cache_age_seconds"),
            "cache_ttl_seconds": risk_data.get("cache_ttl_seconds"),
            "last_refresh_success_at": risk_data.get("last_refresh_success_at"),
            "fallback_reason": risk_data.get("fallback_reason"),
            "dataset_name": risk_data.get("dataset_name"),
            "dataset_sha256": risk_data.get("dataset_sha256"),
        }

    return {
        "country": country,
        "overall_risk": risk_data.get("overall_risk", "Medium"),
        "exchange_risk": risk_data.get("exchange_risk", "Medium"),
        "payment_risk": buyer_data.get("payment_risk", "Medium"),
        "logistics_risk": risk_data.get("logistics_risk", "Medium"),
        "regulatory_risk": credit_data.get("regulatory_risk", "Medium"),
        "summary": risk_data.get(
            "summary", "%s 시장의 실제 리스크 데이터 정규화 준비 중입니다." % country
        ),
        "source": "real-ksure",
        "ksure_api_connected": False,
        "ksure_api_message": "K-SURE Risk Index fallback to mock data",
    }


def _normalize_exchange_data_from_real_sources(
    country: str, exchange_data: Dict[str, Any]
) -> Dict[str, Any]:
    return {
        "country": country,
        "currency": exchange_data.get("currency", "N/A"),
        "exchange_rate": float(exchange_data.get("exchange_rate", 1.0)),
        "trend": exchange_data.get("trend", "unknown"),
        "volatility": exchange_data.get("volatility", "medium"),
        "source": "real-exim",
    }


def _map_risk_index_to_level(risk_index: Any) -> str:
    # 공공데이터포털 명세상 riskIdx 는 정수(1~5)지만, "RI2" 같은 문자열도 점수 산식
    # (score_engine.parse_risk_index)과 같은 규칙으로 읽어 위험 수준 표시와 점수가 어긋나지 않게 한다.
    # 이전에는 float("RI2") 가 실패해 위험등급과 무관하게 항상 "Medium" 이 됐다.

    value = parse_risk_index(risk_index)
    if value is None:
        return "Medium"

    if value <= 2:
        return "Low"
    if value <= 4:
        return "Medium"
    return "High"
