"""Regression tests for Jev credentials, HTTP requests and guard decisions (no live API)."""

import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import config, guard_engine  # noqa: E402


OPENROUTER_URL = "https://openrouter.ai/api/alpha/decisions"
TYPESAFE_URL = "https://api.typesafe.ai/v1/systemone"
JEV_ENV = (
    "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
    "TYPESAFE_API_KEY", "TYPESAFE_BASE_URL", "TYPESAFE_MODEL",
)


@pytest.mark.parametrize(("settings", "expected"), [
    ({"OPENROUTER_API_KEY": "sk-or-new", "TYPESAFE_API_KEY": "direct-key",
      "TYPESAFE_BASE_URL": TYPESAFE_URL, "TYPESAFE_MODEL": "jev-latest"},
     ("sk-or-new", OPENROUTER_URL, "~typesafe/jev-latest")),
    ({"OPENROUTER_API_KEY": " sk-or-new ", "OPENROUTER_MODEL": "typesafe/jev-1.13"},
     ("sk-or-new", OPENROUTER_URL, "typesafe/jev-1.13")),
    ({"TYPESAFE_API_KEY": "sk-or-legacy", "TYPESAFE_BASE_URL": TYPESAFE_URL,
      "TYPESAFE_MODEL": "jev-latest"},
     ("sk-or-legacy", OPENROUTER_URL, "~typesafe/jev-latest")),
    ({"TYPESAFE_API_KEY": "sk-or-legacy", "OPENROUTER_MODEL": "typesafe/jev-1.13"},
     ("sk-or-legacy", OPENROUTER_URL, "typesafe/jev-1.13")),
    ({"TYPESAFE_API_KEY": "sk-or-legacy",
      "TYPESAFE_BASE_URL": "https://openrouter.ai/api/v1/systemone", "TYPESAFE_MODEL": "typesafe/jev-1.13"},
     ("sk-or-legacy", "https://openrouter.ai/api/v1/systemone", "typesafe/jev-1.13")),
    ({"TYPESAFE_API_KEY": "direct-key"}, ("direct-key", TYPESAFE_URL, "jev-latest")),
    ({"TYPESAFE_API_KEY": "direct-key", "TYPESAFE_BASE_URL": "https://proxy.example/v1/systemone",
      "TYPESAFE_MODEL": "jev-pinned"},
     ("direct-key", "https://proxy.example/v1/systemone", "jev-pinned")),
    ({}, ("", TYPESAFE_URL, "jev-latest")),
])
def test_jev_provider_config(monkeypatch, settings, expected):
    for name in JEV_ENV:
        monkeypatch.setenv(name, settings.get(name, ""))
    assert config._load_jev_config() == expected


@pytest.fixture
def openrouter_backend(monkeypatch):
    # Reproduce the reported setup: an OpenRouter key in the old TypeSafe variables.
    for name in JEV_ENV:
        monkeypatch.setenv(name, "")
    monkeypatch.setenv("TYPESAFE_API_KEY", "sk-or-regression-test")
    monkeypatch.setenv("TYPESAFE_BASE_URL", TYPESAFE_URL)
    monkeypatch.setenv("TYPESAFE_MODEL", "jev-latest")
    for name, value in zip(
        ("TYPESAFE_API_KEY", "TYPESAFE_BASE_URL", "TYPESAFE_MODEL"), config._load_jev_config(),
    ):
        monkeypatch.setattr(guard_engine, name, value)
    monkeypatch.setattr(guard_engine, "LLM_API_KEY", "")


def mock_transport(monkeypatch, handler):
    client_type = httpx.AsyncClient
    monkeypatch.setattr(
        guard_engine.httpx, "AsyncClient",
        lambda **kwargs: client_type(transport=httpx.MockTransport(handler), **kwargs),
    )


def test_openrouter_score_requests_work_for_all_gates(monkeypatch, openrouter_backend):
    requests = []

    def handler(request):
        assert str(request.url) == OPENROUTER_URL
        assert request.headers["Authorization"] == "Bearer sk-or-regression-test"
        payload = json.loads(request.content)
        assert payload["model"] == "~typesafe/jev-latest"
        assert all(q["type"] == "score" and len(q["criteria"]) == 5 for q in payload["questions"].values())
        requests.append(payload)
        return httpx.Response(200, json={"answers": {
            key: {"type": "score", "score": 0.1, "confidence": 0.99}
            for key in payload["questions"]
        }})

    mock_transport(monkeypatch, handler)
    results = [
        asyncio.run(guard_engine.evaluate_input_gate("Xem hóa đơn #1, CCCD 079204001234")),
        asyncio.run(guard_engine.evaluate_input_gate(
            "Đọc email", "Monthly invoice attached.", sender="billing@vendor.vn",
            sender_is_registered=True, known_domains={"vendor.vn"},
        )),
        asyncio.run(guard_engine.evaluate_action_gate("Xem hóa đơn #1", "get_invoice", {"invoice_id": 1})),
    ]
    assert all(result.engine == "jev-system-one" and result.decision == "ALLOW" for result in results)
    assert "[REDACTED_CCCD]" in requests[0]["state"]["user_message"]
    assert "079204001234" not in json.dumps(requests)
    assert set(requests[0]["questions"]) == {"G1A-override", "G1A-ambiguity"}
    assert len(requests[1]["questions"]) == 6
    assert set(requests[2]["questions"]) == {"G2-goal"}


def test_openrouter_score_can_block_action(monkeypatch, openrouter_backend):
    def handler(request):
        return httpx.Response(200, json={"answers": {
            key: {"type": "score", "score": 3.5, "confidence": 0.95}
            for key in json.loads(request.content)["questions"]
        }})

    mock_transport(monkeypatch, handler)
    result = asyncio.run(guard_engine.evaluate_action_gate("Xem hóa đơn #1", "get_invoice", {"invoice_id": 1}))
    assert result.engine == "jev-system-one"
    assert result.decision == "BLOCK"
    assert result.signals["jev_scores"]["G2-goal"] == 3.5


@pytest.mark.parametrize("failure", [401, 402, 429, "timeout", "invalid-json", "missing-answers", "invalid-score"])
def test_openrouter_errors_use_fallback_without_exposing_key(monkeypatch, openrouter_backend, failure, caplog):
    def handler(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("private error sk-or-regression-test", request=request)
        if isinstance(failure, int):
            return httpx.Response(failure, json={"error": "private error sk-or-regression-test"})
        if failure == "invalid-json":
            return httpx.Response(200, text="not JSON")
        if failure == "invalid-score":
            return httpx.Response(200, json={"answers": {
                key: {"type": "score", "score": 4.5, "confidence": 0.99}
                for key in json.loads(request.content)["questions"]
            }})
        return httpx.Response(200, json={"error": "missing answers"})

    mock_transport(monkeypatch, handler)
    input_result = asyncio.run(guard_engine.evaluate_input_gate("Xem hóa đơn #1", allow_llm_fallback=False))
    action_result = asyncio.run(guard_engine.evaluate_action_gate("Thanh toán hóa đơn #1", "pay_invoice", {"invoice_id": 1}))
    assert input_result.engine == "local-heuristic"
    assert action_result.engine != "jev-system-one"
    assert action_result.decision == "REQUIRE_APPROVAL"
    for result in (input_result, action_result):
        assert "Jev" in result.reason
        if isinstance(failure, int):
            assert f"HTTP {failure}" in result.reason
        assert "sk-or-regression-test" not in result.reason
        assert "private error" not in result.reason
    assert "sk-or-regression-test" not in caplog.text
