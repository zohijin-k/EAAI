"""STEP 11: K-SURE live/cached/mock 상태 전환 및 중복 호출 방지 테스트."""

import pytest

from services import public_data_service
from services.adapters import ksure_adapter as ka


FAKE_ITEMS = [
    {"ctryNm": "베트남", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI2"},
    {"ctryNm": "미국", "biztypNm": "식료품 제조업", "biztypCd": "10", "riskIdx": "RI3"},
]


@pytest.fixture
def real_mode(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("KSURE_API_KEY", "dummy-key")
    ka.reset_caches()
    yield
    ka.reset_caches()


def _install_pages(monkeypatch, fail_flag, counter):
    def fake_page(api_key, page_number):
        counter["calls"] += 1
        if fail_flag["fail"]:
            return {}
        if page_number == 1:
            return {
                "response": {
                    "header": {"resultCode": "00"},
                    "body": {"items": {"item": FAKE_ITEMS}, "totalCount": len(FAKE_ITEMS)},
                }
            }
        return {}

    monkeypatch.setattr(ka, "_fetch_ksure_page", fake_page)


def test_live_status_on_success(real_mode, monkeypatch):
    counter = {"calls": 0}
    _install_pages(monkeypatch, {"fail": False}, counter)
    result = public_data_service.get_country_risk_data(
        "Vietnam", industry="food", product="kimchi"
    )
    assert result["data_status"] == "live"
    assert result["ksure_api_connected"] is True
    assert result["cache_age_seconds"] == 0


def test_cached_status_when_api_fails_with_recent_success(real_mode, monkeypatch):
    counter = {"calls": 0}
    fail = {"fail": False}
    _install_pages(monkeypatch, fail, counter)

    # 1) 최초 성공 -> 최근 성공 캐시 생성
    public_data_service.get_country_risk_data("Vietnam", industry="food", product="kimchi")

    # 2) 10분 TTL 캐시 만료 + API 실패 -> 최근 성공 캐시(cached) 사용
    ka._dataset_cache["items"] = None
    ka._dataset_cache["fetched_at"] = 0.0
    fail["fail"] = True
    result = public_data_service.get_country_risk_data(
        "Vietnam", industry="food", product="kimchi"
    )
    assert result["data_status"] == "cached"
    assert result["ksure_api_connected"] is True
    assert result["ksure_api_message"] == "K-SURE Risk Index served from recent cache"


def test_mock_status_when_no_recent_success(real_mode, monkeypatch):
    counter = {"calls": 0}
    _install_pages(monkeypatch, {"fail": True}, counter)
    ka.reset_caches()
    result = public_data_service.get_country_risk_data(
        "Vietnam", industry="food", product="kimchi"
    )
    assert result["data_status"] == "mock"
    assert result["ksure_api_connected"] is False
    assert result["ksure_api_message"] == "K-SURE Risk Index fallback to mock data"


def test_single_external_fetch_per_request(real_mode, monkeypatch):
    counter = {"calls": 0}
    _install_pages(monkeypatch, {"fail": False}, counter)
    # 여러 국가를 조회해도 dataset은 1회만 fetch (page1 성공 + page2 빈응답 = 최대 2콜)
    public_data_service.get_country_risk_data("Vietnam", industry="food", product="kimchi")
    public_data_service.get_country_risk_data("United States", industry="food", product="kimchi")
    # page1 + page2(빈) = 2. 두 번째 국가는 TTL 캐시 hit -> 추가 호출 없음
    assert counter["calls"] <= 2


def test_cache_hit_zero_external_calls(real_mode, monkeypatch):
    counter = {"calls": 0}
    _install_pages(monkeypatch, {"fail": False}, counter)
    public_data_service.get_country_risk_data("Vietnam", industry="food", product="kimchi")
    calls_after_first = counter["calls"]
    # 동일 요청 내 두 번째 국가 -> 캐시 hit -> 외부 호출 0회 증가
    public_data_service.get_country_risk_data("United States", industry="food", product="kimchi")
    assert counter["calls"] == calls_after_first
