"""산식 v3의 후보 누락, 적합성 상한, 보고서 범위를 검증한다."""
import pytest

import main
from services.adapters import ksure_adapter as ka

BASE = dict(region="전북", industry="식품", product="김치",
            company_size="small", export_experience="none")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "false")


def report(**kwargs):
    return main._run_pipeline(main.AnalyzeExportRequest(**{**BASE, **kwargs})).model_dump()


def test_late_candidate_can_win_after_risk_lookup(monkeypatch):
    # 독일을 목표로 하면 일본은 1차 정렬 5위다. v2에서는 위험도를 조회하기 전에 빠졌다.
    req = main.AnalyzeExportRequest(**BASE, target_country="독일")
    assert main.recommend_markets(main.analyze_company(req), req)[4]["country"] == "Japan"
    rows = [dict(ctryNm=kr, biztypNm="식료품 제조업", biztypCd="10",
                 riskIdx="RI1" if name == "Japan" else "RI5")
            for name, kr in ka.COUNTRY_NAME_MAP.items()]
    calls = []

    def snapshot():
        calls.append(True)
        return rows, ka._build_meta(123456, "live", 123455, False, None)

    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setattr(ka, "get_dataset", snapshot)
    result = main._run_pipeline(req)
    assert result.recommended_country == "Japan"
    assert result.country_scores[0].risk_index == "RI1"
    assert len(calls) == 1


@pytest.mark.parametrize("target", [None, "Germany", "Canada"])
def test_shortlist_does_not_change_untargeted_scores_or_leak_into_ai(monkeypatch, target):
    reference = report()["provenance"]["candidate_ranking"]
    seen = []

    def check_context(fn):
        def checked(**kwargs):
            countries = [row["country"] for row in kwargs["candidate_countries"]]
            assert [row["country"] for row in kwargs["risk_analysis"]] == countries
            assert list(kwargs["regulation_analysis"]) == countries
            assert all("fit_components" not in row for row in kwargs["candidate_countries"])
            seen.append(countries)
            return fn(**kwargs)
        return checked

    monkeypatch.setattr(main, "generate_strategy", check_context(main.generate_strategy))
    monkeypatch.setattr(main, "review_strategy", check_context(main.review_strategy))
    response = report(target_country=target)
    ranking = response["provenance"]["candidate_ranking"]
    assert len(ranking) == (6 if target == "Canada" else 5)
    by_name = {r["country"]: r for r in ranking}
    for row in reference:
        if row["country"] != target:
            assert by_name[row["country"]] == row
    names = [r["country"] for r in response["country_scores"]]
    assert names == ["Vietnam", "United Arab Emirates", "Japan"] + ([target] if target else [])
    assert seen == [names, names]
    assert [r["country"] for r in response["risk_summary"]] == names


@pytest.mark.parametrize("experience", ["intermediate", "advanced"])
def test_distribution_counts_once_and_separates_markets(experience):
    ranking = report(export_experience=experience, industry="섬유", product="의류")["provenance"]["candidate_ranking"]
    fits = {r["country"]: r["export_fit"] for r in ranking}
    # 성숙도 70과 94를 40점 만점으로 환산한다. 준비도에 따른 추가 가산은 없다.
    assert fits["Vietnam"] == 45 + 8 + 28
    assert fits["United States"] == 45 + 8 + 37
    assert len(set(fits.values())) >= 3


def test_preference_bonus_is_capped_and_traceable():
    ranking = report(company_size="large", export_experience="advanced",
                     target_country="미국")["provenance"]["candidate_ranking"]
    us = next(r for r in ranking if r["country"] == "United States")
    assert us["fit_components"]["target"] == 10
    assert us["fit_components"]["cap_adjustment"] == -19
    assert sum(us["fit_components"].values()) == us["export_fit"] == 100


def test_sauce_receives_same_food_adjustment_in_both_languages():
    def scores(product):
        body = report(industry="consumer", product=product)
        return body["provenance"]["company_readiness"], body["provenance"]["candidate_ranking"]

    assert scores("sauce") == scores("소스")
