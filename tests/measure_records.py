"""Run explicitly after python -m claimdesk.public_policies. No provider calls."""

import pymupdf

from claimdesk.policy import original, search
from claimdesk.public_policies import EDITIONS, install
from claimdesk.records import records_directory


def test_indexed_editions():
    db = records_directory() / "policies.sqlite"
    for entry in EDITIONS:
        key = install(entry)
        raw = original(key, db)
        matched = 0
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            for question in (
                "What is the waiting period for pre-existing diseases?",
                "How are ambulance expenses covered?",
            ):
                result = search(key, question, db)
                assert result["metadata"]["version"] == entry[2]
                assert result["evidence"]
                for item in result["evidence"]:
                    assert item["document"] == key and item["citation_verified"]
                    assert item["quote"] in doc[item["page"] - 1].get_text()
                    matched += 1
            assert not search(key, "interstellar spacecraft telescope", db)["evidence"]
            print(entry[0], len(doc), "pages", matched, "exact citations")
