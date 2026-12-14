"""Score Engine 단위 테스트."""

from services.score_engine import (
    calculate_country_scores,
    parse_risk_index,
    resolve_risk_score,
)


def _make_risk(country, overall_risk="Medium", risk_idx=None, connected=False):
    return {
        "country": country,
        "overall_risk": overall_risk,
        "riskIdx": risk_idx,
        "ksure_api_connected": connected,
    }


def _make_regulation(country):
    return {country: {"required_certifications": ["HACCP", "Labeling Review"]}}


def test_parse_risk_index_handles_ri_prefix_and_numbers():
    assert parse_risk_index("RI2") == 2
    assert parse_risk_index("2") == 2
    assert parse_risk_index(2) == 2
    assert parse_risk_index("RI9") is None
    assert parse_risk_index(None) is None


def test_ri1_scores_higher_than_ri5():
    score_ri1, grade_ri1, real_ri1 = resolve_risk_score(
        _make_risk("A", risk_idx="RI1", connected=True)
    )
    score_ri5, grade_ri5, real_ri5 = resolve_risk_score(
        _make_risk("B", risk_idx="RI5", connected=True)
    )
    assert score_ri1 == 100
    assert score_ri5 == 20
    assert score_ri1 > score_ri5
    assert grade_ri1 == "RI1"
    assert grade_ri5 == "RI5"
    assert real_ri1 is True and real_ri5 is True


def test_mock_fallback_used_when_not_connected():
    # riskIdx가 있어도 connected=False면 mock overall_risk 기반으로 계산한다.
    score, grade, is_real = resolve_risk_score(
        _make_risk("A", overall_risk="Low", risk_idx="RI1", connected=False)
    )
    assert is_real is False
    assert grade == "RI2"  # Low -> RI2
    assert score == 85


def test_competition_score_is_inverted():
    company = {"company_readiness_score": 60}
    low_comp = {
        "country": "LowComp",
        "market_size": 70,
        "growth_potential": 70,
        "export_fit": 70,
        "competition_intensity": 10,
        "summary": "s",
    }
    high_comp = dict(low_comp, country="HighComp", competition_intensity=90)

    regulations = {}
    regulations.update(_make_regulation("LowComp"))
    regulations.update(_make_regulation("HighComp"))
    risks = [_make_risk("LowComp"), _make_risk("HighComp")]

    scored = calculate_country_scores(
        candidate_countries=[low_comp, high_comp],
        company_profile=company,
        risk_analysis=risks,
        regulation_analysis=regulations,
    )
    by_country = {c["country"]: c for c in scored}
    assert by_country["LowComp"]["competition_score"] == 90
    assert by_country["HighComp"]["competition_score"] == 10
    # 경쟁도가 낮은 국가가 더 높은 점수를 받아야 한다.
    assert (
        by_country["LowComp"]["export_suitability_score"]
        > by_country["HighComp"]["export_suitability_score"]
    )


def test_country_score_exposes_ksure_evidence_fields():
    company = {"company_readiness_score": 60}
    country = {
        "country": "Vietnam",
        "market_size": 82,
        "growth_potential": 88,
        "export_fit": 85,
        "competition_intensity": 54,
        "summary": "s",
    }
    risk = {
        "country": "Vietnam",
        "overall_risk": "Low",
        "riskIdx": "RI2",
        "ksure_api_connected": True,
        "biztypNm": "식료품 제조업",
    }
    scored = calculate_country_scores(
        candidate_countries=[country],
        company_profile=company,
        risk_analysis=[risk],
        regulation_analysis=_make_regulation("Vietnam"),
    )
    top = scored[0]
    assert top["risk_index"] == "RI2"
    assert top["risk_score"] == 85
    assert top["matched_industry"] == "식료품 제조업"
    assert top["data_source"] == "K-SURE"
    # score_reason에 업종/위험등급/위험점수 근거가 포함되어야 한다.
    assert "식료품 제조업" in top["score_reason"]
    assert "RI2" in top["score_reason"]


def test_country_scores_sorted_descending():
    company = {"company_readiness_score": 60}
    countries = [
        {
            "country": "US",
            "market_size": 96,
            "growth_potential": 78,
            "export_fit": 60,
            "competition_intensity": 82,
            "summary": "s",
        },
        {
            "country": "Vietnam",
            "market_size": 82,
            "growth_potential": 88,
            "export_fit": 85,
            "competition_intensity": 54,
            "summary": "s",
        },
        {
            "country": "UAE",
            "market_size": 73,
            "growth_potential": 81,
            "export_fit": 72,
            "competition_intensity": 48,
            "summary": "s",
        },
    ]
    regulations = {}
    risks = []
    for c in countries:
        regulations.update(_make_regulation(c["country"]))
        risks.append(_make_risk(c["country"], risk_idx="RI2", connected=True))

    scored = calculate_country_scores(
        candidate_countries=countries,
        company_profile=company,
        risk_analysis=risks,
        regulation_analysis=regulations,
    )
    values = [c["export_suitability_score"] for c in scored]
    assert values == sorted(values, reverse=True)
    # Vietnam이 export_fit/성장성에서 앞서므로 최고점이어야 한다.
    assert scored[0]["country"] == "Vietnam"


def test_risk_level_label_follows_risk_index_in_both_formats():
    # 공공데이터포털 명세의 riskIdx 는 정수, 기존 테스트·모의 서버는 "RI2" 문자열을 쓴다.
    # 두 형식 모두 같은 위험 수준으로 읽혀야 화면의 위험 수준과 점수가 어긋나지 않는다.
    from services.public_data_service import _map_risk_index_to_level

    for raw, level in [(1, "Low"), ("RI2", "Low"), (3, "Medium"), ("RI4", "Medium"),
                       (5, "High"), ("ri5", "High"), ("2", "Low")]:
        assert _map_risk_index_to_level(raw) == level, raw
    for raw in (None, "", "RI9", "abc", 0):
        assert _map_risk_index_to_level(raw) == "Medium", raw
