"""Local, evidence-bearing triage. Statements describe what a person reports."""

import re

EVENTS = {
    "NOT_REQUESTED": r"(?:not|never|haven't|hasn't) (?:yet )?(?:sent|submitted|requested|raised)|no request",
    "INFORMATION_REQUESTED": r"(?:requested|need|asked for|awaiting|send|submit|provide) (?:additional |more |the |missing )*(?:documents?|information|papers|reports?|discharge summary)|documents? (?:pending|required|missing)",
    "REJECTED": r"reject(?:ed|ion)?|denied|declined|refused|repudiated|unavailable|not available|won't accept|not accepted",
    "PARTIALLY_APPROVED": r"partial(?:ly)? (?:cashless )?approv(?:al|ed)|approved in part",
    "FINAL_APPROVAL": r"final (?:cashless )?approv(?:al|ed)|final bill (?:was |has been )?approved",
    "INITIAL_APPROVAL": r"(?:initial|provisional|preliminary) (?:cashless )?approv(?:al|ed)|approved (?:an? )?estimate",
    "PENDING": r"pending|in progress|under review|awaiting (?:a )?(?:decision|approval)|waiting for (?:the )?(?:cashless )?approval|still waiting|no (?:reply|response|update)|no decision",
    "SETTLED": r"insurer (?:has )?paid (?:the )?hospital|insurer payment received|claim settled|cashless settled",
    "REQUESTED": r"submitted|sent|raised|applied for|requested|already filed",
}
CONTEXT = r"cashless|pre[ -]?auth\w*|request|approv\w*|insurer|claim|tpa"


def extract(text, setting, paid, unpaid, deposit):
    evidence = {}
    seen = {}
    hypothetical = False
    for clause in re.split(r"[.?!;\n]|\b(?:but|however|yet now)\b", text):
        clause = clause.strip()
        if not clause:
            continue
        if re.search(
            r"\b(?:if|suppose|might|may be|in case|what happens when|could be|will be|would be|can they|can .{0,18} be|can i|should i)\b",
            clause,
        ):
            hypothetical = True
            continue
        if not re.search(CONTEXT, clause):
            continue
        if re.search(
            r"\b(?:not|never|isn't|wasn't|hasn't|haven't|no longer) (?:been )?(?:denied|rejected|declined|approved|pending|refused)",
            clause,
        ):
            continue
        for name, rx in EVENTS.items():
            if re.search(rf"\b(?:{rx})\b", clause):
                seen[name] = clause
                if name not in {"REJECTED", "PENDING"}:
                    break
    if len(seen) > 1 and "REQUESTED" in seen:
        seen.pop("REQUESTED")
    if "INFORMATION_REQUESTED" in seen:
        seen.pop("PENDING", None)
    if "FINAL_APPROVAL" in seen:
        seen.pop("INITIAL_APPROVAL", None)
    conflict = len(seen) > 1 or (paid and unpaid)
    cashless = next(iter(seen)) if len(seen) == 1 else "UNKNOWN"
    if seen:
        evidence["cashless"] = list(seen.values())
    if setting != "unknown":
        evidence["admission"] = [text]
    if re.search(
        r"\b(?:was|been|already|got|now) discharged\b", text
    ) and setting not in {"outpatient", "daycare"}:
        setting = "discharged"
        evidence["admission"] = [text]
    if re.search(
        r"refund (?:is )?(?:still )?(?:due|pending)|awaiting (?:a )?refund", text
    ):
        payment = "REFUND_PENDING"
    elif paid and not unpaid:
        payment = "FULLY_PAID"
    elif re.search(
        r"part(?:ial)?(?:ly)? (?:paid|payment|of)|paid (?:only )?(?:part|some|half|a portion)|half paid",
        text,
    ):
        payment = "PARTIALLY_PAID"
    elif deposit and re.search(r"paid|deposited|diya|made (?:an? )?deposit", text):
        payment = "DEPOSIT_PAID"
    elif unpaid:
        payment = "UNPAID"
    else:
        payment = "UNKNOWN"
    if payment != "UNKNOWN":
        evidence["payment"] = [text]
    return {
        "admission": setting.upper(),
        "cashless": cashless,
        "payment": payment,
        "evidence": evidence,
        "conflict": bool(conflict),
        "hypothetical": hypothetical,
    }
