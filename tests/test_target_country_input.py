"""목표 국가·품목 입력: 한글과 영문이 같은 결과를 내고, 고른 국가는 순위 밖이어도 결과에 남는다."""

import pytest
from fastapi.testclient import TestClient

import main
from services.input_terms import canonical_country

BASE = {"region": "Jeonbuk", "industry": "food", "product": "kimchi",
        "company_size": "small", "export_experience": "none"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    return TestClient(main.app)


def analyze(client, **overrides):
    return client.post("/api/analyze-export", json={**BASE, **overrides})


def scores(response):
    assert response.status_code == 200, response.text
    return [(c["country"], c["score"]) for c in response.json()["country_scores"]]


@pytest.mark.parametrize("written, expected", [
    ("일본", "Japan"), (" japan ", "Japan"), ("미국", "United States"), ("US", "United States"),
    ("uae", "United Arab Emirates"), ("아랍에미리트 연합", "United Arab Emirates"),
    ("인도", "India"), ("Peru", "Peru"), ("   ", None), (None, None),
])
def test_country_aliases(written, expected):
    assert canonical_country(written) == expected


@pytest.mark.parametrize("written", ["일본", "japan", "JAPAN"])
def test_same_country_gives_same_result(client, written):
    assert scores(analyze(client, target_country=written)) == scores(analyze(client, target_country="Japan"))


def test_korean_product_scores_like_english(client):
    assert scores(analyze(client, industry="식품", product="김치")) == scores(analyze(client))


@pytest.mark.parametrize("target", ["United States", "Vietnam", "Japan", "Germany", "France"])
def test_chosen_country_is_always_returned_once(client, target):
    body = analyze(client, target_country=target).json()
    countries = [c["country"] for c in body["country_scores"]]
    assert countries.count(target) == 1
    assert [c["country"] for c in body["country_scores"] if c["preferred"]] == [target]
    # 순위는 점수로만 정한다: 고른 국가라고 1위로 올리지 않는다
    values = [c["score"] for c in body["country_scores"]]
    assert values == sorted(values, reverse=True)
    assert body["recommended_country"] == countries[0]


def test_without_target_returns_top_three(client):
    assert len(scores(analyze(client))) == 3
    assert scores(analyze(client, target_country="  ")) == scores(analyze(client))


@pytest.mark.parametrize("field", ["region", "industry", "product"])
def test_blank_and_oversized_text_is_rejected(client, field):
    assert analyze(client, **{field: "   "}).status_code == 422
    assert analyze(client, **{field: "a" * 201}).status_code == 422
