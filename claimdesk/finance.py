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


def reconcile_statement(
    gross: int, eligible: int, received: int, deposit: int, requested: int | None = None
):
    """Personal settlement profile. Inputs already reflect actual insurer credits."""
    if (
        any(
            type(n) is not int or not 0 <= n < 10**12
            for n in (
                gross,
                eligible,
                received,
                deposit,
                requested if requested is not None else 0,
            )
        )
        or not received <= eligible <= gross
        or not gross
    ):
        raise ValueError(
            "Check the bill, eligible amount and payment received. They do not reconcile."
        )
    liability = gross - received
    remaining = max(0, liability - deposit)
    if (
        liability != gross - eligible + (eligible - received)
        or liability + received != gross
    ):
        raise ValueError("Settlement reconciliation failed.")
    return {
        "gross": gross,
        "eligible": eligible,
        "received": received,
        "deposit": deposit,
        "outside": gross - eligible,
        "unexplained": eligible - received,
        "liability": liability,
        "remaining": remaining,
        "possible_refund": max(0, deposit - liability),
        "requested": requested,
        "difference": None if requested is None else requested - remaining,
    }


def compare_quotes(gross: int, a_first: tuple[int, int], b_first: tuple[int, int]):
    """Compare two already-coordinated quotes on the same net expense."""

    def remainder(pair):
        if len(pair) != 2 or any(type(v) is not int or v < 0 for v in pair):
            raise ValueError("Provide both payments for each estimate.")
        # These are final quoted contributions. Never silently cap a contradictory pair.
        if type(gross) is not int or gross <= 0 or sum(pair) > gross:
            raise ValueError("Check that each pair of payments fits the same bill.")
        return gross - sum(pair)

    a, b = remainder(a_first), remainder(b_first)
    return {
        "a_first": a,
        "b_first": b,
        "lower": "equal" if a == b else "a_first" if a < b else "b_first",
    }
