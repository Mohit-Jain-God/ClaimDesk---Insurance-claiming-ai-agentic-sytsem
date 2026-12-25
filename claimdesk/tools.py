"""Read-only capabilities for explicit Stage 2 routes and future supervisor calls."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter
from uuid import uuid4

from pydantic import BaseModel, Field

from .contracts import UserIntent
from .intent import grounded_intent, interpret, normalize
from .provider import Strict


class TextInput(Strict):
    text: str = Field(min_length=1, max_length=500)


class Amount(Strict):
    paise: int = Field(ge=0, lt=10**12)


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    outputs: type[BaseModel]
    execute: Callable


READ_TOOLS = {
    "classify_intent": Tool(
        "Classify a synthetic question and preserve literal mentions.",
        TextInput,
        UserIntent,
        lambda args: grounded_intent(interpret(args.text), args.text),
    ),
    "normalize_currency": Tool(
        "Normalize an explicit INR expression to paise.",
        TextInput,
        Amount,
        lambda args: {"paise": normalize(args.text)},
    ),
}


async def invoke(name: str, args: dict, *, allowed: frozenset[str]):
    if name not in allowed or name not in READ_TOOLS:
        raise ValueError("Tool unavailable in this role")
    tool = READ_TOOLS[name]
    start = perf_counter()
    values = tool.inputs.model_validate(args)
    async with asyncio.timeout(2):
        output = await asyncio.to_thread(tool.execute, values)
    return tool.outputs.model_validate(output), {
        "tool": name,
        "request_id": str(uuid4()),
        "mode": "local",
        "latency_ms": round((perf_counter() - start) * 1000),
        "validation": "schema checked",
    }
