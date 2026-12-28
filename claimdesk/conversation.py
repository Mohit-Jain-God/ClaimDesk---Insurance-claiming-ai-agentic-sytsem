"""Bounded follow-ups. Only reviewed data and literal user inputs enter calculations."""

import asyncio
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field

from .benefits import Bill, Contract, Ledger, Money, Plan
from .insurers import LABEL
from .intent import AMOUNT, bill_amounts, household_expenses, interpret, normalize
from .planning import Entry
from .provider import Config, Gemini, Strict
from .review import checklist, describe, grouped_records, missing_fields, values


class Change(Contract):
    member: str = Field(default="", max_length=24)
    gross: Money | None = None
    increase: int | None = Field(default=None, ge=1, le=500, strict=True)
    payer: Literal["first", "second"] = "first"
    remaining: Money | None = None
    deductible: Money | None = None
    sublimit: Money | None = None
    coinsurance_bps: int | None = Field(default=None, ge=0, le=10000, strict=True)
    primary_only: bool = False


class Turn(Contract):
    text: str = Field(min_length=1, max_length=500)
    revision: int = Field(ge=0, strict=True)
    turn: int = Field(ge=0, le=200, strict=True)
    member: str = Field(default="", max_length=24)
    change: Change | None = None
    live: bool = False
    consent: bool = False
    edition: str = Field(default="", pattern="^([a-f0-9]{64})?$")


class Topic(Strict):
    focus: Literal["cost", "order", "deductible", "documents", "policy", "clarify"]


def inr(n):
    digits = str(abs(n) // 100)
    groups = [digits[-3:]]
    for i in range(len(digits) - 3, 0, -2):
        groups.insert(0, digits[max(i - 2, 0) : i])
    return (
        ("−" if n < 0 else "")
        + "₹"
        + ",".join(groups)
        + (f".{abs(n) % 100:02}" if n % 100 else "")
    )


def totals(ledgers):
    gross = sum(x["bill"]["gross"] for x in ledgers)
    primary, secondary, eligible, patient = (
        sum(x[key] for x in ledgers)
        for key in ("primary", "secondary", "eligible", "patient")
    )
    insured = primary + secondary
    return {
        "gross": gross,
        "eligible_patient": [x["balance"] - x["secondary"] for x in ledgers],
        "eligible": eligible,
        "primary": primary,
        "secondary": secondary,
        "patient": patient,
        "insured": insured,
        "coverage": str(
            (Decimal(100) * insured / gross).quantize(
                Decimal(".01"), rounding=ROUND_HALF_UP
            )
        )
        if gross
        else "—",
        "providers": {
            name: sum(
                x[pay]
                for x in ledgers
                for side, pay in (("first", "primary"), ("second", "secondary"))
                if x[side]["terms"]["provider"] == code
            )
            for code, name in LABEL.items()
        },
    }


def details(view):
    ledgers = view.get("output", {}).get("ledgers", [])
    options = []
    for i, (ledger, group) in enumerate(zip(ledgers, grouped_records(view))):
        member = ledger["first"]["terms"]["member_id"]
        missing = missing_fields(group)
        options.append(
            {
                "member": member,
                "patient": view["sources"][i][0]["patient"],
                "documents": [r["document"] for r in group],
                "needed": missing,
                "reimbursement": bool(
                    not missing and (values(group, "net") or values(group, "gross"))
                ),
            }
        )
    return {
        "totals": totals(ledgers) if ledgers else None,
        "needed": checklist(view),
        "draft_options": options,
        "letters": any(not o["needed"] for o in options),
        "reimbursement": any(o["reimbursement"] for o in options),
    }


def literal(text):
    matches = [m[0] for m in AMOUNT.finditer(text)]
    if not matches:
        matches = re.findall(r"(?<![\w.,])\d[\d,]*(?:\.\d+)?(?![\w%])", text)
    if len(matches) != 1 or re.search(
        r"-\s*(?:₹|inr|rs\.?)?\s*\d", text, re.IGNORECASE
    ):
        return None
    return normalize(matches[0])


def fill(req, text, *, has_documents=False):
    if len(req.entries) > 1:
        if not req.note:
            return req
        rows = list(req.entries)
        assignments = {}
        for part in re.split(r"[,;]|\band\b", text, flags=re.IGNORECASE):
            ids = re.findall(r"\bM\d{3}\b", part.upper())
            matches = [
                i
                for i, r in enumerate(rows)
                if r.treatment
                and re.search(
                    r"\b" + re.escape(r.treatment) + r"\b", part, re.IGNORECASE
                )
            ]
            if not ids:
                continue
            if len(matches) != 1 or len(ids) != 1:
                return req
            index = matches[0]
            if (assignments.get(index) or rows[index].member_id or ids[0]) != ids[0]:
                return req
            assignments[index] = ids[0]
        for index, member in assignments.items():
            rows[index] = rows[index].model_copy(update={"member_id": member})
        return req.model_copy(update={"entries": rows})
    if req.entries == [Entry()] and len(bill_amounts(text)) > 1:
        if has_documents:
            return req
        expenses = household_expenses(text)
        if expenses:
            return req.model_copy(
                update={
                    "entries": [
                        Entry(
                            member_id=e["member_id"],
                            treatment=e["treatment"],
                            bill=Bill(gross=e["paise"]),
                        )
                        for e in expenses
                    ]
                }
            )
        return req
    row = req.entries[0]
    hints = interpret(text)
    update = {}
    for field, terms in (
        ("member_id", re.findall(r"\bM\d{3}\b", text.upper())),
        ("schedule", re.findall(r"\bS\d{3}\b", text.upper())),
        ("treatment", hints.treatments),
    ):
        if len(terms) == 1 and not getattr(row, field):
            update[field] = terms[0]
    if (
        not row.bill
        and re.search(
            r"\b(bill|estimate|costs?|invoice|amount|costing|total)\b",
            text,
            re.IGNORECASE,
        )
        and not re.search(
            r"what if|deductible|cover|limit|percent|%|\d{4}-\d", text, re.IGNORECASE
        )
    ):
        amount = literal(text)
        if amount:
            update["bill"] = Bill(gross=amount)
    return req.model_copy(update={"entries": [row.model_copy(update=update)]})


def simulate(flow, view, change):
    original = view["output"]["ledgers"]
    index = next(
        (
            i
            for i, x in enumerate(original)
            if x["first"]["terms"]["member_id"] == change.member
        ),
        None,
    )
    if index is None:
        raise ValueError("Choose a member in this analysis.")
    source = Ledger.model_validate(original[index])
    bill = source.bill
    if change.increase is not None and change.gross is not None:
        raise ValueError("Use a bill or a percentage increase.")
    gross = change.gross
    if change.increase:
        gross = (bill.gross * (100 + change.increase) + 50) // 100
    if change.primary_only and change.payer == "second":
        raise ValueError("Choose the primary plan for a single-plan comparison.")
    if (
        all(
            getattr(change, k) is None
            for k in (
                "gross",
                "increase",
                "remaining",
                "deductible",
                "sublimit",
                "coinsurance_bps",
            )
        )
        and not change.primary_only
    ):
        raise ValueError("Enter a change first.")
    if gross is not None:
        bill = Bill.model_validate({**bill.model_dump(), "gross": gross})
    plans = []
    for key in ("first", "second"):
        p = getattr(source, key).terms.model_dump()
        if key == change.payer:
            if change.remaining is not None:
                p["limit"] = p["used"] + change.remaining
            if change.deductible is not None:
                p["deductible"] = p["deductible_used"] + change.deductible
            for field in ("sublimit", "coinsurance_bps"):
                if getattr(change, field) is not None:
                    p[field] = getattr(change, field)
        if key == "second" and change.primary_only:
            p["used"] = p["limit"]
        plans.append(Plan.model_validate(p))
    args = {"bill": bill, "plans": plans}
    changed = flow.call(view, "COB", "estimate", **args)
    flow.call(view, "Critic", "reconcile", ledger=changed, **args)
    results = list(original)
    results[index] = changed
    summary = totals(results)
    return {
        "ledgers": results,
        "totals": summary,
        "change": change.model_dump(exclude_none=True),
        "difference": summary["patient"] - totals(original)["patient"],
        "explanation": describe(changed),
    }


def education(q):
    if "deductible" in q:
        return "A deductible is an amount you pay before a plan starts sharing eligible costs. In this demo each plan applies its own remaining deductible to the original eligible bill."
    if "coinsurance" in q:
        return "Coinsurance is your percentage of eligible costs. Here it applies after the deductible and fixed copay."
    if "copay" in q or "co-pay" in q:
        return "A copay is a fixed contribution. The demo subtracts it after the deductible and before coinsurance."
    return "Coordination of benefits determines which plan pays first. In campus-v1 the employee plan goes first. The dependent plan pays up to its independent benefit or the unpaid eligible balance, whichever is smaller. Actual policies require verified terms."


def initial(view):
    if view.get("findings"):
        return " ".join(dict.fromkeys(f["reason"] for f in view["findings"]))
    if view["plan"]["reason"] == "General education only":
        return "General information · " + education(view["request"]["question"].lower())
    if view.get("clauses"):
        return view["clauses"]["conclusion"] + " Review the cited wording below."
    if view["totals"]:
        t = view["totals"]
        return f"Your estimated share is {inr(t['patient'])} on {inr(t['gross'])} of bills. The plans together contribute {inr(t['insured'])} under campus-v1. This is a simulation."
    if view["output"]["orders"]:
        return " ".join(
            f"{o['primary']} goes first, then {o['secondary']}. {o['reason']}"
            for o in view["output"]["orders"]
        )
    return "Review the extracted evidence. " + (
        "Still needed for letters: " + ", ".join(view["needed"])
        if view["needed"]
        else "The demo checklist is complete."
    )


def answer(flow, v, turn):
    q = turn.text.casefold()
    scenario = v["scenario"]
    out = v.get("output", {})
    entries = (scenario or out).get("ledgers", [])
    msg = {"question": turn.text, "revision": turn.revision, "mode": "local"}

    def reply(text, **extras):
        return dict(msg, answer=text, **extras), scenario

    focus = ""
    if turn.live:
        if not turn.consent:
            raise ValueError("Consent is required.")

        def classify():
            return asyncio.run(
                Gemini(Config.environment()).generate(
                    "follow_up",
                    json.dumps(
                        {
                            "question": turn.text,
                            "has_result": bool(entries),
                            "hypothetical": bool(scenario),
                        }
                    ),
                    Topic,
                    consent=True,
                )
            )

        topic, trace = flow.call(v, "Supervisor", "follow_up", classify)
        focus = topic.focus
        msg.update(mode="live", trace=trace)
    if re.search("previous analysis|analysis history|my analyses", q):
        return reply("Open My Analyses to choose a saved conversation.", link="history")
    if re.search(
        r"(?:restore|back to|use|show|return to).*original|reset scenario|undo scenario",
        q,
    ):
        scenario = None
        return reply(
            "The original calculation is active."
            if entries
            else "There is no calculation to restore."
        )
    if turn.edition or (v["request"]["edition"] and not entries):
        edition = turn.edition or v["request"]["edition"]
        result = flow.call(
            v, "Insurance", "clauses", edition=edition, question=turn.text
        )
        if not result["evidence"] or any(
            c["document"] != edition or not c["citation_verified"]
            for c in result["evidence"]
        ):
            return reply("I couldn't verify a matching passage in this edition.")
        return reply(result["conclusion"], clauses=result)
    if (
        re.search(r"missing|upload|documents?|letters?|pre.?auth|draft", q)
        or focus == "documents"
    ):
        return reply(
            (
                "For a request letter, add "
                + ", ".join(v["needed"])
                + ". Select Edit details to attach a complete evidence set."
                if v["needed"]
                else "The evidence checklist is complete. Review the English drafts in Generated outputs."
            ),
            link="outputs" if entries else "evidence",
        )
    if not entries:
        if re.search(r"what is (a |an )|how does", q):
            return (
                reply("General information · " + education(q))
                if re.search("deductible|coinsurance|copay|coordination", q)
                else reply(
                    "Please specify a supported benefit or select a policy edition."
                )
            )
        if v.get("findings"):
            return reply(initial(v) + " Correct the highlighted fields to resume.")
        if out.get("orders") and re.search("first|pays|order|priority", q):
            return reply(initial(v), link="policy")
        if out.get("orders") and "deductible" in q:
            return reply(
                " ".join(
                    f"{p['patient']} · {p['issuer']} has {inr(p['terms']['deductible'] - p['terms']['deductible_used'])} remaining before this bill."
                    for group in v["sources"]
                    for p in group
                ),
                link="policy",
            )
        return reply(
            "For an estimate, select Edit details and provide a member, treatment and bill. For wording, select a specific policy edition.",
            link="edit",
        )
    if re.search(r"room rent|ambulance|dental|maternity|pharmacy|implant|opd", q):
        return reply(
            "Select the applicable wording edition. The demo schedules cannot verify this benefit."
        )
    ids = [x["first"]["terms"]["member_id"] for x in entries]
    mentioned = [
        m
        for i, m in enumerate(ids)
        if re.search(
            r"\b(?:"
            + re.escape(m)
            + "|"
            + re.escape(v["sources"][i][0]["patient"])
            + r")\b",
            q,
            re.IGNORECASE,
        )
    ]
    if (
        len(mentioned) > 1
        or (turn.member and mentioned and turn.member not in mentioned)
        or set(re.findall(r"\bM\d{3}\b", q.upper())) - set(ids)
    ):
        return reply("Please select one matching patient in this case.")
    member = (
        mentioned
        or [
            turn.member
            or (turn.change and turn.change.member)
            or (ids[0] if len(ids) == 1 else "")
        ]
    )[0]
    if not member and not re.search(
        "combined|household|everyone|total|another|other patient", q
    ):
        context = next(
            (m for m in reversed(v["messages"]) if m.get("member") or m.get("totals")),
            {},
        )
        member = context.get("member", "")
    if (
        not member
        and re.search("combined|household|total|everyone", q)
        and not turn.change
        and not re.search("what if|suppose", q)
    ):
        t = totals(entries)
        return reply(
            f"Across the household the estimated bill is {inr(t['gross'])} and your share is {inr(t['patient'])}.",
            totals=t,
        )
    if member not in ids:
        return reply(
            "Which patient do you mean? Choose one above the question and ask again."
        )
    index = ids.index(member)
    msg["member"] = member
    if turn.change or re.search(
        r"what if|suppose|only .*polic|only .*primary|increases? by", q
    ):
        change = turn.change
        if not change:
            options = {
                "member": member,
                "payer": "second" if "second" in q else "first",
            }
            if re.search(
                r"[-−]\s*\d|\d\.\d+\s*%|decrease|reduce by|only (?:the |my )?second|switch .*first",
                q,
            ):
                return reply(
                    "Enter the new bill or limit in Compare scenarios. Only employee-first comparisons are available.",
                    link="compare",
                )
            percent = re.search(r"\b(\d{1,3})\s*%", q)
            if re.search("only (one|my primary|the primary|primary)|one policy", q):
                options.update(primary_only=True, payer="first")
            elif "deductible" in q and re.search("satisfied|met|paid", q):
                options["deductible"] = 0
            elif percent and "coinsurance" in q:
                options["coinsurance_bps"] = int(percent[1]) * 100
            elif percent and "increase" in q:
                options["increase"] = int(percent[1])
            elif not percent and (amount := literal(q)) is not None:
                key = (
                    "deductible"
                    if "deductible" in q
                    else "sublimit"
                    if "limit" in q
                    else "remaining"
                    if "cover" in q
                    else "gross"
                )
                options[key] = amount
            else:
                return reply(
                    "Choose an amount and assumption in Compare scenarios.",
                    link="compare",
                )
            change = Change.model_validate(options)
        if change.member != member:
            raise ValueError("Check the patient selection.")
        scenario = simulate(flow, v, change)
        return reply(
            f"Hypothetical · Change in total patient share {inr(scenario['difference'])}. "
            + scenario["explanation"],
            totals=scenario["totals"],
            link="compare",
        )
    x = entries[index]
    a, b = x["first"], x["second"]
    name = v["sources"][index][0]["patient"]
    prefix = ("Hypothetical · " if scenario else "Estimate · ") + name + " · "
    if "paid more" in q or "pays more" in q:
        if x["primary"] == x["secondary"]:
            comparison = "Both plans contribute the same amount."
        else:
            higher = a if x["primary"] > x["secondary"] else b
            comparison = LABEL[higher["terms"]["provider"]] + " contributes more."
        return reply(prefix + comparison + " " + describe(x), link="financial")
    if "waiting period" in q:
        return reply(
            prefix
            + "Campus-v1 T1 has a 30-day initial waiting period, through 30 January 2026.",
            link="policy",
        )
    if re.search(r"correct|actually|wrong|update|replace|changed", q):
        return reply(
            "Use Edit details to update the original. A new verification is required.",
            link="edit",
        )
    if "hindi" in q or "marathi" in q:
        from .speech import script

        return reply(
            prefix
            + script(totals([x]), "hi" if "hindi" in q else "mr", bool(v["needed"]))
        )
    if "deductible" in q or focus == "deductible":
        return reply(
            prefix
            + " ".join(
                f"{LABEL[z['terms']['provider']]} has {inr(z['deductible_after'])} left after applying {inr(z['deductible_applied'])} in its standalone calculation."
                for z in (a, b)
            ),
            link="financial",
        )
    if (
        re.search("clause|excluded|exclusion|cover|policy terms", q)
        or focus == "policy"
    ):
        return reply(
            prefix
            + f"Campus-v1 T1 lists {v['resolved'][index]['treatment']} as active for this simulation. B2 sets the service limits shown in the breakdown. Excluded charges are {inr(x['bill']['excluded'])}. A limit is distinct from an exclusion. No other treatment or product is confirmed.",
            link="policy",
        )
    if re.search(
        "pay|paid|contribut|share|owe|why|cost|bill|more|less|first|second|insur|remaining|breakdown|both",
        q,
    ) or focus in ("cost", "order"):
        reason = (
            "The unpaid eligible balance limits the second payment."
            if x["balance"] < b["normal"]
            else "The second plan is limited by its standalone benefit."
        )
        if (
            scenario
            and scenario["change"].get("primary_only")
            and scenario["change"]["member"] == member
        ):
            reason = "The comparison removes secondary cover."
        return reply(
            prefix
            + f"{LABEL[a['terms']['provider']]} contributes {inr(x['primary'])} first under the employee rule. That leaves {inr(x['balance'])} eligible. {LABEL[b['terms']['provider']]} contributes {inr(x['secondary'])} from a standalone benefit of {inr(b['normal'])}. {reason} Your estimated share is {inr(x['patient'])}, including non-covered charges.",
            link="financial",
        )
    return reply(
        "I can explain your estimate, look up a selected policy, list missing records or compare a different bill."
    )
