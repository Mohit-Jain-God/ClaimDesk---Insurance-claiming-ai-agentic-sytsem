import pytest
from tests_helpers import pdf

from claimdesk.policy import Metadata, catalog, ingest, original, search
from samples.policy_demo import sample

CASES = [
    ("Is physiotherapy covered?", "1.1"),
    ("Can I claim for ACL surgery?", "1.2"),
    ("How long is the waiting period?", "1.3"),
    ("Is there a room rent limit?", "1.4"),
    ("Are OPD visits included?", "2.1"),
    ("Can I use two policies?", "2.2"),
    ("Explain reimbursement requirements", "2.3"),
    ("Which documents are mandatory?", "2.4"),
    ("Can I claim pre-hospitalization costs?", "3.1"),
    ("What are cosmetic exclusions?", "3.2"),
    ("Can I claim ambulance charges?", "3.3"),
    ("What paperwork supports implant charges?", "3.4"),
    ("Is dental care covered?", "4.1"),
    ("Does maternity need a rider?", "4.2"),
    ("What proof is needed for pharmacy claims?", "4.3"),
]


@pytest.fixture(scope="module")
def edition(tmp_path_factory):
    path = tmp_path_factory.mktemp("index") / "db"
    meta = Metadata(
        insurer="Learning",
        product="A",
        version="v1",
        profile="synthetic",
        title="Demo PDF",
    )
    raw = sample()
    key = ingest(raw, meta, path)
    assert key == ingest(raw, meta, path)
    assert original(key, path) == raw
    assert len(catalog(path)) == 1
    return key, path, meta


@pytest.mark.parametrize("question,label", CASES)
def test_retrieval(edition, question, label):
    key, path, _ = edition
    result = search(key, question, path)
    assert label in [e["clause"] for e in result["evidence"]]
    import pymupdf

    with pymupdf.open(stream=original(key, path), filetype="pdf") as doc:
        for e in result["evidence"]:
            assert e["quote"] in doc[e["page"] - 1].get_text()
            assert e["document"] == key


def test_version_filter_and_abstain(edition):
    key, path, meta = edition
    other = ingest(
        pdf("1.1 Space travel\nSpace travel requires a rocket."),
        meta.model_copy(update={"version": "v2"}),
        path,
    )
    assert other != key
    assert search(other, "physiotherapy", path)["status"] == "INSUFFICIENT_EVIDENCE"
    assert search(key, "rocket propulsion", path)["evidence"] == []


def test_procedure_vs_equipment(tmp_path):
    path = tmp_path / "db"
    meta = Metadata(
        insurer="Local", product="Plan", version="2", profile="uploaded", title="Terms"
    )
    key = ingest(
        pdf(
            "1.1 Knee braces and knee immobilizers",
            "2.1 Joint replacements unless due to accident.",
        ),
        meta,
        path,
    )
    result = search(key, "Will the plan cover knee replacement?", path)
    assert [e["page"] for e in result["evidence"]] == [2]
    other = ingest(pdf("1.1 Knee braces and knee immobilizers"), meta, path)
    assert not search(other, "Will the plan cover knee replacement?", path)["evidence"]


def test_citation_cannot_be_verified_after_source_mismatch(tmp_path):
    import sqlite3

    path = tmp_path / "tampered.sqlite"
    key = ingest(
        sample(),
        Metadata(
            insurer="Local",
            product="Plan",
            version="1",
            profile="synthetic",
            title="Synthetic test",
        ),
        path,
    )
    with sqlite3.connect(path) as db:
        db.execute("UPDATE clauses SET page=99 WHERE label='1.4'")
    answer = search(key, "What is the room rent limit?", path)
    assert all(e["page"] != 99 for e in answer["evidence"])
