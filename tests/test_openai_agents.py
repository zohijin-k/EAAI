"""OpenRouter/OpenAI-SDK, Strategy fallback, Reviewer, and readiness tests."""

from types import SimpleNamespace

from fastapi.testclient import TestClient

import main
from agents import reviewer_agent
from services import openai_service


def _fake_response(content):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


class _FakeCompletions:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def _client(completions):
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_ai_mode_mock_never_initializes_client(monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.setattr(openai_service, "_get_client", lambda _key: (_ for _ in ()).throw(AssertionError()))
    out = openai_service.run_ai_json_task("system", {"x": 1}, "test", lambda: {"ok": "mock"})
    assert out == {"data": {"ok": "mock"}, "source": "mock", "model": "openai/gpt-4o-mini", "fallback_reason": None}


def test_real_without_key_falls_back(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    out = openai_service.run_ai_json_task("system", {}, "test", lambda: {"ok": True})
    assert out["source"] == "fallback"
    assert out["fallback_reason"] == "missing_api_key"


def test_openrouter_success_uses_structured_outputs(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    completions = _FakeCompletions(_fake_response('{"ok":true}'))
    monkeypatch.setattr(openai_service, "_get_client", lambda _key: _client(completions))
    out = openai_service.run_ai_json_task("system", {"x": 1}, "strategy", lambda: {})
    assert out["data"] == {"ok": True}
    assert out["source"] == "openrouter"
    assert completions.kwargs["response_format"]["type"] == "json_schema"
    assert completions.kwargs["response_format"]["json_schema"]["strict"] is True
    assert completions.kwargs["temperature"] <= 0.3
    assert completions.kwargs["extra_body"]["provider"]["require_parameters"] is True


def test_openai_sdk_client_targets_openrouter(monkeypatch):
    import openai

    captured = {}

    def fake_openai(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(openai, "OpenAI", fake_openai)
    openai_service._create_openai_client("test-key", 12.0)
    assert captured["base_url"] == "https://openrouter.ai/api/v1"
    assert captured["api_key"] == "test-key"
    assert captured["timeout"] == 12.0


def test_openrouter_list_content_is_normalized(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    response = _fake_response([{"type": "text", "text": '{"ok":true}'}])
    completions = _FakeCompletions(response)
    monkeypatch.setattr(openai_service, "_get_client", lambda _key: _client(completions))
    out = openai_service.run_ai_json_task("system", {}, "test", lambda: {})
    assert out["data"] == {"ok": True}
    assert out["source"] == "openrouter"


def test_openrouter_timeout_falls_back(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    completions = _FakeCompletions(error=TimeoutError("secret details"))
    monkeypatch.setattr(openai_service, "_get_client", lambda _key: _client(completions))
    out = openai_service.run_ai_json_task("system", {}, "test", lambda: {"safe": True})
    assert out["data"] == {"safe": True}
    assert out["fallback_reason"] == "openrouter_timeouterror"
    assert "secret" not in out["fallback_reason"]


def test_openrouter_exception_and_invalid_json_fall_back(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    for completions, reason in [
        (_FakeCompletions(error=RuntimeError("boom")), "openrouter_runtimeerror"),
        (_FakeCompletions(_fake_response("not-json")), "invalid_json_response"),
    ]:
        monkeypatch.setattr(openai_service, "_get_client", lambda _key, c=completions: _client(c))
        out = openai_service.run_ai_json_task("system", {}, "test", lambda: {"fallback": True})
        assert out["data"] == {"fallback": True}
        assert out["fallback_reason"] == reason


def _strategy_result():
    ai = {
        "executive_summary": "원본 요약",
        "market_entry_strategy": {
            "market_entry": "Vietnam 시장 진입",
            "positioning": "품질 중심",
            "channel_strategy": "수입사",
            "pricing_strategy": "테스트 가격",
        },
        "key_risks": ["결제 위험"], "mitigations": ["보험 검토"],
        "certification_actions": ["HACCP"],
        "phased_roadmap": [{"phase": "Phase 1", "action": "준비", "expected_output": "문서"}],
        "evidence_notes": ["mock"], "assumptions": [],
    }
    return {
        "recommended_country": "Vietnam", "required_certifications": ["HACCP"],
        "risk_summary": [], "strategy": ai["market_entry_strategy"],
        "roadmap": ai["phased_roadmap"], "executive_summary": "원본 요약",
        "agent_trace": ["Strategy Agent"], "data_sources": [],
        "notes": {"ai_strategy": ai, "ai": {"source": "mock"}},
    }


def _review(strategy):
    return reviewer_agent.review_strategy({}, [], [], {}, strategy)


def test_reviewer_approved_in_mock(monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    out = _review(_strategy_result())
    assert out["review"]["verdict"] == "approved"
    assert out["executive_summary"] == "원본 요약"


def test_reviewer_revised_applies_revision(monkeypatch):
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    revised = dict(_strategy_result()["notes"]["ai_strategy"])
    revised["executive_summary"] = "검토 후 요약"
    monkeypatch.setattr(reviewer_agent, "run_ai_json_task", lambda *a, **k: {
        "data": {"verdict": "revised", "issues": ["과장 표현"], "revised_strategy": revised, "review_summary": "수정"},
        "source": "openrouter", "model": "test", "fallback_reason": None,
    })
    out = _review(_strategy_result())
    assert out["review"]["verdict"] == "revised"
    assert out["executive_summary"] == "검토 후 요약"


def test_reviewer_failure_keeps_original(monkeypatch):
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    monkeypatch.setattr(reviewer_agent, "run_ai_json_task", lambda *a, **k: {
        "data": {"verdict": "approved", "issues": [], "revised_strategy": None, "review_summary": "fallback"},
        "source": "fallback", "model": "test", "fallback_reason": "openrouter_timeouterror",
    })
    out = _review(_strategy_result())
    assert out["executive_summary"] == "원본 요약"
    assert out["review"]["fallback_reason"] == "openrouter_timeouterror"


def test_reviewer_can_be_disabled(monkeypatch):
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "false")
    out = _review(_strategy_result())
    assert out["review"]["verdict"] == "skipped"
    assert out["executive_summary"] == "원본 요약"


def test_ready_ai_states(monkeypatch):
    monkeypatch.setenv("ENABLE_STARTUP_WARMUP", "false")
    with TestClient(main.app) as client:
        monkeypatch.setenv("AI_MODE", "mock")
        assert client.get("/api/ready").json()["ai"]["state"] == "mock"
        monkeypatch.setenv("AI_MODE", "real")
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        assert client.get("/api/ready").json()["ai"]["state"] == "unavailable"
        monkeypatch.setenv("OPENAI_API_KEY", "configured-not-exposed")
        body = client.get("/api/ready").json()
        assert body["ai"]["state"] == "configured"
        assert body["ai"]["provider"] == "openrouter"
        assert "configured-not-exposed" not in str(body)


def test_pipeline_response_keeps_schema_and_adds_metadata(monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    result = main._run_pipeline(main.AnalyzeExportRequest(
        region="Jeonbuk", industry="food", product="kimchi",
        company_size="small", export_experience="none", target_country="United States",
    )).model_dump()
    for key in ("recommended_country", "country_scores", "strategy", "roadmap", "executive_summary", "agent_trace"):
        assert key in result
    assert result["ai_metadata"]["source"] == "mock"
    assert result["review"]["verdict"] == "approved"
    assert any(item.startswith("Reviewer Agent:") for item in result["agent_trace"])
    assert any(item.startswith("Reviewer verdict:") for item in result["agent_trace"])
    assert any(item.startswith("Review Summary:") for item in result["agent_trace"])


def test_strategy_real_mode_missing_key_uses_fallback(monkeypatch):
    monkeypatch.setenv("AI_MODE", "real")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("PUBLIC_DATA_MODE", "mock")
    monkeypatch.setenv("ENABLE_REVIEWER_AGENT", "true")
    result = main._run_pipeline(main.AnalyzeExportRequest(
        region="Jeonbuk", industry="food", product="kimchi",
        company_size="small", export_experience="none", target_country="United States",
    )).model_dump()
    assert result["ai_metadata"]["source"] == "fallback"
    assert result["ai_metadata"]["fallback_reason"] == "missing_api_key"
    assert result["strategy"]["market_entry"]
    assert len(result["roadmap"]) == 5
