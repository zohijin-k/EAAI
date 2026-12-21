"""analyze-export 파이프라인 통합 테스트 (HTTP 없이 에이전트 직접 호출)."""

import os

import pytest

from agents.company_agent import analyze_company
from agents.market_agent import recommend_markets
from agents.regulation_agent import analyze_regulations
from agents.risk_agent import analyze_risks
from agents.strategy_agent import generate_strategy
from schemas import AnalyzeExportRequest
from services import public_data_service
from services.score_engine import calculate_country_scores, select_report_countries


SAMPLE_REQUEST = {
    "region": "Jeonbuk",
    "industry": "food",
    "product": "kimchi",
    "company_size": "small",
    "export_experience": "none",
    "target_country": "United States",
}


def _run_pipeline(payload_dict):
    payload = AnalyzeExportRequest(**payload_dict)
    company_profile = analyze_company(payload)
    candidates = recommend_markets(company_profile, payload)
    risk_analysis = analyze_risks(candidates, payload)
    regulation_analysis = analyze_regulations(candidates, payload)
    scored = calculate_country_scores(
        candidate_countries=candidates,
        company_profile=company_profile,
        risk_analysis=risk_analysis,
        regulation_analysis=regulation_analysis,
    )
    scored = select_report_countries(scored)
    strategy = generate_strategy(
        company_profile=company_profile,
        payload=payload,
        candidate_countries=scored,
        risk_analysis=risk_analysis,
        regulation_analysis=regulation_analysis,
    )
    return scored, strategy


@pytest.fixture
def mock_mode(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")


def test_recommended_country_is_top_score(mock_mode):
    scored, strategy = _run_pipeline(SAMPLE_REQUEST)
    top_country = max(scored, key=lambda c: c["export_suitability_score"])
    assert strategy["recommended_country"] == top_country["country"]


def test_country_scores_sorted_descending(mock_mode):
    scored, _ = _run_pipeline(SAMPLE_REQUEST)
    values = [c["export_suitability_score"] for c in scored]
    assert values == sorted(values, reverse=True)


def test_strategy_and_roadmap_use_recommended_country(mock_mode):
    _, strategy = _run_pipeline(SAMPLE_REQUEST)
    recommended = strategy["recommended_country"]
    # 시장진입 전략과 3단계 로드맵 산출물이 추천 국가를 기준으로 생성되어야 한다.
    assert recommended in strategy["strategy"]["market_entry"]
    roadmap_text = " ".join(step["expected_output"] for step in strategy["roadmap"])
    assert recommended in roadmap_text
    # trace에도 최종 선택 국가가 명시되어야 한다.
    assert any(
        "Recommended country selected by final score" in line and recommended in line
        for line in strategy["agent_trace"]
    )


def test_data_sources_present_and_ksure_first(mock_mode):
    _, strategy = _run_pipeline(SAMPLE_REQUEST)
    data_sources = strategy["data_sources"]
    assert len(data_sources) >= 1
    assert data_sources[0]["name"] == "K-SURE Risk Index"
    # STEP 11: data_status 필드가 존재해야 한다.
    assert data_sources[0]["data_status"] in ("live", "cached", "mock")


def test_demo_preset_is_valid_request():
    # 발표용 데모 preset이 요청 스키마를 통과해야 한다.
    payload = AnalyzeExportRequest(**SAMPLE_REQUEST)
    assert payload.product == "kimchi"
    assert payload.company_size == "small"


def test_response_schema_fields_retained(mock_mode):
    # 기존 응답 필드가 삭제되지 않았는지 확인한다.
    from schemas import AnalyzeExportResponse

    scored, strategy = _run_pipeline(SAMPLE_REQUEST)
    response = AnalyzeExportResponse(
        recommended_country=strategy["recommended_country"],
        country_scores=scored,
        required_certifications=strategy["required_certifications"],
        risk_summary=strategy["risk_summary"],
        strategy=strategy["strategy"],
        roadmap=strategy["roadmap"],
        executive_summary=strategy["executive_summary"],
        agent_trace=strategy["agent_trace"],
        data_sources=strategy["data_sources"],
    )
    for field in [
        "recommended_country",
        "country_scores",
        "required_certifications",
        "risk_summary",
        "strategy",
        "roadmap",
        "executive_summary",
        "agent_trace",
    ]:
        assert field in AnalyzeExportResponse.model_fields
    # CountryScore가 기존 + 신규 선택 필드를 모두 포함하는지
    cs = response.country_scores[0]
    assert cs.export_suitability_score == cs.score
    assert hasattr(cs, "risk_index")
    assert hasattr(cs, "data_source")


def test_ksure_failure_falls_back_to_mock(monkeypatch):
    # real 모드에서 K-SURE 어댑터가 빈 응답을 줘도 mock으로 안전하게 폴백해야 한다.
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setattr(
        public_data_service, "fetch_country_risk", lambda *a, **k: {}
    )
    monkeypatch.setattr(public_data_service, "fetch_credit_rating", lambda *a, **k: {})
    monkeypatch.setattr(public_data_service, "fetch_buyer_risk", lambda *a, **k: {})

    result = public_data_service.get_country_risk_data(
        "Vietnam", industry="food", product="kimchi"
    )
    assert result["ksure_api_connected"] is False
    assert result["ksure_api_message"] == "K-SURE Risk Index fallback to mock data"
    assert result["overall_risk"]  # mock 데이터가 채워져야 함
