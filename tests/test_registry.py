import asyncio

import pytest

from claimdesk.tools import invoke


def test_permissions_and_units():
    allowed = frozenset({"normalize_currency"})
    value, trace = asyncio.run(
        invoke("normalize_currency", {"text": "1.2 lakh"}, allowed=allowed)
    )
    assert value.paise == 12000000 and trace["mode"] == "local"
    with pytest.raises(ValueError):
        asyncio.run(invoke("classify_intent", {"text": "x"}, allowed=allowed))
    with pytest.raises(ValueError):
        asyncio.run(invoke("normalize_currency", {"text": "USD 2"}, allowed=allowed))
