"""Frozen clause judgments for the synthetic wording, no generative model."""

import statistics
from time import perf_counter

import pymupdf
import pytest
from test_policy import CASES
from tests_helpers import pdf

from claimdesk import policy
from samples.policy_demo import sample

MORE = [
    ("What is the exception after injury for reconstructive care?", "3.2"),
    ("Is a referral necessary for rehabilitation sessions?", "1.1"),
    ("Do outpatient consultations need an optional benefit?", "2.1"),
    ("Whose invoice is needed for implants?", "3.4"),
    ("When is a signed prescription needed?", "4.3"),
    ("What about repair of a ligament?", "1.2"),
    ("Is there a daily allowance on a room?", "1.4"),
    ("Who confirms payer order for two policies?", "2.2"),
    ("Does the discharge summary count among mandatory records?", "2.4"),
    ("Is emergency transport linked to a hospital transfer record?", "3.3"),
    ("Do I need a linked admission for investigations?", "3.1"),
    ("Must I buy a dental rider?", "4.1"),
    ("What about the maternity schedule?", "4.2"),
    ("Does reimbursement require a receipt?", "2.3"),
    ("Are scheduled treatments subject to a waiting period?", "1.3"),
]
NEG = [
    "Spaceflight repatriation",
    "Pet vaccination",
    "Optical lenses",
    "Does IVF qualify?",
    "Parking fees",
    "Hearing aid batteries",
]


def test_rank(tmp_path):
    path = tmp_path / "rank.sqlite"
    meta = policy.Metadata(
        profile="synthetic",
        insurer="Fiction",
        product="Trial",
        version="1",
        title="Test",
    )
    raw = sample()
    t = perf_counter()
    key = policy.ingest(raw, meta, path)
    print("first index ms", round((perf_counter() - t) * 1000, 2))
    assert policy.ingest(raw, meta, path) == key
    for change in [{"version": "2"}, {"insurer": "Elsewhere"}]:
        other = policy.ingest(
            pdf("1.3 Waiting period\nNo waiting period applies."),
            meta.model_copy(update=change),
            path,
        )
        assert other != key
        assert (
            "No waiting" in policy.search(other, "Waiting period", path)["conclusion"]
        )
        assert not policy.search(other, "Ambulance", path)["evidence"]
    with pytest.raises(ValueError):
        policy.search("missing", "Dental care", path)
    ranks = []
    correct = returned = quotes = abstain = unsupported = answered = 0
    latency = []
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        for question, label in CASES + MORE + [(q, None) for q in NEG]:
            t = perf_counter()
            response = policy.search(key, question, path)
            latency.append(1000 * (perf_counter() - t))
            evidence = response["evidence"]
            labels = [e["clause"] for e in evidence]
            if label:
                rank = labels.index(label) + 1 if label in labels else 0
                ranks.append(rank)
                correct += bool(rank)
                if rank != 1:
                    print("rank", question, labels)
            else:
                abstain += not labels
            if evidence:
                answered += 1
                unsupported += labels[0] != label
                assert (
                    response["conclusion"] == evidence[0]["quote"]
                    and response["status"] == "REQUIRES_HUMAN_REVIEW"
                )
            for e in evidence:
                returned += 1
                quotes += (
                    e["document"] == key
                    and e["quote"].startswith(e["clause"] + " ")
                    and e["quote"] in doc[e["page"] - 1].get_text()
                )
    print(
        f"R@3={correct}/{len(ranks)} precision returned={correct}/{returned} MRR={statistics.mean(1 / i if i else 0 for i in ranks):.4f} citations={quotes}/{returned} irrelevant lead={unsupported}/{answered} abstained={abstain}/{len(NEG)} mean={statistics.mean(latency):.2f}ms"
    )
    t = perf_counter()
    for _ in range(30):
        policy.search(key, CASES[2][0], path)
    print("repeat end-to-end ms", round((perf_counter() - t) * 1000 / 30, 3))
    assert quotes == returned and correct >= 25 and abstain == len(NEG)
