import asyncio

import httpx
import pytest

from claimdesk.provider import Config, Gemini, ProviderError, Strict


class Answer(Strict):
    value: str


@pytest.mark.parametrize(
    "status,retries", [(401, 0), (403, 0), (404, 0), (400, 0), (429, 1), (503, 1)]
)
def test_failure_budget(status, retries):
    calls = []

    def handle(req):
        calls.append(req)
        return httpx.Response(status, json={})

    provider = Gemini(
        Config(enabled=True, key="fixture", model="test"), httpx.MockTransport(handle)
    )
    with pytest.raises(ProviderError):
        asyncio.run(provider.generate("intent", "question", Answer, consent=True))
    assert len(calls) == retries + 1


def test_consent_and_schema():
    def handle(req):
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": '{"value":"ok"}'}]},
                    }
                ]
            },
        )

    provider = Gemini(
        Config(enabled=True, key="fixture", model="test"), httpx.MockTransport(handle)
    )
    with pytest.raises(ProviderError):
        asyncio.run(provider.generate("intent", "x", Answer, consent=False))
    result, trace = asyncio.run(provider.generate("intent", "x", Answer, consent=True))
    assert result.value == "ok" and trace["input_tokens"] is None
    with pytest.raises(ProviderError):
        asyncio.run(provider.generate("intent", "x", Config, consent=True))


def test_vision_proposal_only_requests_verbatim_evidence():
    from claimdesk.intake import Proposal

    schema = Proposal.model_json_schema()
    facts = schema["properties"]["facts"]
    assert "maxItems" not in facts
    fact = {"field": "net", "value": "INR 713", "quote": "Net: INR 713", "page": 1}
    assert Proposal.model_validate({"facts": [fact]}).facts[0].page == 1
    with pytest.raises(ValueError):
        Proposal.model_validate({"facts": [fact] * 101})
    with pytest.raises(ValueError):
        Proposal.model_validate({"facts": [{**fact, "paise": 1}]})


def test_ocr_does_not_inherit_provider_credentials(monkeypatch):
    from subprocess import CompletedProcess
    from time import monotonic

    from PIL import Image

    from claimdesk.documents import ocr

    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.setenv("GOOGLE_API_KEY", "fixture")

    def run(args, **kwargs):
        assert "GEMINI_API_KEY" not in kwargs["env"]
        assert "GOOGLE_API_KEY" not in kwargs["env"]
        return CompletedProcess(args, 0, stdout=b"example")

    monkeypatch.setattr("claimdesk.documents.subprocess.run", run)
    assert ocr(Image.new("L", (10, 10)), monotonic() + 5) == "example"
