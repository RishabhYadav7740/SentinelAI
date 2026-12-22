import pytest
from ai import agents
from ai.workflow import investigate
from backend.config import DATA
from ml.predict import predict
import pandas as pd


def test_ml_predictions():
    frame = pd.read_csv(DATA / "transactions.csv")
    result = predict(frame)
    assert len(result) == len(frame)
    assert result.anomaly.dtype == bool
    assert 0 < result.anomaly.sum() < len(result)


def test_rag_expected_document():
    from ai.rag import search

    docs = search("GATEWAY_TIMEOUT payment gateway timeout", k=3)
    assert any(d["document"] == "gateway_timeout.txt" for d in docs)


def test_workflow_real_evidence():
    result = investigate("Why did payment failures increase on December 15?", allow_llm=False)
    assert [e["agent"] for e in result["events"]] == [
        "Evidence Agent",
        "Investigation Agent",
        "Verification Agent",
    ]
    assert result["result"]["verified"][0]["code"] == "GATEWAY_TIMEOUT"
    assert result["evidence"]["records"] > 0


def test_workflow_missing_evidence():
    result = investigate("Why did payment failures increase on January 1?", allow_llm=False)
    assert not result["result"]["verified"]


def test_verifier_rejects_fake_count():
    state = {
        "evidence": {"errors": {"GATEWAY_TIMEOUT": 3}, "log_errors": {"GATEWAY_TIMEOUT": 4}},
        "candidates": [{"code": "GATEWAY_TIMEOUT", "transaction_count": 100, "log_count": 4}],
        "documents": [],
        "allow_llm": False,
    }
    assert not agents.verification_agent(state)["result"]["verified"]


def test_missing_gemini_key(monkeypatch):
    from ai import llm

    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert not llm.configured()
    with pytest.raises(ValueError):
        llm.model()


def test_mock_llm_summary(monkeypatch):
    class Mock:
        def with_structured_output(self, schema):
            return self

        def invoke(self, prompt):
            return agents.Explanation(summary="Mock summary", recommendations=[])

    monkeypatch.setattr(agents.llm, "configured", lambda: True)
    monkeypatch.setattr(agents.llm, "model", lambda: Mock())
    result = investigate("Why did payment failures increase on December 15?")
    assert result["result"]["ai_summary"] == "Mock summary"
