"""Evidence checks run before arithmetic. All findings prevent release."""

import re
from datetime import date

from .benefits import Bill, Plan, order
from .insurers import NAMES, Lookup
from .intake import clinical_issues
from .intent import (
    bill_amounts,
    expense_clauses,
    household_expenses,
    interpret,
)
from .planning import Entry, Finding, Request


def site_evidence(records, member=""):
    return [
        member + " / " + r["kind"] + " / " + site
        for r in records
        for f in r["fields"]
        if f["field"] in {"site", "procedure", "findings", "diagnosis", "service"}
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


def grouped_records(view):
    records = view.get("records") or []
    if not view.get("document_groups"):
        return (
            [records]
            if len(view.get("resolved") or []) <= 1
            else [[] for _ in view["resolved"]]
        )
    return [
        [r for r in records if r["document"] in ids] for ids in view["document_groups"]
    ]


def required_sites(view):
    return [
        site
        for row, group in zip(view["resolved"], grouped_records(view))
        for site in site_evidence(group, row["member_id"])
    ]


def missing_fields(records):
    needs = []
    if not any(values(records, k) for k in ("net", "gross", "estimate")):
        needs.append("invoice or cost estimate")
    if not (values(records, "diagnosis") or values(records, "findings")):
        needs.append("clinical report with findings or diagnosis")
    for field, label in (("patient", "patient name"), ("procedure", "treatment")):
        if not values(records, field):
            needs.append(label + " in the records")
    return needs


def checklist(view):
    rows = view.get("resolved") or []
    if len(rows) <= 1:
        return missing_fields(view.get("records") or [])
    return [
        f"{row['member_id'] or ('Member ' + str(i + 1))} · {need}"
        for i, (row, group) in enumerate(zip(rows, grouped_records(view), strict=True))
        for need in missing_fields(group)
    ]


def evidence_lines(records, codes):
    for r in records:
        number = r["document"]
        for fact in r["fields"]:
            if fact["field"] in {
                "diagnosis",
                "findings",
                "site",
                "code",
                "service",
                "procedure",
            }:
                yield f"Document {number} p. {fact['page']} · “{fact['quote']}”"
        for c in codes:
            if c["document"] == number:
                yield f"Review only · {c['system']} {c['code']} · {c['source']} ({c['version']}) · Document {number} p. {c['page']}"


def resolve(req, records):
    return resolve_all(req, records)[:2]


def resolve_all(req, records):
    rows = list(req.entries)
    if not records:
        return rows, [], [[] for _ in rows]
    ids = list(
        dict.fromkeys(
            f["value"] for r in records for f in r["fields"] if f["field"] == "member"
        )
    )
    if (
        len(ids) > 1
        and rows == [Entry()]
        and len(ids) <= 6
        and all(0 < len(m) <= 24 for m in ids)
    ):
        rows = [Entry(member_id=m) for m in ids]
    elif len(rows) > 1 and len(ids) == len(rows) and any(not r.member_id for r in rows):
        # A question-only case can acquire labelled bills on a later revision.
        # Bind each missing ID only by a unique match of both treatment and amount.
        anchors = {}
        for m in ids:
            group = [r for r in records if values([r], "member") == {m}]
            (evidence,), problems = resolve_one(Entry(), group)
            if not problems and evidence.bill:
                anchors[m] = (evidence, group)
        for i, row in enumerate(rows):
            if row.member_id or not row.bill or not row.treatment:
                continue
            candidates = [
                evidence
                for evidence, group in anchors.values()
                if evidence.bill.gross == row.bill.gross
                and matches_treatment(row.treatment, evidence, group)
            ]
            if len(candidates) == 1:
                evidence = candidates[0]
                rows[i] = row.model_copy(
                    update={
                        "member_id": evidence.member_id,
                        "treatment": evidence.treatment,
                    }
                )
    groups = [[] for _ in rows]
    issues = []
    if len(rows) == 1:
        groups[0] = records
    else:
        members = [row.member_id for row in rows]
        # An unlabelled report may join only by an exact, unique directory
        # name among explicitly supplied IDs. Never infer an ID from order.
        for r in records:
            explicit = values([r], "member")
            names = {v.casefold() for v in values([r], "patient")}
            matches = [
                i
                for i, m in enumerate(members)
                if m
                and (
                    explicit == {m}
                    if explicit
                    else m in NAMES and names == {NAMES[m].casefold()}
                )
            ]
            if len(matches) != 1:
                issues.append(
                    issue(
                        "documents",
                        f"Document {r['document']} needs one matching member ID.",
                        "REQUEST_DOCUMENT",
                        r["document"],
                    )
                )
            else:
                groups[matches[0]].append(r)
    resolved = []
    for row, group in zip(rows, groups, strict=True):
        result, problems = resolve_one(row, group)
        resolved.extend(result)
        issues.extend(problems)
    return resolved, issues, groups


def resolve_one(row, records):
    rows = [row]
    problems = [
        issue("documents", reason, "REQUEST_DOCUMENT")
        for reason in clinical_issues(
            (f["field"], f["value"]) for r in records for f in r["fields"]
        )
    ]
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


def matches_treatment(term, row, group):
    if term.casefold() == row.treatment.casefold():
        return True
    return (
        term.casefold() == "knee surgery"
        and row.treatment.casefold() == "acl reconstruction"
        and bool(values(group, "procedure"))
        and any(
            "knee" in fact.casefold()
            for k in ("findings", "diagnosis", "site")
            for fact in values(group, k)
        )
    )


def assess(s):
    req = Request.model_validate(s["request"])
    plan = s["plan"]
    actions = plan["actions"]
    records = s["records"]
    rows, issues, groups = resolve_all(req, records)
    sites = [
        site
        for row, group in zip(rows, groups)
        for site in site_evidence(group, row.member_id)
    ]
    if set(s.get("required_sites", [])) - set(sites):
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
        for clause in expense_clauses(req.question):
            ids = set(re.findall(r"\bM\d{3}\b", clause.upper()))
            terms = interpret(clause).treatments
            if ids and (
                ids - {r.member_id for r in rows}
                or (
                    terms
                    and (
                        len(ids) != 1
                        or any(
                            not any(
                                r.member_id in ids and matches_treatment(t, r, g)
                                for r, g in zip(rows, groups)
                            )
                            for t in terms
                        )
                    )
                )
            ):
                issues.append(
                    issue(
                        "member_id",
                        "Check which treatment belongs to each ID in the question.",
                    )
                )
                break
        for term in interpret(req.question).treatments:
            if not any(matches_treatment(term, r, g) for r, g in zip(rows, groups)):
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
    if "draft" in actions:
        for i, (row, group) in enumerate(zip(rows, groups)):
            if needs := missing_fields(group):
                label = row.member_id or f"Member {i + 1}"
                issues.append(
                    issue(
                        "documents",
                        f"{label} needs " + ", ".join(needs) + " for a draft.",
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
                "code",
                "No documented code or matching reference. For physiotherapy, include the service, purpose and duration or evaluation complexity.",
                "REQUEST_DOCUMENT",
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
                        f"Member {i + 1} needs an ID to verify both schedules."
                        + (f" Treatment is {row.treatment}." if row.treatment else ""),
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
                        for v in values(groups[i], "patient")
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
                for v in values(groups[i], "policy_number")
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
            invalid = re.search(
                r"(?<!\d)(?:[-−]\s*(?:₹|inr|rs\.?)?|(?:₹|inr|rs\.?)\s*[-−])\s*\d",
                req.question,
                re.IGNORECASE,
            )
            try:
                amounts = bill_amounts(req.question)
            except ValueError:
                amounts = []
                invalid = True
            if amounts and len(amounts) > 1:
                pairs = household_expenses(req.question)
                if not pairs and interpret(req.question).treatments:
                    invalid = True
                remaining = list(zip(rows, groups))
                for item in pairs:
                    matched = [
                        i
                        for i, (row, group) in enumerate(remaining)
                        if row.bill
                        and row.bill.gross == item["paise"]
                        and (
                            not item["member_id"] or row.member_id == item["member_id"]
                        )
                        and matches_treatment(item["treatment"], row, group)
                    ]
                    if len(matched) != 1:
                        invalid = True
                        break
                    remaining.pop(matched[0])
            if invalid or (
                amounts
                and sorted(amounts) != sorted(r.bill.gross for r in rows if r.bill)
            ):
                issues.append(
                    issue("bill", "Check question amounts against the entered bills.")
                )
    return {
        "document_groups": [[r["document"] for r in group] for group in groups],
        "resolved": [r.model_dump(mode="json") for r in rows],
        "findings": [
            dict(item, id=f"R{s['revision']}-{i + 1}") for i, item in enumerate(issues)
        ],
    }


def describe(ledger):
    def money(n):
        digits = str(n // 100)
        groups = [digits[-3:]]
        for i in range(len(digits) - 3, 0, -2):
            groups.insert(0, digits[max(i - 2, 0) : i])
        return "INR " + ",".join(groups) + f".{n % 100:02d}"

    a, b = ledger["first"], ledger["second"]
    return (
        f"From {money(ledger['eligible'])} eligible, {a['terms']['provider'].title()} pays first as the employee plan. "
        f"It contributes {money(ledger['primary'])}. The dependent plan {b['terms']['provider'].title()} pays the smaller of "
        f"{money(b['normal'])} standalone and {money(ledger['balance'])} remaining, or {money(ledger['secondary'])}. "
        f"Your share including non-covered items is {money(ledger['patient'])}. Advances affect settlement only."
    )
