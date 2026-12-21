"""위험지수·추천 점수 산정의 재현성 검증 (LLM 을 거치지 않는 결정적 부분).

- 산식: 정수 연산 + half-even 반올림이 독립 참조 구현(Fraction)과 항상 같은가
- 같은 입력 반복, 다른 프로세스·다른 해시 시드에서 결과가 바이트 단위로 같은가
- 골든 값: 데모 입력의 점수가 의도치 않게 바뀌면 실패
"""

import json
import os
import random
import subprocess
import sys
from fractions import Fraction

import pytest

from schemas import AnalyzeExportRequest
from services.score_engine import (
    RISK_INDEX_SCORES,
    WEIGHT_PERCENT,
    WEIGHTS,
    resolve_risk_score,
    weighted_score,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = {"region": "Jeonbuk", "industry": "food", "product": "kimchi",
        "company_size": "small", "export_experience": "none", "target_country": "United States"}


def _reference(components):
    """독립 참조 구현: 유리수로 정확히 계산한 뒤 half-even."""
    exact = sum(Fraction(components[k]) * Fraction(w, 100) for k, w in WEIGHT_PERCENT.items())
    floor = exact.numerator // exact.denominator
    frac = exact - floor
    if frac > Fraction(1, 2) or (frac == Fraction(1, 2) and floor % 2 == 1):
        return floor + 1
    return floor


def _components(rng):
    return {
        "market_size": rng.randint(0, 100), "growth_potential": rng.randint(0, 100),
        "export_fit": rng.randint(0, 100), "competition_score": rng.randint(0, 100),
        "risk_score": rng.choice(list(RISK_INDEX_SCORES.values())),
        "company_readiness": rng.randint(35, 100),
    }


def test_weights_sum_to_one_hundred_percent():
    assert sum(WEIGHT_PERCENT.values()) == 100
    assert WEIGHTS["export_fit"] == 0.25  # 기존 소수 표기 호환


def test_weighted_score_matches_exact_reference():
    rng = random.Random(20261213)
    for _ in range(20000):
        c = _components(rng)
        assert weighted_score(c) == _reference(c), c


def test_half_boundary_is_explicit_not_float_luck():
    # 참값 56.50: v1(float)은 57, 정확한 half-even 은 56 (scripts/rounding_audit.py 로 찾은 사례)
    c = {"market_size": 54, "growth_potential": 77, "export_fit": 45,
         "competition_score": 72, "risk_score": 40, "company_readiness": 77}
    v1 = int(round(sum(c[k] * WEIGHTS[k] for k in WEIGHT_PERCENT)))
    assert v1 == 57
    assert weighted_score(c) == 56 == _reference(c)
    # 경계 양쪽
    assert weighted_score({k: 0 for k in WEIGHT_PERCENT}) == 0
    assert weighted_score({k: 100 for k in WEIGHT_PERCENT}) == 100


def test_risk_index_mapping_is_total_and_monotonic():
    scores = [resolve_risk_score({"riskIdx": "RI%d" % i, "ksure_api_connected": True})[0] for i in range(1, 6)]
    assert scores == sorted(scores, reverse=True) == [100, 85, 65, 40, 20]
    # 연결되지 않은 데이터는 riskIdx 가 있어도 실데이터로 취급하지 않는다
    assert resolve_risk_score({"riskIdx": "RI1", "ksure_api_connected": False})[2] is False


@pytest.fixture
def mock_env(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("AI_MODE", "mock")


def _deterministic_part(result):
    return {k: result[k] for k in ("recommended_country", "country_scores", "required_certifications",
                                   "risk_summary", "strategy", "roadmap", "executive_summary")}


def test_same_input_same_output_in_process(mock_env):
    import main
    runs = [_deterministic_part(main._run_pipeline(AnalyzeExportRequest(**DEMO)).model_dump())
            for _ in range(20)]
    assert all(r == runs[0] for r in runs)


def test_golden_demo_scores(mock_env):
    import main
    result = main._run_pipeline(AnalyzeExportRequest(**DEMO)).model_dump()
    got = [(c["country"], c["export_suitability_score"], c["risk_index"]) for c in result["country_scores"]]
    # 값이 바뀌어야 하는 변경이라면 이 기대값과 SCORE_ENGINE_VERSION 을 함께 갱신한다.
    # 마지막 United States 는 상위 3개 밖이지만 사용자가 고른 국가라 함께 내려온다(산식은 그대로).
    assert got == [("Vietnam", 75, "RI3"), ("United Arab Emirates", 72, "RI3"), ("Japan", 72, "RI2"),
                   ("United States", 65, "RI4")]
    assert result["recommended_country"] == "Vietnam"
    assert result["provenance"]["score_engine_version"] == "2"


def test_identical_across_processes_and_hash_seeds(tmp_path):
    outputs = []
    for seed in ("1", "4242"):
        out = tmp_path / ("grid_%s.json" % seed)
        env = dict(os.environ, PYTHONHASHSEED=seed)
        env.pop("KSURE_API_KEY", None)
        env.pop("OPENAI_API_KEY", None)
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "score_grid_snapshot.py"),
                        "--out", str(out)], check=True, env=env, cwd=ROOT, timeout=120)
        outputs.append(out.read_bytes())
    assert outputs[0] == outputs[1]
    assert len(json.loads(outputs[0])) == 420
