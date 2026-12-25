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
