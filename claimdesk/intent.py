import re
from decimal import Decimal
from typing import Literal

from pydantic import Field

from .documents import parse_inr
from .provider import Strict

Category = Literal[
    "COST_ANALYSIS",
    "COVERAGE_VERIFICATION",
    "POLICY_QUESTION",
    "MULTI_POLICY_COORDINATION",
    "DOCUMENT_EXTRACTION",
    "MISSING_DOCUMENT_ANALYSIS",
    "MEDICAL_INFORMATION_QUERY",
    "PROCEDURE_CODE_QUERY",
    "PRE_AUTHORIZATION_PREPARATION",
    "FINANCIAL_EXPLANATION",
    "WHAT_IF_ANALYSIS",
    "CLARIFICATION",
    "UNSUPPORTED_REQUEST",
]
ROUTES = {
    "WHAT_IF_ANALYSIS": r"what if|suppose",
    "FINANCIAL_EXPLANATION": r"why|deducted|breakdown|break down",
    "COST_ANALYSIS": r"how much|out.of.pocket|owe|my share|will .*pay|costing",
    "COVERAGE_VERIFICATION": r"covered|coverage|eligible for|cover my",
    "MULTI_POLICY_COORDINATION": r"pays first|primary plan|primary insurer|two .*polic|both plans|coordinate",
    "POLICY_QUESTION": r"policy|policies|waiting period|room rent|exclusion|clause|reimbursement",
    "DOCUMENT_EXTRACTION": r"extract|read .*bill|summari[sz]e .*invoice",
    "MISSING_DOCUMENT_ANALYSIS": r"missing|documents .*need|documents .*required|documents .*mandatory",
    "MEDICAL_INFORMATION_QUERY": r"diagnosis|diagnoses|findings|medical report|symptoms",
    "PROCEDURE_CODE_QUERY": r"procedure code|medical code|coding|icd|\bcpt\b",
    "PRE_AUTHORIZATION_PREPARATION": r"pre.?auth|prior authorization",
    "CLARIFICATION": r"clarify|what do you mean",
}
UNIT = {"k": 1000, "thousand": 1000, "lakh": 100000, "crore": 10000000}
NUM = r"[0-9][0-9,]*(?:\.[0-9]+)?"
TERM = rf"{NUM}\s*(?:crore|lakh|thousand|k)\b"
AMOUNT = re.compile(
    rf"(?:₹|rs\.?|inr)\s*(?:{TERM}(?:\s+{TERM})*|{NUM})|{TERM}(?:\s+{TERM})*",
    re.IGNORECASE,
)


def normalize(raw: str) -> int:
    value = re.sub(r"^(?:₹|rs\.?|inr)\s*", "", raw.strip(), flags=re.IGNORECASE)
    if re.fullmatch(rf"{TERM}(?:\s+{TERM})*", value, re.IGNORECASE):
        total = sum(
            Decimal(num.replace(",", "")) * UNIT[unit.lower()] * 100
            for num, unit in re.findall(
                rf"({NUM})\s*(crore|lakh|thousand|k)", value, re.IGNORECASE
            )
        )
        if total != total.to_integral_value() or total >= 10**12:
            raise ValueError("Invalid precision or amount")
        return int(total)
    return parse_inr(value)


class Intent(Strict):
    intents: list[Category] = Field(min_length=1, max_length=13)
    people: list[str] = Field(max_length=16)
    treatments: list[str] = Field(max_length=32)
    amounts: list[str] = Field(max_length=32)
    clarification: list[str] = Field(max_length=8)


def interpret(question: str) -> Intent:
    text = question.lower()
    labels = [k for k, p in ROUTES.items() if re.search(p, text)]
    people = re.findall(
        r"\b(?:my (?:husband|wife|child|mother|father)|I|myself)\b",
        question,
        re.IGNORECASE,
    )
    treatments = re.findall(
        r"(?:\b(?:left |right )?(?:knee|hip|shoulder|ACL) (?:surgery|replacement|reconstruction)|physiotherapy|MRI)",
        question,
        re.IGNORECASE,
    )
    amounts = [m[0] for m in AMOUNT.finditer(question)]
    missing = []
    if len({p.lower() for p in people}) > 1:
        missing.append("Which person and bill should we analyze first?")
    if "COST_ANALYSIS" in labels:
        missing.append(
            "What are the eligible bill and each plan’s independently determined benefit?"
        )
    if "COVERAGE_VERIFICATION" in labels:
        missing.append("Which product, version and member schedule apply?")
    return Intent(
        intents=labels or ["UNSUPPORTED_REQUEST"],
        people=people,
        treatments=treatments,
        amounts=amounts,
        clarification=missing,
    )


def expense_clauses(question):
    return re.split(
        r"[;!?]|\.(?=\s+[A-Z])|\s+(?:and|but)\s+(?=I\b|my\b|M\d{3}\b)",
        question,
        flags=re.IGNORECASE,
    )


def grounded_intent(intent: Intent, question: str):
    for mention in intent.people + intent.treatments + intent.amounts:
        if not mention or mention.casefold() not in question.casefold():
            raise ValueError("Unverified question evidence")
    # Associate only unambiguous, literal mentions within the same clause.
    expenses = []
    for clause in expense_clauses(question):
        people = {
            match[0]
            for x in intent.people
            for match in re.finditer(
                r"\b(?:my\s+)?" + re.escape(x) + r"\b", clause, re.IGNORECASE
            )
        }
        treatments = {x for x in intent.treatments if x.casefold() in clause.casefold()}
        amounts = [m[0] for m in AMOUNT.finditer(clause) if m[0] in intent.amounts]
        for amount in amounts:
            expenses.append(
                {
                    "person": next(iter(people)) if len(people) == 1 else None,
                    "treatment": next(iter(treatments))
                    if len(treatments) == 1 and len(amounts) == 1
                    else None,
                    "amount": amount,
                    "paise": normalize(amount),
                    "excerpt": clause.strip(),
                }
            )
    return {
        **intent.model_dump(),
        "amounts_paise": [normalize(x) for x in intent.amounts],
        "expenses": expenses,
    }


# Include explicitly labelled bare rupees, without treating IDs or
# dates as bills. A minus must never be stripped by tokenization.
BILL_AMOUNT = re.compile(
    rf"(?:{AMOUNT.pattern})|"
    r"\b(?:bill|estimate|invoice|total|costs?|amount)\s*(?:is|of|:|=)?\s*"
    rf"(?P<bare>{TERM}(?:\s+{TERM})*|\d(?:[\d,]*\d)?(?:\.\d+)?)(?![\w%-]|[.,]\d)",
    re.IGNORECASE,
)


def bill_amounts(text):
    return [normalize(m["bare"] or m[0]) for m in BILL_AMOUNT.finditer(text)]


def household_expenses(text):
    """Only pair amounts with treatments in a single unambiguous clause."""
    expenses = []
    for clause in expense_clauses(text):
        amounts = bill_amounts(clause)
        if not amounts:
            continue
        terms = interpret(clause).treatments
        ids = set(re.findall(r"\bM\d{3}\b", clause.upper()))
        if len(ids) > 1 or len(terms) != 1 or len(amounts) != 1:
            return []
        expenses.append(
            {
                "member_id": next(iter(ids), ""),
                "treatment": terms[0],
                "paise": amounts[0],
            }
        )
    return expenses if 2 <= len(expenses) <= 6 else []
