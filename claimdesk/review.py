"""Evidence checks run before arithmetic. All findings prevent release."""

import re
from datetime import date

from .benefits import Bill, Plan, order
from .insurers import Lookup
from .intent import AMOUNT, interpret, normalize
from .planning import Entry, Finding, Request


def site_evidence(records):
    return [
        r["kind"] + " / " + site
        for r in records
        for f in r["fields"]
        if f["field"] in {"site", "procedure", "findings", "diagnosis"}
        for site in re.findall(
            r"\b(?:left|right)\s+(knee|hip|shoulder|ankle|arm|leg)\b",
            f["quote"].lower(),
        )
    ]


def issue(field, reason, action="ASK_USER", doc=None, evidence=None):
    finding = Finding(
        category="document" if doc or field == "documents" else "verification",
        field=field,
        reason=reason,
        action=action,
        document=doc,
        evidence=evidence or [],
        automatic=action == "RECALCULATE",
    )
    return finding.model_dump()


def values(records, key):
    return {f["value"] for r in records for f in r["fields"] if f["field"] == key}


def resolve(req, records):
    rows = list(req.entries)
    problems = []
    if not records:
        return rows, problems
    if len(rows) != 1:
        return rows, [
            issue(
                "documents",
                "Use a single member for document matching.",
                "REQUEST_DOCUMENT",
            )
        ]
    row = rows[0]
    changes = {}
    amounts = []
    for r in records:
        ref = [f"Document {r['document']} p. {f['page']}" for f in r["fields"]]
        for reason in r["issues"]:
            problems.append(
                issue(
                    "documents",
                    reason,
                    "REQUEST_DOCUMENT",
                    r["document"],
                    sorted(set(ref)),
                )
            )
        money = {f["field"]: f["paise"] for f in r["fields"] if f["paise"] is not None}
        if "estimate" in money and ("net" in money or "gross" in money):
            problems.append(
                issue(
                    "bill",
                    "Separate estimates from final invoices.",
                    "REQUEST_DOCUMENT",
                    r["document"],
                )
            )
        if "net" in money:
            amounts.append(money["net"])
        elif "estimate" in money:
            amounts.append(money["estimate"])
        elif "gross" in money:
            amounts.append(
                money["gross"] + money.get("tax", 0) - money.get("discount", 0)
            )
        if len({str(item) for item in r["items"]}) != len(r["items"]):
            problems.append(
                issue(
                    "documents",
                    "Repeated line item. Verify the source.",
                    "REQUEST_DOCUMENT",
                    r["document"],
                )
            )
    for field, key in [
        ("member_id", "member"),
        ("treatment", "procedure"),
        ("service_date", "procedure_date"),
    ]:
        facts = values(records, key)
        if key == "procedure_date" and not facts and not row.service_date:
            facts = values(records, "admission") or values(records, "invoice_date")
        if not facts:
            continue
        val = next(iter(facts))
        if (
            len(facts) > 1
            or getattr(row, field)
            and str(getattr(row, field)).casefold() != val.casefold()
        ):
            problems.append(
                issue(
                    field,
                    "Provided details contradict the source. Correct the entry or evidence.",
                    "REQUEST_DOCUMENT",
                )
            )
        elif field == "service_date":
            try:
                changes[field] = date.fromisoformat(val)
            except ValueError:
                problems.append(
                    issue(field, "Check treatment date.", "REQUEST_DOCUMENT")
                )
        else:
            changes[field] = val
    if len(amounts) > 1:
        problems.append(
            issue(
                "documents",
                "Multiple bill totals. Supply one bill per estimate.",
                "REQUEST_DOCUMENT",
            )
        )
    elif amounts:
        advances = [
            f["paise"]
            for r in records
            for f in r["fields"]
            if f["field"] == "advance" and f["paise"] is not None
        ]
        if row.bill and (
            row.bill.gross != amounts[0] or advances and row.bill.advance != advances[0]
        ):
            problems.append(
                issue(
                    "bill",
                    "Amount or advance conflicts with evidence. Verify the original.",
                )
            )
        elif not row.bill:
            try:
                changes["bill"] = Bill(gross=amounts[0], advance=sum(advances))
            except ValueError:
                problems.append(
                    issue("bill", "Inconsistent expenses.", "REQUEST_DOCUMENT")
                )
    try:
        rows = [Entry.model_validate({**row.model_dump(), **changes})]
    except ValueError:
        problems.append(issue("documents", "Invalid field format.", "REQUEST_DOCUMENT"))
    return rows, problems


def query(row):
    return Lookup(
        member_id=row.member_id,
        treatment=row.treatment,
        service_date=row.service_date or date(2026, 6, 1),
        schedule=row.schedule,
    )


def assess(s):
    req = Request.model_validate(s["request"])
    plan = s["plan"]
    actions = plan["actions"]
    records = s["records"]
    rows, issues = resolve(req, records)
    if set(s.get("required_sites", [])) - set(site_evidence(records)):
        issues.append(
            issue(
                "documents",
                "Replace all conflicting sources with corrected clinical site evidence.",
                "REQUEST_DOCUMENT",
            )
        )
    if not req.edition and re.search(
        r"room rent|ambulance|dental|maternity|pharmacy|implant|opd",
        req.question,
        re.IGNORECASE,
    ):
        issues.append(
            issue(
                "edition",
                "No matching campus clause. Select the applicable policy edition.",
                "ASK_USER",
            )
        )
    if "insurance" in actions:
        for term in interpret(req.question).treatments:
            if not any(term.casefold() == r.treatment.casefold() for r in rows):
                issues.append(
                    issue(
                        "treatment",
                        "Check the treatment named in the question against the member details.",
                    )
                )
    issues.extend(s.get("failures", []))
    if not actions or set(plan["intents"]) <= {"UNSUPPORTED_REQUEST", "CLARIFICATION"}:
        issues.append(
            issue("question", "Specify an insurance, cost or document question.")
        )
    if "documents" in actions and not records:
        issues.append(
            issue("documents", "Supply labelled records.", "REQUEST_DOCUMENT")
        )
    if "draft" in actions and (
        not values(records, "procedure")
        or not (values(records, "findings") or values(records, "diagnosis"))
        or not values(records, "patient")
    ):
        issues.append(
            issue(
                "documents",
                "A named treatment and clinical report are required for a draft.",
                "REQUEST_DOCUMENT",
            )
        )
    if (
        "PROCEDURE_CODE_QUERY" in plan["intents"]
        and not values(records, "code")
        and not s.get("codes")
    ):
        issues.append(
            issue(
                "code", "No documented code or matching reference.", "REQUEST_DOCUMENT"
            )
        )
    if "MEDICAL_INFORMATION_QUERY" in plan["intents"] and not any(
        values(records, k) for k in ["diagnosis", "findings", "symptoms"]
    ):
        issues.append(
            issue("documents", "Supply clinical evidence.", "REQUEST_DOCUMENT")
        )
    if "policy" in actions:
        if "calculate" in actions or "MULTI_POLICY_COORDINATION" in plan["intents"]:
            issues.append(
                issue(
                    "edition",
                    "Wording alone cannot establish payer priority or benefit amounts. Select the campus demo for a synthetic estimate.",
                )
            )
        citations = s.get("clauses", {}).get("evidence", [])
        if not citations or not all(
            c["document"] == req.edition and c["citation_verified"] for c in citations
        ):
            issues.append(
                issue(
                    "edition",
                    "Insufficient evidence in this edition.",
                    "REQUIRE_HUMAN_REVIEW",
                )
            )
    if "insurance" in actions:
        if req.profile != "campus":
            issues.append(
                issue(
                    "profile",
                    "No verified ordering and benefit rules for this profile.",
                    "REQUIRE_HUMAN_REVIEW",
                )
            )
        if len({row.member_id for row in rows if row.member_id}) < sum(
            bool(r.member_id) for r in rows
        ):
            issues.append(
                issue(
                    "member_id",
                    "Group expenses once per person to avoid repeated benefits.",
                )
            )
        for i, row in enumerate(rows):
            if not row.member_id:
                issues.append(
                    issue(
                        "member_id",
                        f"Member {i + 1} needs an ID to verify both schedules.",
                    )
                )
            if not row.treatment and (
                "calculate" in actions or "COVERAGE_VERIFICATION" in plan["intents"]
            ):
                issues.append(
                    issue("treatment", "Enter the treatment to check sublimits.")
                )
            if "calculate" in actions and (not row.bill or not row.bill.gross):
                issues.append(issue("bill", "Confirm the bill total in INR."))
            pair = s["sources"][i]
            if len(pair) != 2:
                if not issues:
                    issues.append(
                        issue("schedule", "Both provider schedules are required.")
                    )
                continue
            for e in pair:
                refs = [e["source"]]
                if (
                    e["terms"]["member_id"] != row.member_id
                    or e["terms"]["policy_id"]
                    != e["terms"]["provider"] + "-" + row.member_id
                    or not e["source"]
                ):
                    issues.append(
                        issue(
                            "member_id",
                            "Provider identity mismatch.",
                            "REQUIRE_HUMAN_REVIEW",
                        )
                    )
                if (
                    any(
                        v.casefold() != e["patient"].casefold()
                        for v in values(records, "patient")
                    )
                    or len({p["patient"] for p in pair}) > 1
                ):
                    issues.append(
                        issue(
                            "patient",
                            "Name differs from membership. Verify the member or replace the report.",
                            "REQUEST_DOCUMENT",
                            evidence=refs,
                        )
                    )
                if e["status"] != "active":
                    field = {
                        "schedule missing": "schedule",
                        "unknown treatment": "treatment",
                    }.get(e["status"], "service_date")
                    issues.append(
                        issue(
                            field,
                            e["issuer"] + " · " + e["status"],
                            "ASK_USER"
                            if field != "service_date"
                            else "REQUIRE_HUMAN_REVIEW",
                            evidence=refs,
                        )
                    )
            if any(
                v not in {p["terms"]["policy_id"] for p in pair}
                for v in values(records, "policy_number")
            ):
                issues.append(
                    issue(
                        "policy_number",
                        "Policy number does not match either plan.",
                        "REQUEST_DOCUMENT",
                    )
                )
            try:
                order([Plan.model_validate(e["terms"]) for e in pair])
            except ValueError:
                issues.append(
                    issue(
                        "relationship",
                        "Conflicting payer relationships. Verify with the issuer.",
                        "REQUIRE_HUMAN_REVIEW",
                    )
                )
        if "calculate" in actions:
            amounts = [normalize(m[0]) for m in AMOUNT.finditer(req.question)]
            if amounts and sorted(amounts) != sorted(
                r.bill.gross for r in rows if r.bill
            ):
                issues.append(
                    issue("bill", "Check question amounts against the entered bills.")
                )
    return {
        "resolved": [r.model_dump(mode="json") for r in rows],
        "findings": [
            dict(item, id=f"R{s['revision']}-{i + 1}") for i, item in enumerate(issues)
        ],
    }


def describe(ledger):
    def money(n):
        return f"INR {n // 100:,}.{n % 100:02d}"

    a, b = ledger["first"], ledger["second"]
    return (
        f"From {money(ledger['eligible'])} eligible, {a['terms']['provider'].title()} pays first as the employee plan. "
        f"It contributes {money(ledger['primary'])}. The dependent plan {b['terms']['provider'].title()} pays the smaller of "
        f"{money(b['normal'])} standalone and {money(ledger['balance'])} remaining, or {money(ledger['secondary'])}. "
        f"Your share including non-covered items is {money(ledger['patient'])}. Advances affect settlement only."
    )
