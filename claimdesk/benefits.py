"""Campus demo profile v1. Every amount is in paise. No persistence or model calls."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .finance import coordinate

Money = Annotated[int, Field(strict=True, ge=0, le=10**13)]
Provider = Literal["cedar", "harbour"]
Role = Literal["employee", "dependent"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Bill(Contract):
    gross: Money
    excluded: Money = 0
    nonpayable: Money = 0
    adjustment: Money = 0
    advance: Money = 0

    @property
    def eligible(self):
        return self.gross - self.excluded - self.nonpayable - self.adjustment

    @model_validator(mode="after")
    def bounds(self):
        if self.eligible < 0 or self.advance > self.gross - self.adjustment:
            raise ValueError("Check bill deductions and advances")
        return self


class Plan(Contract):
    provider: Provider
    policy_id: str
    member_id: str
    relationship: Role
    limit: Money
    used: Money
    deductible: Money
    deductible_used: Money
    copay: Money
    coinsurance_bps: Annotated[int, Field(strict=True, ge=0, le=10000)]
    oop: Money | None
    oop_used: Money
    sublimit: Money

    @model_validator(mode="after")
    def balances(self):
        if (
            self.used > self.limit
            or self.deductible_used > self.deductible
            or self.oop_used > (self.oop or 0)
        ):
            raise ValueError("Invalid benefit utilization")
        return self


class Breakdown(Contract):
    terms: Plan
    deductible_before: Money
    deductible_applied: Money
    deductible_after: Money
    copayment: Money
    coinsurance: Money
    oop_relief: Money
    remaining_cover: Money
    normal: Money


class Ledger(Contract):
    bill: Bill
    eligible: Money
    first: Breakdown
    second: Breakdown
    primary: Money
    balance: Money
    secondary: Money
    patient: Money
    rule: Literal["campus-v1/employee-first/lesser-of"] = (
        "campus-v1/employee-first/lesser-of"
    )


def order(plans: list[Plan], profile: str = "campus"):
    if profile != "campus":
        raise ValueError("Insufficient evidence for this coordination profile")
    if (
        len(plans) != 2
        or len({p.member_id for p in plans}) != 1
        or len({p.provider for p in plans}) != 2
        or len({p.relationship for p in plans}) != 2
    ):
        raise ValueError("Verify membership and payer priority")
    return sorted(plans, key=lambda p: p.relationship != "employee")


def standalone(eligible: int, plan: Plan) -> Breakdown:
    if type(eligible) is not int or eligible < 0:
        raise ValueError("Invalid eligible paise")
    before = plan.deductible - plan.deductible_used
    applied = min(before, eligible)
    copay = min(eligible - applied, plan.copay)
    base = eligible - applied - copay
    coins = (base * plan.coinsurance_bps + 5000) // 10000
    patient = applied + copay + coins
    relief = 0 if plan.oop is None else max(0, patient - (plan.oop - plan.oop_used))
    cover = plan.limit - plan.used
    return Breakdown(
        terms=plan,
        deductible_before=before,
        deductible_applied=applied,
        deductible_after=before - applied,
        copayment=copay,
        coinsurance=coins,
        oop_relief=relief,
        remaining_cover=cover,
        normal=min(base - coins + relief, cover, plan.sublimit),
    )


def estimate(bill: Bill, plans: list[Plan]) -> Ledger:
    a, b = (standalone(bill.eligible, p) for p in order(plans))
    split = coordinate(bill.eligible, a.normal, b.normal)
    return Ledger(
        bill=bill,
        eligible=bill.eligible,
        first=a,
        second=b,
        primary=a.normal,
        balance=bill.eligible - a.normal,
        secondary=split.secondary_paid_paise,
        patient=split.patient_paise + bill.excluded + bill.nonpayable,
    )


def verify(ledger: Ledger, bill: Bill, plans: list[Plan]) -> None:
    """Independent reference check using Decimal, without calling order, standalone or coordinate."""
    expense = bill.gross - sum((bill.excluded, bill.nonpayable, bill.adjustment))
    if (
        ledger.bill != bill
        or ledger.eligible != expense
        or len(plans) != 2
        or ledger.rule != "campus-v1/employee-first/lesser-of"
    ):
        raise ValueError("Bill or profile mismatch")
    if (
        len({p.provider for p in plans}) != 2
        or plans[0].member_id != plans[1].member_id
    ):
        raise ValueError("Invalid membership")
    for role, details in (("employee", ledger.first), ("dependent", ledger.second)):
        p = details.terms
        if p.relationship != role or p not in plans:
            raise ValueError("Payer evidence mismatch")
        verify_standalone(details, expense, p)
    if (
        ledger.primary != ledger.first.normal
        or ledger.balance != expense - ledger.primary
        or ledger.secondary != min(ledger.balance, ledger.second.normal)
        or ledger.patient < 0
        or ledger.primary + ledger.secondary + ledger.patient + bill.adjustment
        != bill.gross
    ):
        raise ValueError("Unreconciled ledger")


def verify_standalone(details: Breakdown, expense: int, p: Plan) -> None:
    if details.terms != p:
        raise ValueError("Plan terms changed during review.")
    remaining = p.deductible - p.deductible_used
    after = max(expense - remaining, 0)
    base = max(after - p.copay, 0)
    coins = int(
        (Decimal(base * p.coinsurance_bps) / 10000).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        )
    )
    benefit = base - coins
    floor = 0 if p.oop is None else max(0, expense + p.oop_used - p.oop)
    normal = min(max(benefit, floor), p.sublimit, p.limit - p.used)
    if (
        details.deductible_before,
        details.deductible_applied,
        details.deductible_after,
        details.copayment,
        details.coinsurance,
        details.oop_relief,
        details.remaining_cover,
        details.normal,
    ) != (
        remaining,
        expense - after,
        max(0, remaining - expense),
        after - base,
        coins,
        max(0, floor - benefit),
        p.limit - p.used,
        normal,
    ):
        raise ValueError("Standalone calculation failed independent review")
