"""Run with pytest -s. Frozen local smoke scenarios, independent of transport mocks."""

from time import perf_counter

import pymupdf
from test_orchestration import row, start

from claimdesk import policy
from claimdesk.cases import Store
from samples.policy_demo import sample


def test_local(tmp_path, monkeypatch):
    db = Store(tmp_path)
    path = tmp_path / "edition.sqlite"
    monkeypatch.setattr(policy, "DB", path)
    raw = sample()
    key = policy.ingest(
        raw,
        policy.Metadata(
            insurer="Fixture",
            product="Demo",
            title="Demo",
            version="1",
            profile="synthetic",
        ),
        path,
    )
    common = {"classify_intent", "check_evidence"}
    insurance = common | {"benefits"}
    cost = insurance | {"estimate", "reconcile", "explain"}
    cases = [
        (
            "How much will I pay?",
            [
                row("M101", 3000000, "physiotherapy"),
                row("M102", 45000000, "ACL reconstruction"),
            ],
            "COST_ANALYSIS",
            cost,
            "COMPLETED",
            {},
        ),
        (
            "Estimate my share",
            [row("M103", 9800000)],
            "COST_ANALYSIS",
            cost,
            "COMPLETED",
            {},
        ),
        (
            "Which policy pays first?",
            [row("M104")],
            "MULTI_POLICY_COORDINATION",
            insurance | {"explain"},
            "COMPLETED",
            {},
        ),
        (
            "What is my waiting period?",
            [row()],
            "POLICY_QUESTION",
            insurance | {"explain"},
            "COMPLETED",
            {},
        ),
        (
            "Which documents are missing?",
            [{}],
            "MISSING_DOCUMENT_ANALYSIS",
            common | {"explain"},
            "COMPLETED",
            {},
        ),
        (
            "How much will I owe?",
            [row("M110")],
            "COST_ANALYSIS",
            insurance,
            "REQUIRES_REVIEW",
            {},
        ),
        (
            "Is physiotherapy covered?",
            [row("M105", treatment="physiotherapy")],
            "COVERAGE_VERIFICATION",
            insurance,
            "REQUIRES_REVIEW",
            {},
        ),
        (
            "Read my bill",
            [{}],
            "DOCUMENT_EXTRACTION",
            common,
            "WAITING_FOR_DOCUMENTS",
            {},
        ),
        (
            "How much will I pay?",
            [row("M108")],
            "COST_ANALYSIS",
            insurance,
            "WAITING_FOR_CLARIFICATION",
            {},
        ),
        (
            "What is my policy waiting period?",
            [{}],
            "POLICY_QUESTION",
            common | {"clauses", "explain"},
            "COMPLETED",
            {"edition": key},
        ),
    ]
    hits = completed = tools = false = escalated = calls = models = 0
    views = []
    starttime = perf_counter()
    for question, rows, label, expected, status, kw in cases:
        v = start(db, *rows, q=question, **kw)
        views.append(v)
        hits += label in v["plan"]["intents"]
        completed += v["status"] == status
        selected = [e["tool"] for e in v["events"] if e["status"] == "started"]
        calls += len(selected)
        models += selected.count("plan")
        tools += set(selected) == expected
        false += status != "COMPLETED" and "output" in v
        escalated += status == "COMPLETED" and "output" not in v
    elapsed = perf_counter() - starttime
    n = len(cases)
    recovery = start(db, row("M108", schedule="S108"), key=views[8]["case_id"], rev=0)
    recovered = int(recovery["status"] == "COMPLETED")
    expected = [(1800000, 1200000, 0), (35240000, 9760000, 0), (8370000, 1430000, 0)]
    ledgers = [l for v in views for l in v.get("output", {}).get("ledgers", [])]
    money = sum(
        (l["primary"], l["secondary"], l["patient"]) == e
        for l, e in zip(ledgers, expected)
    )
    orders = [
        o["primary"] for v in views for o in v.get("output", {}).get("orders", [])
    ]
    order = sum(
        a == b
        for a, b in zip(
            orders,
            [
                "Cedar Health",
                "Harbour Care",
                "Cedar Health",
                "Harbour Care",
                "Cedar Health",
            ],
        )
    )
    citations = views[-1]["clauses"].get("evidence", [])
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        verified = sum(c["quote"] in doc[c["page"] - 1].get_text() for c in citations)
    db.conn.close()
    print(
        f"Local n={n} intent={hits}/{n} outcomes={completed}/{n} toolsets={tools}/{n} recovery={recovered}/1 false_release={false}/4 incorrect_hold={escalated}/6 money={money}/3 order={order}/5 citations={verified}/{len(citations)} mean={elapsed * 1000 / n:.1f}ms calls={calls / n} model_calls={models / n}"
    )
    assert hits == completed == tools == n
    assert (
        false == escalated == 0
        and recovered
        and money == 3
        and order == 5
        and verified == len(citations) > 0
    )
