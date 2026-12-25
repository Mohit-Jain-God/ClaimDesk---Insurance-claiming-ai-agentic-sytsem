"""Run from root with python -m pytest -s tests/measure_stage2.py."""

from time import perf_counter

import pymupdf
from test_policy import CASES

from claimdesk.policy import Metadata, ingest, original, search
from samples.policy_demo import sample


def test_measurements(tmp_path):
    path = tmp_path / "performance.sqlite"
    key = ingest(
        sample(),
        Metadata(
            insurer="Fixture",
            product="Demo",
            version="1",
            title="Demo",
            profile="synthetic",
        ),
        path,
    )
    hits = citations = valid = 0
    start = perf_counter()
    with pymupdf.open(stream=original(key, path), filetype="pdf") as doc:
        for question, expected in CASES:
            result = search(key, question, path)
            hits += expected in {r["clause"] for r in result["evidence"]}
            for r in result["evidence"]:
                citations += 1
                valid += r["quote"] in doc[r["page"] - 1].get_text()
    print(
        f"Recall@3 {hits}/{len(CASES)}, exact page quotes {valid}/{citations}, average retrieval {(perf_counter() - start) * 1000 / len(CASES):.1f} ms"
    )
    assert hits == len(CASES) and valid == citations
