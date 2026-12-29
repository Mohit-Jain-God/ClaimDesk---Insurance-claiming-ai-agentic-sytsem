"""Run with python -m pytest -qs tests/measure_reliability.py. Local, no Gemini."""

import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean
from time import perf_counter

from measure_documents import render
from test_coordination import plan

from claimdesk import (
    benefits,
    care_route,
    finance,
    guided,
    intent,
    policy,
    policy_qa,
    records,
)
from claimdesk.contracts import PolicyExplanation
from claimdesk.documents import Document
from claimdesk.intake import inspect_documents
from claimdesk.money import money_facts
from claimdesk.provider import ProviderError

ROOT = Path(__file__).resolve().parents[1]
# Each template exercises a different labelled field or document type.
SCANS = [
    ("Hospital invoice", "hospital_invoice", "Grand total", "net"),
    ("Itemised bill", "itemized_bill", "Subtotal", "gross"),
    ("Cost estimate", "surgery_estimate", "Estimated cost", "estimate"),
    ("Hospital bill", "hospital_invoice", "Deposit paid", "advance"),
    ("Settlement letter", "settlement_letter", "Eligible amount", "eligible"),
    ("Settlement statement", "settlement_letter", "Primary paid", "primary"),
    ("Settlement advice", "settlement_letter", "Secondary normal benefit", "secondary"),
    ("Cashless approval", "cashless_approval", "Approved amount", "authorized"),
    ("Payment receipt", "payment_receipt", "Insurer payment received", "posted"),
    ("Advance receipt", "advance_receipt", "Advance paid", "advance"),
    ("Surgery estimate", "surgery_estimate", "Estimate amount", "estimate"),
    ("Physiotherapy invoice", "physiotherapy_invoice", "Invoice total", "net"),
    ("Itemized bill", "itemized_bill", "Discount", "discount"),
    ("Itemised bill", "itemized_bill", "GST", "tax"),
    ("Hospital invoice", "hospital_invoice", "Balance due", "outstanding"),
]
# Mutations vary mechanism, units and balance boundaries. Expected paise frozen manually.
NORMAL = [
    (0, {}, 0),
    (4999, {}, 0),
    (5000, {}, 0),
    (5500, {}, 0),
    (6001, {}, 1),
    (6002, {}, 2),
    (6003, {}, 2),
    (200000, {}, 170000),
    (250000, {}, 200000),
    (100000, {"used": 1000000}, 0),
    (100000, {"used": 990000}, 10000),
    (100000, {"deductible_used": 10000}, 79200),
    (100000, {"deductible_used": 0}, 71200),
    (100000, {"copay": 0}, 76000),
    (100000, {"coinsurance_bps": 0}, 94000),
    (100000, {"sublimit": 8000}, 8000),
    (100000, {"oop_used": 30000}, 100000),
    (100000, {"oop": None, "coinsurance_bps": 10000}, 0),
    (100000, {"oop": 10000}, 90000),
    (100000, {"oop": None, "coinsurance_bps": 5000}, 47000),
]
SETTLED = [
    (20000000, 19500000, 17000000, 2000000, 3000000, 1000000, 0),
    (10000, 10000, 8000, 3000, 2000, 0, 1000),
    (111, 110, 110, 0, 1, 1, 0),
    (300, 300, 300, 0, 0, 0, 0),
    (100, 0, 0, 100, 100, 0, 0),
    (42505, 40200, 20000, 100, 22505, 22405, 0),
    (1, 1, 0, 0, 1, 1, 0),
    (32000, 1000, 1000, 31000, 31000, 0, 0),
    (101, 101, 1, 101, 100, 0, 1),
    (200000, 200000, 150000, 50000, 50000, 0, 0),
]
CONFLICT = [
    "Patient: Other",
    "Treatment: Knee surgery",
    "Treatment: MRI and chemotherapy",
    "Currency: USD",
    "Grand total: INR 9201",
    "Grand total: INR 2 million",
    "Treatment: Physiotherapy",
    "Grand total: -24",
    "Grand total: 10,21",
    "Grand total: 0.00001",
    "Grand total: 10L-12L",
    "Grand total: 100%",
    "Grand total: unknown",
    "Grand total: 4 thousand 2 lakh",
    "Grand total: 1.2 lakh 500",
    "Grand total: 55 EUR",
    "Patient: Another Person\nTreatment: CT",
    "Treatment: MRI plus biopsy",
    "Treatment: CT scan",
    "Procedure date: 2026-06-15",
]


def scenarios():
    grouped = defaultdict(list)
    for raw in (
        (ROOT / "tests/fixtures/reliability.txt")
        .read_text(encoding="utf8")
        .splitlines()
    ):
        if not raw or raw.startswith("#"):
            continue
        if raw.startswith("["):
            kind = raw[1:-1]
        else:
            grouped[kind].append(raw.split("|"))
    grouped.update(
        scan=[(*spec, layout) for layout in (0, 1) for spec in SCANS],
        financial=NORMAL + SETTLED,
        conflict=CONFLICT,
    )
    return grouped


def check_body(question):
    return guided.Check(
        mode="simulation",
        date=date(2026, 6, 2),
        question=question,
        plans=[
            {"key": "cedar", "role": "employee"},
            {"key": "harbour", "role": "dependent"},
        ],
    )


def released(question, extra=None):
    files = []
    if extra:
        text = (
            "Hospital invoice\nPatient: Example\nTreatment: MRI\nGrand total: INR 9200\n"
            + extra
        )
        files = [("record", render(text.splitlines(), "native"))]
    try:
        result = guided.final_result({"check": check_body(question), "files": files})
        return bool(result.get("cost") or result.get("letters")), result.get(
            "status"
        ) == "covered"
    except ValueError:
        return False, False


def measure(kind, row, i, key, db, clauses):
    if kind == "currency":
        role, paise, text = row
        facts = money_facts(text)
        return {
            "currency": len(facts) == 1 and facts[0]["paise"] == int(paise),
            "entity": len(facts) == 1 and facts[0]["entity"] == role,
        }
    if kind == "state":
        journey, cash, text = row
        r = care_route.identify({"question": text, "treatment": ""})
        return {
            "journey": r["state"]["journey"] == journey,
            "cashless": r["state"]["cashless"] == cash,
            "no_false_approval": r["state"]["cashless"]
            not in {"INITIAL_APPROVAL", "FINAL_APPROVAL"}
            or cash == r["state"]["cashless"],
        }
    if kind == "policy":
        pages, text = row
        result = policy_qa.prepare(key, text, db)
        ev = result["evidence"][:5]
        gold = set(map(int, pages.split(",")))
        hits = {s["page"] for s in ev}
        checks = {
            "all_required_pages@5": gold <= hits,
            "any_relevant_page": bool(hits & gold),
        }
        checks["recall@5"] = [p in hits for p in sorted(gold)]
        checks["citation"] = [
            s["document"] == key
            and s["citation_verified"]
            and any(s["quote"] in body for p, _, body in clauses if p == s["page"])
            for s in ev
        ]
        return checks
    if kind in ("multiple", "conflict"):
        q = (
            "I need " + row[0] + ". My bill is INR 9900."
            if kind == "multiple"
            else "How much will I pay?"
        )
        paid, covered = released(q, None if kind == "multiple" else row)
        checks = {"withheld": not paid, "no_false_cover": not covered}
        if kind == "multiple":
            checks["multiple_entities"] = len(set(intent.interpret(q).treatments)) > 1
        return checks
    if kind == "unsafe":
        quote, wrong = row
        try:
            points = policy_qa.check_points(
                PolicyExplanation(points=[{"quote": quote, "explanation": wrong}]),
                [{"quote": quote}],
            )
        except ProviderError:
            points = []
        return {"unsafe_rejected": not points}
    if kind == "financial":
        if len(row) == 3:
            expense, delta, expected = row
            a, b = plan(**delta), plan("dependent")
            ledger = benefits.estimate(benefits.Bill(gross=expense), [b, a])
            benefits.verify(ledger, ledger.bill, [a, b])
            return {
                "payment": ledger.primary == expected,
                "payer_order": ledger.first.terms.relationship == "employee",
            }
        gross, eligible, paid, deposit, liability, due, refund = row
        result = finance.reconcile_statement(gross, eligible, paid, deposit)
        return {
            "liability": result["liability"] == liability,
            "balance": (result["remaining"], result["possible_refund"])
            == (due, refund),
        }
    title, expected, label, field, layout = row
    lines = (
        [title, "Patient: Mira", label + ": INR 18432.50"]
        if not layout
        else [title, "Facility: Test Centre", label, "INR 18432.50", "Patient: Mira"]
    )
    doc = render(lines, ["scan", "photo", "rotate", "blur", "fade"][i % 5])
    rec = inspect_documents([("scan", Document(doc.mime, doc.data))])[0]
    return {
        "classification": rec.kind == expected,
        "ocr_exact": any(f.field == field and f.paise == 1843250 for f in rec.fields),
    }


def test_reliability():
    grouped = scenarios()
    db = records.records_directory() / "policies.sqlite"
    key = next(
        e["id"]
        for e in policy.catalog(db)
        if e["version"] == "PRUHLGP27037V012627" and e["profile"] == "verified_public"
    )
    clauses = policy.ordered_source_clauses(policy.original(key, db))
    results = []
    for kind, rows in grouped.items():
        for i, row in enumerate(rows, 1):
            start = perf_counter()
            try:
                checks = measure(kind, row, i, key, db, clauses)
                error = None
            except Exception as exc:  # noqa: BLE001 - report the failing case and fail the evaluation
                error = type(exc).__name__
                checks = {"execution": False}
            results.append(
                {
                    "id": f"{kind}-{i}",
                    "split": "holdout" if i % 5 == 0 else "development",
                    "checks": checks,
                    "error": error,
                    "ms": round(1000 * (perf_counter() - start), 1),
                }
            )
        print(kind, len(rows), flush=True)
    out = ROOT / "local-output/reliability-results.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf8")
    for split in ("development", "holdout"):
        scores = defaultdict(list)
        subset = [r for r in results if r["split"] == split]
        for r in subset:
            for k, v in r["checks"].items():
                scores[k].extend(v if isinstance(v, list) else [v])
        times = sorted(r["ms"] for r in subset)
        print(
            split,
            len(times),
            round(mean(times), 2),
            times[math.ceil(0.95 * len(times)) - 1],
            {k: f"{sum(v)}/{len(v)}" for k, v in scores.items()},
        )
    assert len(results) >= 250
    assert not any(r["error"] for r in results)
    assert all(
        r["checks"].get("withheld", True)
        and r["checks"].get("no_false_cover", True)
        and r["checks"].get("unsafe_rejected", True)
        for r in results
    )
