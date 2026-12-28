"""Consent-gated Gemini REST transport. Exceptions contain no provider payloads."""

import asyncio
import base64
import os
import random
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Protocol
from uuid import uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"
TASKS = {
    "follow_up": "follow-up.md",
    "plan": "supervisor.md",
    "intent": "intent.md",
    "vision": "vision.md",
    "select_policy_evidence": "policy-evidence.md",
    "explain_policy": "explain-policy.md",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Config(Strict):
    enabled: bool = False
    key: SecretStr = SecretStr("")
    model: str = Field(default="", pattern=r"^[A-Za-z0-9._-]{0,80}$")
    timeout: float = Field(default=12, ge=1, le=45)
    retries: int = Field(default=1, ge=0, le=2)
    temperature: float = Field(default=0, ge=0, le=2)
    tokens: int = Field(default=2048, ge=32, le=8192)

    @classmethod
    def environment(cls):
        try:
            return cls(
                enabled=os.getenv("CLAIMDESK_LIVE") == "1",
                key=os.getenv("GEMINI_API_KEY", ""),
                model=os.getenv("GEMINI_MODEL", ""),
                timeout=os.getenv("GEMINI_TIMEOUT", "12"),
                retries=os.getenv("GEMINI_RETRIES", "1"),
                temperature=os.getenv("GEMINI_TEMPERATURE", "0"),
                tokens=os.getenv("GEMINI_MAX_TOKENS", "2048"),
            )
        except ValidationError:
            raise ProviderError("Invalid server model configuration") from None


class ProviderError(ValueError):
    pass


class StructuredProvider(Protocol):
    async def generate(self, task, data, schema, *, consent, media=None): ...


class Gemini:
    def __init__(self, config: Config, transport=None):
        self.config = config
        self.transport = transport

    async def generate(self, task, data, schema, *, consent, media=None):
        cfg = self.config
        if not (consent and cfg.enabled and cfg.key.get_secret_value() and cfg.model):
            raise ProviderError(
                "Live processing needs consent and server configuration"
            )
        if task not in TASKS or len(data) > 30000:
            raise ProviderError("Unsupported task or input budget exceeded")
        parts = [{"text": data}]
        if media:
            mime, raw = media
            if (
                mime not in {"application/pdf", "image/png", "image/jpeg"}
                or len(raw) > 5 * 1024**2
            ):
                raise ProviderError("Unsupported media")
            parts.append(
                {
                    "inlineData": {
                        "mimeType": mime,
                        "data": base64.b64encode(raw).decode(),
                    }
                }
            )
        instruction = (PROMPTS / TASKS[task]).read_text(encoding="utf8")
        if task == "plan":
            for role in (
                "document",
                "coding",
                "insurance",
                "cob",
                "critic",
                "communication",
            ):
                instruction += "\n" + (PROMPTS / f"{role}.md").read_text(
                    encoding="utf8"
                )
        body = {
            "systemInstruction": {"parts": [{"text": instruction}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": cfg.temperature,
                "maxOutputTokens": cfg.tokens,
                "responseMimeType": "application/json",
                "responseJsonSchema": schema.model_json_schema(),
            },
        }
        function_mode = task == "select_policy_evidence"
        if function_mode:
            # The only tool available in this request selects quotes from the retrieved set.
            config = body["generationConfig"]
            del config["responseMimeType"], config["responseJsonSchema"]
            body["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": task,
                            "description": "Select relevant retrieved evidence by index",
                            "parametersJsonSchema": schema.model_json_schema(),
                        }
                    ]
                }
            ]
            body["toolConfig"] = {
                "functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": [task]}
            }
        start = perf_counter()
        stamp = datetime.now(UTC).isoformat()
        try:
            async with (
                asyncio.timeout(cfg.timeout),
                httpx.AsyncClient(
                    transport=self.transport, timeout=cfg.timeout, trust_env=False
                ) as client,
            ):
                for attempt in range(cfg.retries + 1):
                    delay = 0.0
                    try:
                        response = await client.post(
                            f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.model}:generateContent",
                            headers={"x-goog-api-key": cfg.key.get_secret_value()},
                            json=body,
                        )
                    except httpx.TransportError:
                        reason = "Provider network failure"
                    else:
                        if response.status_code == 200:
                            try:
                                obj = response.json()
                                candidate = obj["candidates"][0]
                                if candidate.get("finishReason") != "STOP":
                                    raise ProviderError(
                                        "Incomplete or blocked model response"
                                    )
                                if function_mode:
                                    calls = [
                                        p["functionCall"]
                                        for p in candidate["content"]["parts"]
                                        if "functionCall" in p
                                    ]
                                    if len(calls) != 1 or calls[0].get("name") != task:
                                        raise ProviderError("Unexpected model tool")
                                    result = schema.model_validate(
                                        calls[0]["args"], strict=True
                                    )
                                else:
                                    result = schema.model_validate_json(
                                        "".join(
                                            p.get("text", "")
                                            for p in candidate["content"]["parts"]
                                            if not p.get("thought")
                                        ),
                                        strict=True,
                                    )
                                usage = obj.get("usageMetadata", {})
                            except (
                                ValidationError,
                                KeyError,
                                IndexError,
                                TypeError,
                                AttributeError,
                                ValueError,
                            ) as exc:
                                raise ProviderError(
                                    "Invalid or incomplete structured response"
                                ) from exc
                            return result, {
                                "request_id": str(uuid4()),
                                "tool": task,
                                "agent": "Gemini",
                                "mode": "live",
                                "model": cfg.model,
                                "started": stamp,
                                "completed": datetime.now(UTC).isoformat(),
                                "latency_ms": round((perf_counter() - start) * 1000),
                                "retries": attempt,
                                "input_tokens": usage.get("promptTokenCount"),
                                "output_tokens": usage.get("candidatesTokenCount"),
                                "validation": "schema checked",
                            }
                        reason = {
                            401: "Invalid credential",
                            403: "Provider denied access",
                            404: "Unknown model",
                            400: "Invalid request or context limit",
                            429: "Provider rate limit",
                        }.get(response.status_code, "Provider service failure")
                        if response.status_code not in {408, 429, 500, 502, 503, 504}:
                            raise ProviderError(reason)
                        try:
                            delay = float(response.headers.get("retry-after", "0"))
                        except ValueError:
                            raise ProviderError(reason) from None
                    if attempt == cfg.retries:
                        raise ProviderError(reason)
                    await asyncio.sleep(
                        max(delay, 0.2 * 2**attempt + random.uniform(0, 0.1))
                    )
        except TimeoutError:
            raise ProviderError("Provider time budget expired") from None
