"""Count actual LangGraph tool starts against predeclared multisets."""

from collections import Counter
from time import perf_counter
from uuid import UUID

from test_orchestration import row, start
from tests_helpers import pdf

from claimdesk import benefits, workflow
from claimdesk.cases import Store, cancel
from claimdesk.conversation import Turn
from claimdesk.workspace import converse

OK = "COMPLETED"
ASK = "WAITING_FOR_CLARIFICATION"
DOC = "WAITING_FOR_DOCUMENTS"
STOP = "REQUIRES_REVIEW"
COST = "COST_ANALYSIS"
COMMON = "classify_intent check_evidence"
INS = COMMON + " benefits benefits"
MATH = " estimate reconcile"
FULL = INS + MATH + " explain"
FILES = INS + " extract suggest"
Q = "How much will I pay?"
BILL = pdf(
    "Hospital Invoice\nInvoice no: B745\nMember ID: M103\nProcedure: MRI\nPatient: Zoya\nInvoice total: INR 50121.79\nFindings: right knee pain"
)
LEFT = pdf("MRI report\nFindings: left knee pain")
RIGHT = pdf("MRI report\nFindings: right knee pain")


def test_workflows(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAIMDESK_LIVE", "0")
    db = Store(tmp_path)
    results = {}

    def run(name, expected, tools, *rows, question=Q, intent=COST, field=None, **kw):
        t = perf_counter()
        v = start(db, *rows, q=question, **kw)
        ms = (perf_counter() - t) * 1000
        calls = Counter(
            e["tool"]
            for e in v["events"]
            if e["status"] == "started" and e["revision"] == v["revision"]
        )
        needed = Counter(tools.split())
        hit = expected == v["status"]
        route = intent in v["plan"]["intents"]
        clarification = not field or any(
            x["field"] == field and x["reason"] for x in v["findings"]
        )
        released = "output" in v
        if not (hit and route and calls == needed and clarification):
            print(
                name,
                v["status"],
                v["plan"]["intents"],
                "extra",
                calls - needed,
                "missing",
                needed - calls,
                [x["field"] for x in v["findings"]],
            )
        results[name] = (
            hit,
            route,
            calls == needed,
            (calls - needed).total(),
            calls.total(),
            ms,
            expected == OK,
            released,
            bool(field),
            clarification,
        )
        return v

    v = run("simple", OK, FULL)
    saved = v["output"]
    for turn, text, needle in [
        (1, "Why did the second insurer contribute less?", "Zoya"),
        (2, "Who pays first?", "Cedar"),
        (3, "What if my bill increases by 20%?", ""),
    ]:
        v = converse(UUID(v["case_id"]), Turn(turn=turn, revision=0, text=text), db)
        assert v["output"] == saved and needle in v["messages"][-1]["answer"]
    assert v["scenario"]["totals"]["gross"] == 14814814
    assert db.snapshot(v["case_id"])["scenario"] == v["scenario"]
    run(
        "question",
        OK,
        INS + " explain",
        question="My waiting period?",
        intent="POLICY_QUESTION",
    )
    run(
        "priority",
        OK,
        INS + " explain",
        row("M104"),
        question="Who pays first?",
        intent="MULTI_POLICY_COORDINATION",
    )
    run(
        "household",
        OK,
        FULL + " benefits benefits" + MATH,
        row("M101", 3000000, "physiotherapy"),
        row("M102", 45000000, "ACL reconstruction"),
    )
    run(
        "multiple bills same member",
        ASK,
        INS + " benefits benefits",
        row(),
        row(),
        field="member_id",
    )
    run("missing member", ASK, COMMON, {}, field="member_id")
    hold = run("schedule", ASK, INS, row("M108"), field="schedule")
    db.conn.close()
    db = Store(tmp_path)
    assert db.snapshot(hold["case_id"])["status"] == ASK
    run(
        "restart resume",
        OK,
        FULL,
        row("M108", schedule="S108"),
        key=hold["case_id"],
        rev=0,
    )
    run("timeout", STOP, INS + " benefits benefits", row("M110"))
    run("offline insurer", STOP, INS + " benefits benefits", row("M111"))
    run("malformed insurer", STOP, INS, row("M112"))
    run("ambiguous roles", STOP, INS, row("M109"))
    run("inactive", STOP, INS, row("M105"))
    run("expired", STOP, INS, row("M106"))
    run("excluded", STOP, INS, row(treatment="cosmetic"))
    run("unlisted", ASK, INS, row(treatment="unlisted"), field="treatment")
    run("unknown plan", STOP, INS, profile="unknown")
    run(
        "unsupported",
        ASK,
        COMMON,
        question="Should I start antibiotics?",
        intent="UNSUPPORTED_REQUEST",
        field="question",
    )
    run(
        "ambiguous",
        ASK,
        COMMON,
        question="What do you mean?",
        intent="CLARIFICATION",
        field="question",
    )
    assert (
        run("exhausted", OK, FULL, row("M107"))["output"]["ledgers"][0]["primary"] == 0
    )
    run(
        "missing files",
        DOC,
        COMMON,
        {},
        question="Read my bill",
        intent="DOCUMENT_EXTRACTION",
        field="documents",
    )
    run(
        "blank scan",
        DOC,
        COMMON + " extract",
        {},
        question="Read my bill",
        intent="DOCUMENT_EXTRACTION",
        files=[pdf("")],
        field="documents",
    )
    a = run("invoice", OK, FILES + MATH + " explain", {}, files=[BILL])
    assert (
        a["totals"]["gross"] == 5012179
        and a["case_id"] != v["case_id"]
        and not a.get("scenario")
    )
    run("duplicate", DOC, FILES, {}, files=[BILL, BILL], field="documents")
    b = run("contradiction", DOC, FILES, {}, files=[BILL, LEFT], field="documents")
    run(
        "replacement",
        OK,
        FILES + MATH + " explain",
        {},
        files=[BILL, RIGHT],
        key=b["case_id"],
        rev=0,
    )
    run(
        "unavailable model", STOP, COMMON + " plan plan plan", mode="live", consent=True
    )

    async def bad(*args, **kw):
        raise ValueError("Invalid synthetic response")

    with monkeypatch.context() as patch:
        patch.setattr(workflow.Gemini, "generate", bad)
        run(
            "invalid model", STOP, COMMON + " plan plan plan", mode="live", consent=True
        )
    original = benefits.estimate
    for recover in (False, True):
        calls = []

        def corrupt(*args, calls=calls, recover=recover):
            real = original(*args)
            calls.append(1)
            return (
                real
                if recover and len(calls) > 1
                else real.model_copy(update={"primary": 1})
            )

        with monkeypatch.context() as patch:
            patch.setattr(benefits, "estimate", corrupt)
            run(
                "repair" if recover else "corrupt",
                OK if recover else STOP,
                FULL + MATH if recover else INS + MATH * 3,
            )
    last = run("cancel", ASK, INS, row(gross=None), field="bill")
    cancel(UUID(last["case_id"]), db)
    assert db.snapshot(last["case_id"])["status"] == "CANCELLED"
    db.conn.close()
    n = len(results)
    ok, route, tools, extra, total, ms, want, _release, asked, answered = map(
        sum, zip(*results.values())
    )
    false = sum(r[7] and not r[6] for r in results.values())
    missed = sum(r[6] and not r[7] for r in results.values())
    print(
        f"runs={n} outcomes={ok} routes={route} tools={tools} extra={extra}/{total} avg={total / n:.2f} ms={ms / n:.1f} false_release={false}/{n - want} incorrect_hold={missed}/{want} clarifications={asked - (n - answered)}/{asked} recovery={sum(results[k][0] for k in ['repair', 'restart resume', 'replacement'])}/3"
    )
    assert ok == route == tools == answered == n and not (false or missed)
