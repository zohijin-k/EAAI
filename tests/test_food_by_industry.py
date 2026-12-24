"""식품 여부는 신고한 업종으로 정하고, 업종을 해석할 수 없을 때만 품목으로 추정한다."""

import pytest

from agents.company_agent import analyze_company
from schemas import AnalyzeExportRequest
from services.input_terms import is_food_related
from services.public_data_service import _get_mock_country_market_data, _get_mock_single_regulation_data


@pytest.mark.parametrize("industry, product, expected", [
    ("기계", "식품 포장기계", False),
    ("Machinery", "food packaging machine", False),
    ("전자", "김치냉장고", False),
    ("식품", "김치", True),
    ("식품", "포장기계", True),
    ("음료", "수정과", True),
    ("Agriculture", "strawberry", True),
    ("", "김치", True),
    ("기타", "라면 스낵", True),
    ("제조업", "frozen dumpling", True),
    ("기타", "의자", False),
])
def test_declared_industry_decides_food(industry, product, expected):
    assert is_food_related(industry, product) is expected


def test_food_packaging_machine_is_not_penalised_as_food():
    readiness = [analyze_company(AnalyzeExportRequest(
        industry="기계", product=product, region="전북", company_size="small",
        export_experience="none", target_country="United States",
    ))["company_readiness_score"] for product in ("식품 포장기계", "포장기계")]
    assert readiness[0] == readiness[1]


@pytest.mark.parametrize("industry, product, plain", [
    ("기계", "식품 포장기계", "포장기계"),
    ("기계", "화장품 충전기계", "충전기계"),
])
def test_machine_named_after_its_use_gets_the_same_values_as_a_plain_machine(industry, product, plain):
    numbers = [
        [{k: v for k, v in row.items() if isinstance(v, int)} for row in _get_mock_country_market_data(industry, name)]
        for name in (product, plain)
    ]
    assert numbers[0] == numbers[1]
    for country in ("United States", "Vietnam", "Japan", "United Arab Emirates"):
        rules = [_get_mock_single_regulation_data(country, name, industry)["required_certifications"]
                 for name in (product, plain)]
        assert rules[0] == rules[1]
        assert "HACCP" not in rules[0]


def test_food_company_still_gets_food_certification():
    rules = _get_mock_single_regulation_data("United States", "김치", "식품")["required_certifications"]
    assert "HACCP" in rules
