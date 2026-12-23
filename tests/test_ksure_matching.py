"""업종 일치와 국가 대표값의 경계를 네트워크 없이 확인한다."""

from services.adapters.ksure import matching


def test_matching_priority_is_independent_of_input_order():
    target = {"biztypNm": "식료품 제조업", "biztypCd": "10"}
    partial = {"biztypNm": "식료품"}
    by_code = {"biztypNm": "다른 명칭", "biztypCd": "10"}
    exact = {"biztypNm": "식료품 제조업"}
    select = matching._select_item_for_industry
    assert select([partial, by_code, exact], target) == (exact, "exact_name")
    assert select([partial, by_code], target) == (by_code, "code")
    assert select([partial], target) == (partial, "partial")


def test_tied_country_representative_preserves_first_seen_value():
    first, second = {"riskIdx": "RI3"}, {"riskIdx": "RI1"}
    item, kind = matching._select_item_for_industry([first, second], None)
    assert item == first
    assert kind == "representative"
    assert matching.industry_match_label(kind, "식료품 제조업") == "업종 미일치 · 국가 대표 위험지수"


def test_explicit_industry_wins_when_product_mentions_another_sector():
    from services.adapters.ksure_adapter import _build_meta, fetch_country_risk

    meta = _build_meta(1, "live", 1, False, None)
    rows = [
        {"ctryNm": "미국", "biztypCd": "10", "riskIdx": "RI1"},
        {"ctryNm": "미국", "biztypCd": "29", "riskIdx": "RI4"},
        {"ctryNm": "미국", "biztypCd": "26", "riskIdx": "RI3"},
    ]
    for industry, product, code, risk in [
        ("기계", "식품 포장기계", "29", "RI4"),
        ("Electronics", "semiconductor inspection equipment", "26", "RI3"),
        ("전자", "반도체 검사 장비", "26", "RI3"),
    ]:
        result = fetch_country_risk("United States", industry, product, dataset_reader=lambda: (rows, meta))
        assert (result["industry_code"], result["risk_index"]) == (code, risk)


def test_product_is_used_only_when_industry_cannot_be_resolved():
    for industry in ("", "기타"):
        assert matching.resolve_industry_target(industry, "김치")["biztypCd"] == "10"
    assert matching.resolve_industry_target("기타", "기타") is None
