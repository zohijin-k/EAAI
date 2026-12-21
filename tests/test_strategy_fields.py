"""Frozen local generations should be checkable on CI without Ollama or API keys."""
import json
from collections import Counter
from pathlib import Path

import pytest

from scripts.eval_strategy_fields import inputs, replay


def test_complete_offline_replay(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "false")
    data = json.loads((Path(__file__).parents[1] / "artifacts/strategy-fields-30.json").read_text())
    assert len(list(inputs())) == 30
    assert list(Counter(row["evidence"]["company_profile"]["industry"]
                        for row in data["cases"]).values()) == [6] * 5
    result = replay(data)
    assert result["remaining"] == {}
    assert result["baseline_violations"] == {}
    # Label from direct reading of the generated pricing sentences, independent of the checker.
    flagged = [item["case"] for item in result["changed"]
               if "market_entry_strategy.pricing_strategy" in item["fields"]]
    assert flagged == [i for i in range(1, 31) if i not in {10, 13, 14, 17, 25}]
    with pytest.raises(ValueError, match="Incomplete"):
        replay({"cases": data["cases"][:-1]})
    data["cases"][0]["evidence"]["country_scores"][0]["export_suitability_score"] += 1
    with pytest.raises(ValueError, match="Fixture drift"):
        replay(data)
