"""Find general claim instructions independently of a named benefit.

All matches are on chunks reconstructed from the single verified PDF. Quoted
material is displayed as evidence only. No extracted address, phone number or
payment value can become part of an employee reply.
"""

import re

from . import policy

# Each topic can be requested independently or in the same question.
INTENTS = {
    "expenses": (
        r"\b(?:expenses?|expens\w*|costs?|payout|out.of.pocket|how much|reimburs\w*)\b",
        "How much of the hospital expenses and outpatient costs can I recover?",
    ),
    "cashless": (
        r"\b(?:cash\s*less|pre[- ]?auth\w*|network hospital)\b",
        "Do I need hospital approval in advance for cashless treatment?",
    ),
    "documents": (
        r"\b(?:docs?|document\w*|paperwork|papers|receipts?|bills?|submit\w*)\b",
        "Which documents or bills should I submit for reimbursement?",
    ),
    "contact": (
        r"\b(?:contac\w*|helpline|toll.free|call|reach out|whom|phone|email)\b",
        "Who can I speak to for help with the claim?",
    ),
    "exclusions": (
        r"\b(?:exclu\w*|waiting|pre[- ]?existing)\b",
        "Which waiting periods and exclusions apply to a pre-existing condition?",
    ),
}


def plan(case, direct, waiting, route):
    question = case["question"].strip()
    topics = set()
    if question:
        key = case["edition"]
        question_vector = policy.query_vector(key, question)
        for name, (pattern, example) in INTENTS.items():
            score = float(question_vector @ policy.query_vector(key, example))
            if re.search(pattern, question, re.IGNORECASE) or score >= 0.53:
                topics.add(name)
    if not direct or route["kind"] != "clarify":
        topics.add("expenses")
    if not direct and route["kind"] == "clarify":
        topics.add("cashless")
    if route["kind"] == "cashless":
        topics.add("cashless")
        if not re.search(r"reimburs", question, re.IGNORECASE):
            topics.discard("documents")
    if route["kind"] in ("reimbursement", "alternative"):
        topics.update({"documents", "contact"})
        topics.discard("cashless")
    if route["kind"] == "outpatient":
        topics.discard("documents")
        topics.discard("cashless")
    if waiting:
        topics.add("exclusions")
    return [name for name in INTENTS if name in topics]


def excerpt(clause, offset):
    page, label, body = clause
    start = max(0, offset - 65)
    if start and " " in body[max(0, start - 25) : start]:
        start = body.rfind(" ", 0, start) + 1
    return {"page": page, "clause": label, "quote": body[start : start + 420].strip()}


def passage(clauses, pattern):
    """Exact context anchor, never a retrieved contact or benefit from another edition."""
    regex = re.compile(pattern, re.IGNORECASE | re.DOTALL)
    for clause in clauses:
        match = regex.search(clause[2])
        if match:
            return excerpt(clause, match.start())
    return None


def finding(kind, title, message, *sources):
    return {
        "kind": kind,
        "title": title,
        "message": message,
        "sources": [s for s in sources if s],
    }


def expenses(clauses, setting):
    if setting == "daycare":
        daycare = passage(
            clauses,
            r"day[ -]?care procedures cover.{0,230}(?:sum insured|policy schedule)",
        )
        if not daycare:
            return None
        return finding(
            "expenses",
            "Day care benefits",
            "Ask whether the procedure qualifies for day care under your employer’s schedule.",
            daycare,
        )
    inpatient = passage(
        clauses,
        r"\bin[- ]?patient\s+hospitali[sz]ation\s+expenses\b.{0,260}?(?:schedule|sum insured|limit)",
    )
    opd = passage(
        clauses,
        r"\b(?:OPD|out[- ]?patient)\s+benefits?\b.{0,110}?(?:opted|optional|schedule)",
    )
    if setting == "outpatient":
        inpatient = None
    if setting in ("admitted", "planned"):
        opd = None
    if not (inpatient or opd):
        return None
    messages = []
    if inpatient:
        messages.append(
            "The insurer checks why you were admitted, which charges qualify and how much cover remains."
        )
    if opd:
        messages.append(
            "For a clinic visit, ask whether your employer included outpatient cover."
        )
    return finding(
        "expenses", "Which expenses to check", " ".join(messages), inpatient, opd
    )


def initial_wait(clauses):
    source = passage(
        clauses, r"\b\d{1,3}[- ]days?\s+waiting period\b.{0,230}\billness\b"
    )
    if source:
        return finding(
            "initial",
            "Illness waiting period",
            "Ask whether a waiting period applies to this illness. Previous cover or an employer waiver may affect the answer.",
            source,
        )
    return None


def documents(clauses):
    # Avoid using the unrelated optional-cover checklist or an arbitrary bill mention.
    source = passage(
        clauses,
        r"(?:claim\s+documents|documents required|documents to be submitted).{0,275}?(?:discharge summary|final bill|payment receipts?)",
    )
    if not source:
        return None
    # A continuation may be on the next PDF page.
    nearby = [c for c in clauses if source["page"] <= c[0] <= source["page"] + 1]
    # The PDF table is longer than one excerpt. Cite the rows separately.
    rows = passage(
        [c for c in nearby if c[0] == source["page"] and source["quote"] in c[2]],
        r"discharge summary.{0,130}final bill.{0,180}receipts?",
    )
    if rows == source:
        rows = None
    continuation = passage(nearby, r"\bKYC\s+documents\b.{0,90}?\bbank details\b")
    names = {
        "discharge summary": r"discharge\s+summary",
        "final bill": r"final\s+bill",
        "bill breakdown": r"break[- ]?up of the hospital bill|itemi[sz]ed bill",
        "payment receipts": r"(?:paid|payment)\s+receipts?",
        "test reports": r"investigation reports|test reports",
    }
    items = [
        name
        for name, pattern in names.items()
        if any(
            s and re.search(pattern, s["quote"], re.IGNORECASE) for s in (source, rows)
        )
    ]
    if not items:
        return None
    listing = (
        ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]
    )
    message = (
        "For a hospital stay, keep your "
        + listing
        + ". Check which originals the insurer needs."
    )
    if continuation:
        message += (
            " Confirm ID and bank document requirements directly with the insurer."
        )
    return finding(
        "documents", "Reimbursement documents", message, source, rows, continuation
    )


def contact(clauses):
    notice = passage(
        clauses,
        r"\b(?:for reimbursement settlement|claim notification)\b.{0,150}?(?:toll[- ]?free|call cent(?:re|er)|helpline)",
    )
    helpdesk = passage(
        clauses,
        r"\b(?:assistance during the process|claims? assistance)\b.{0,165}?(?:call cent(?:re|er)|helpline)",
    )
    if not (notice or helpdesk):
        return None
    timing = passage(clauses, r"claim notification.{0,170}within \d+ hours")
    return finding(
        "contact",
        "Who to contact",
        "Use the contact details on your policy certificate. Ask the insurer’s claims team where to submit documents"
        + (" and which notification deadline applies." if timing else "."),
        timing,
        notice,
        helpdesk,
    )


def cashless(clauses):
    source = passage(
        clauses,
        r"(?:for cashless settlement|cashless treatment).{0,295}?(?:pre[- ]?authori[sz]ation|network hospital)",
    )
    definition = passage(
        clauses, r"cashless facility.{0,200}directly.{0,120}pre[- ]?authori[sz]ation"
    )
    card = passage(clauses, r"produce the health card.{0,260}ID proof")
    if not (source or definition):
        return None
    message = "The hospital needs the insurer’s approval for direct payment."
    if source:
        message += " Confirm the hospital accepts your plan."
    if card:
        message += " Have your health card or policy number and ID ready."
    return finding(
        "cashless",
        "How cashless payment works",
        message,
        definition,
        source,
        card,
    )


def exclusions(clauses):
    source = passage(
        clauses, r"pre[- ]existing diseases?.{0,14}\b(?:excl\d+|exclusion)\b"
    )
    if source:
        return finding(
            "exclusions",
            "Pre-existing conditions",
            "Check whether a separate pre-existing condition clause applies.",
            source,
        )
    return None


LOOKUPS = {
    "cashless": cashless,
    "documents": documents,
    "contact": contact,
    "exclusions": exclusions,
    "initial": initial_wait,
}
GAPS = {
    "expenses": "Verify inpatient and outpatient benefits in the signed schedule.",
    "cashless": "Confirm cashless arrangements with the hospital and insurer.",
    "documents": "Ask the insurer for the document checklist for this claim route.",
    "contact": "Confirm the claims contact on the member’s policy certificate or with HR.",
    "exclusions": "Check the relevant exclusions and waiting periods manually.",
}


def coordination(clauses, question):
    if not policy.MULTIPLE.search(question):
        return None
    source = passage(
        clauses,
        r"multiple policies.{0,350}(?:settlement|primary|indemnity|right to|choose)",
    )
    if not source:
        return None
    return finding(
        "coordination",
        "Which plan pays first",
        "Check the multiple policies clause for the right to choose an insurer, the applicable limits and how to claim the unpaid balance. Confirm the order before estimating costs.",
        source,
    )
