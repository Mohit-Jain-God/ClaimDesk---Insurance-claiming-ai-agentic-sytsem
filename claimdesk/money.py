"""INR input evidence. No benefit calculations or insurer assumptions."""

import re
from decimal import Decimal

PREFIX = r"(?:₹|\brs\.?|\binr)"
NUM = r"[0-9](?:[0-9,]*[0-9])?(?:\.[0-9]+)?"
SCALE = r"(?:crores?|lakhs?|lacs?|thousands?|k|l)"
TERM = rf"{NUM}\s*{SCALE}\b"
GROUP = rf"{TERM}(?:\s+{TERM}){{0,2}}(?:\s+{NUM})?"
# Capture malformed extensions as part of the candidate so a partial value
# cannot be accepted as the bill. Full validation is a separate operation.
EXTENSION = r"(?:[a-z]+|[.,][0-9.,]+|\s*(?:%|[-–−/]\s*\w+)|\s+(?:million\w*|billion\w*|cr|grand|lac\w*|lakh\w*|crore\w*|thous\w*|usd|eur|gbp|per\s+\w+|to\s+\d+|or\s+(?:₹\s*)?\d+|\d[\d,.]*))?"
AMOUNT = re.compile(
    rf"(?:{PREFIX}\s*(?:{GROUP}|{NUM})|(?<![\w.,]){GROUP}){EXTENSION}", re.IGNORECASE
)
BILL_AMOUNT = re.compile(
    rf"{AMOUNT.pattern}|\b(?:bill|estimate|invoice|total|costs?|amount|charges?|charged|costing|priced)\s*(?:is|of|:|=|at|for)?\s*(?P<bare>(?:{GROUP}|{NUM}){EXTENSION})",
    re.IGNORECASE,
)
CURRENCY = re.compile(
    r"(?:INR|Rs\.?|₹)?\s*([0-9]{1,10}|[0-9]{1,3}(?:,[0-9]{3}){1,3}|[0-9]{1,2}(?:,[0-9]{2}){1,3},[0-9]{3})(?:\.([0-9]{1,2}))?",
    re.IGNORECASE,
)
UNITS = {
    "l": 100000,
    "lac": 100000,
    "lakh": 100000,
    "crore": 10000000,
    "k": 1000,
    "thousand": 1000,
}


def normalize(raw: str) -> int:
    value = re.sub(rf"^{PREFIX}\s*", "", raw.strip(), flags=re.IGNORECASE)
    if not value or len(value) > 90:
        raise ValueError("Check the full INR amount.")
    parts = list(re.finditer(rf"({NUM})(?:\s*({SCALE})\b)?", value, re.IGNORECASE))
    end, total, previous = 0, 0, 10**10
    for i, m in enumerate(parts):
        num, scale = m.groups()
        unit = UNITS[scale.lower().rstrip("s")] if scale else 1
        if (
            (m.start() != end and not value[end : m.start()].isspace())
            or (i and m.start() == end)
            or not CURRENCY.fullmatch(num)
            or unit >= previous
            or (i < len(parts) - 1 and "." in num)
        ):
            raise ValueError("Check the complete INR amount and units.")
        amount = Decimal(num.replace(",", "")) * unit * 100
        if amount >= previous * 100 or amount != amount.to_integral_value():
            raise ValueError("Check the INR amount or supported limit.")
        total += int(amount)
        end, previous = m.end(), unit
    if end != len(value) or total >= 10**12:
        raise ValueError("Use nonnegative INR amounts with up to two decimal places.")
    return total


LABELS = {
    "remaining": r"remaining (?:balance|cover(?:age)?)|available balance",
    "limit": r"sum insured|policy(?: limit)?|limit|cover(?:age)?",
    "premium": r"premium",
    "deductible": r"deductible",
    "copay": r"co[- ]?pay(?:ment)?",
    "coinsurance": r"co[- ]?insurance",
    "discount": r"discount",
    "tax": r"tax|gst",
    "eligible": r"eligible(?: amount| expenses?| bill)?|admissible amount",
    "secondary": r"secondary (?:normal|standalone)(?: benefit)?",
    "authorized": r"(?:pre[- ]?)?authori[sz](?:ed|ation)|approved|approval",
    "posted": r"(?:insurance|insurer|tpa) (?:payment received|paid|credited)|received from insurer",
    "advance": r"advance",
    "deposit": r"deposit",
    "refund": r"refund",
    "outstanding": r"balance due|outstanding(?: balance)?",
    "estimate": r"estimate(?:d cost)?",
    "gross": r"(?:hospital )?bill|invoice|costs?|costing|charged?|charges|priced|total",
}


def money_facts(text, document=None, page=None, method="question"):
    facts = []
    for match in BILL_AMOUNT.finditer(text):
        start = match.start("bare") if match["bare"] else match.start()
        raw = text[start : match.end()]
        left, right = text[:start], text[match.end() :]
        entity = next(
            (
                k
                for k, r in LABELS.items()
                if re.search(
                    rf"\b(?:{r})\s*(?:amount\s*)?(?:is|of|at|for|:|=)?\s*$", left, re.IGNORECASE
                )
            ),
            None,
        )
        if not entity:
            entity = next(
                (
                    k
                    for k, r in LABELS.items()
                    if re.match(rf"\s+(?:{r})\b", right, re.IGNORECASE)
                ),
                "unspecified",
            )
        try:
            if re.search(r"[-−]\s*$", left) or re.search(
                r"\b(?:usd|eur|gbp|aed)\b|[$€£]", text, re.IGNORECASE
            ):
                raise ValueError("Check the currency and sign.")
            amount = normalize(raw)
            reason = None
        except ValueError as exc:
            amount, reason = None, str(exc)
        facts.append(
            {
                "entity": entity,
                "original": text,
                "span": raw,
                "start": start,
                "end": match.end(),
                "paise": amount,
                "document": document,
                "page": page,
                "method": method,
                "status": "Needs review" if reason else "Parsed",
                "reason": reason,
            }
        )
    return facts
