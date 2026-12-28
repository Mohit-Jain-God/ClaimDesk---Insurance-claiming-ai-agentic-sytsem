"""The standalone assessment rule. All values are integer paise."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Split:
    secondary_paid_paise: int
    patient_paise: int


def coordinate(
    eligible_paise: int, primary_paid_paise: int, secondary_normal_paise: int
) -> Split:
    amounts = eligible_paise, primary_paid_paise, secondary_normal_paise
    if any(type(value) is not int or value < 0 for value in amounts):
        raise ValueError("Amounts must be nonnegative integer paise.")
    if max(primary_paid_paise, secondary_normal_paise) > eligible_paise:
        raise ValueError("Neither plan amount can exceed the eligible bill.")
    balance = eligible_paise - primary_paid_paise
    secondary = min(balance, secondary_normal_paise)
    return Split(secondary, balance - secondary)


def hospital_balance(figures: dict[str, int]) -> dict:
    """Compare a final invoice to recorded credits. An approval is never a credit."""
    if any(type(v) is not int or v < 0 for v in figures.values()):
        raise ValueError("Amounts must be nonnegative integer paise.")
    if "authorized" in figures and "posted" not in figures:
        return {"status": "pending", "remaining": None}
    if "receipts" in figures and {"advance", "posted", "authorized"} & figures.keys():
        return {"status": "held", "remaining": None}
    if "net" not in figures or not {"advance", "posted", "receipts"} & figures.keys():
        return {"status": "incomplete", "remaining": None}
    remaining = figures["net"] - sum(
        figures.get(k, 0) for k in ("advance", "posted", "receipts")
    )
    if remaining < 0:
        return {"status": "held", "remaining": None}
    targets = [figures[k] for k in ("outstanding", "asked") if k in figures]
    status = "calculated"
    if targets:
        status = "matched" if all(t == remaining for t in targets) else "difference"
    return {"status": status, "remaining": remaining}
