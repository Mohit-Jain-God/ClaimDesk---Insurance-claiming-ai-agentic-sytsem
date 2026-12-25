"""One stateless assessment per request."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .documents import LABELS, Document, Evidence, extract, parse_inr
from .finance import coordinate


class Inputs(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=500)
    eligible: str = Field(default="", max_length=32)
    primary: str = Field(default="", max_length=32)
    secondary: str = Field(default="", max_length=32)


class Ledger(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)
    eligible_paise: int
    primary_paid_paise: int
    secondary_normal_paise: int
    secondary_paid_paise: int
    patient_paise: int


Focus = Literal["patient", "primary", "secondary", "split", "unsupported"]


class Result(BaseModel):
    ledger: Ledger
    balance_paise: int
    evidence: list[Evidence]
    focus: Focus
    mode: Literal["local"] = "local"


def focus_for(question: str) -> Focus:
    text = question.lower()
    if re.search(
        r"approv|diagnos|eligib|exclu|waiting period|deductib|submit|policy terms|"
        r"treatment|surgery|procedure|\bcovered\b|\bcoverage\b|\bcover (this|my|a)\b",
        text,
    ):
        return "unsupported"
    if re.search(r"split|each|breakdown|break down|between", text):
        return "split"
    if re.search(
        r"\bowe\b|pocket|my share|patient|i pay|my cost|pay myself|left over", text
    ):
        return "patient"
    if re.search(r"second|other plan", text):
        return "secondary"
    if re.search(r"primary|first plan", text):
        return "primary"
    if re.search(
        r"both|cost split|bill split|how much.*(insur|pay|contribut|cover)", text
    ):
        return "split"
    return "unsupported"


def analyze(inputs: Inputs, documents: list[Document]) -> Result:
    evidence = extract(documents) if documents else []
    for field, amount in inputs.model_dump(exclude={"question"}).items():
        if amount:
            evidence.append(
                Evidence(
                    field=field, paise=parse_inr(amount), method="Manual", line=amount
                )
            )
    values: dict[str, int] = {}
    for item in evidence:
        if item.field in values:
            reason = "Conflicting" if values[item.field] != item.paise else "Duplicate"
            raise ValueError(
                f"{reason} {LABELS[item.field]}. Provide each amount only once."
            )
        values[item.field] = item.paise
    missing = [label for key, label in LABELS.items() if key not in values]
    if missing:
        raise ValueError("Enter missing amounts in INR — " + ", ".join(missing) + ".")
    eligible, primary, normal = (
        values["eligible"],
        values["primary"],
        values["secondary"],
    )
    split = coordinate(eligible, primary, normal)
    secondary, patient = split.secondary_paid_paise, split.patient_paise
    if (
        not 0 <= secondary <= normal
        or patient < 0
        or primary + secondary + patient != eligible
        or (patient and secondary != normal)
    ):
        raise RuntimeError("Assessment failed reconciliation")
    ledger = Ledger(
        eligible_paise=eligible,
        primary_paid_paise=primary,
        secondary_normal_paise=normal,
        secondary_paid_paise=secondary,
        patient_paise=patient,
    )
    return Result(
        ledger=ledger,
        balance_paise=eligible - primary,
        evidence=evidence,
        focus=focus_for(inputs.question),
    )
