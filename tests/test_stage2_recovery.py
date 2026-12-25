import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient
from tests_helpers import pdf

from claimdesk.api import app
from claimdesk.provider import Config, Gemini, ProviderError, Strict


class Answer(Strict):
    answer: str


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"candidates": []},
        {"candidates": [{"finishReason": "SAFETY"}]},
        {
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {"parts": [{"text": "invalid json"}]},
                }
            ]
        },
        {
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {"parts": [{"text": '{"answer":"x","approve":true}'}]},
                }
            ]
        },
    ],
)
def test_bad_provider_payloads(payload):
    transport = httpx.MockTransport(lambda r: httpx.Response(200, json=payload))
    provider = Gemini(
        Config(enabled=True, key="fixture", model="contract-test"), transport
    )
    with pytest.raises(ProviderError):
        asyncio.run(provider.generate("intent", "test", Answer, consent=True))


def test_transient_recovers():
    status = iter([503, 200])

    def handle(req):
        return httpx.Response(
            next(status),
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": '{"answer":"done"}'}]},
                    }
                ],
                "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2},
            },
        )

    provider = Gemini(
        Config(enabled=True, key="fixture", model="contract-test"),
        httpx.MockTransport(handle),
    )
    value, trace = asyncio.run(
        provider.generate("intent", "test", Answer, consent=True)
    )
    assert (
        value.answer == "done" and trace["retries"] == 1 and trace["input_tokens"] == 3
    )


def test_policy_upload_through_api(tmp_path, monkeypatch):
    from claimdesk import policy

    monkeypatch.setattr(policy, "DB", tmp_path / "db")
    client = TestClient(app)
    base = "/api/intelligence"
    f = pdf(
        "Clause 5 Dental benefit\nDental cleaning requires the optional dental rider."
    )
    r = client.post(
        base + "/policies",
        data={"product": "A", "insurer": "Fictional", "version": "v1"},
        files={"file": ("mirror.pdf", f, "application/pdf")},
    )
    assert r.status_code == 200, r.text
    edition = r.json()["edition"]
    answer = client.post(
        base + "/policy-answer",
        json={"edition": edition, "question": "Is dental cleaning included?"},
    ).json()
    assert (
        answer["metadata"]["profile"] == "uploaded"
        and answer["evidence"][0]["clause"] == "5"
    )
    assert client.get(base + f"/policies/{edition}/source").content == f
    assert (
        client.post(
            base + "/policy-answer",
            json={"edition": edition, "question": "Xenon rockets?"},
        ).json()["status"]
        == "INSUFFICIENT_EVIDENCE"
    )
