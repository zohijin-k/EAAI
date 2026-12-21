import os
from typing import Any, Dict, List, Optional


def product_db_api_key() -> str:
    """상품DB 별도 키가 없으면 공통 KOTRA 키를 사용한다."""
    return os.getenv("KOTRA_PRODUCT_DB_API_KEY", "").strip() or os.getenv("KOTRA_API_KEY", "").strip()


def fetch_country_info(
    product: str, industry: str, target_country: Optional[str] = None
) -> List[Dict[str, Any]]:
    return []


def fetch_market_news(
    product: str, industry: str, country: Optional[str] = None
) -> List[Dict[str, Any]]:
    return []


def fetch_product_db(product: str, industry: str) -> List[Dict[str, Any]]:
    return []


def fetch_import_regulations(
    product: str, industry: str, country: str
) -> Dict[str, Any]:
    return {}


def fetch_certifications(product: str, industry: str, country: str) -> Dict[str, Any]:
    return {}
