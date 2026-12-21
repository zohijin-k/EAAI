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
