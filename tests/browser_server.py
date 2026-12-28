"""Temporary loopback process for restart and invalid-model UI checks. No external transport."""

import sys
from pathlib import Path

import uvicorn

from claimdesk.api import app
from claimdesk.cases import Store, store
from claimdesk.provider import Gemini


async def invalid(self, task, data, schema, **kwargs):
    return schema.model_validate({"actions": ["approve"]}), {}


if __name__ == "__main__":
    root = Path("local-output") / ("browser-" + str(int(sys.argv[1])))
    db = Store(root)
    app.dependency_overrides[store] = lambda: db
    Gemini.generate = invalid
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), access_log=False)
