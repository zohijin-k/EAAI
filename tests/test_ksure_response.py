"""실제 키 없이 신규·기존 응답 형식과 대기 시간 해석을 대조한다."""

from services.adapters.ksure import response


def test_wrapped_and_legacy_responses_agree():
    row = {"ctryNm": "미국", "riskIdx": "RI2"}
    for items in (row, [row]):
        data = {"header": {"resultCode": "00"}, "body": {"items": {"item": items}, "totalCount": "1"}}
        for payload in (data, {"response": data}):
            assert response._is_success_response(payload)
            assert response._total_count(payload) == 1
            assert response._extract_items(payload) == [row]


def test_invalid_retry_headers_fall_back_to_default_cooldown():
    for value in (None, "", "invalid", "1e999"):
        assert response._parse_retry_after(value) is None
    assert response._parse_retry_after("30") == 30
