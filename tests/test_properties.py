"""Independent benefit examples and generated contracts, all in paise."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from claimdesk.benefits import Bill, Plan, estimate, verify


def terms(first, **kw):
    base = {
        "provider": "cedar" if first else "harbour",
        "relationship": "employee" if first else "dependent",
        "member_id": "M721",
        "policy_id": "A" if first else "B",
        "limit": 10**13,
        "used": 0,
        "deductible": 0,
        "deductible_used": 0,
        "copay": 0,
        "coinsurance_bps": 0,
        "oop": None,
        "oop_used": 0,
        "sublimit": 10**13,
    }
    return Plan(**(base | kw))


@pytest.mark.parametrize(
    "gross,a,b,expected",
    [
        (0, {}, {}, (0, 0, 0)),
        (1, {"coinsurance_bps": 5000}, {}, (0, 1, 0)),
        (10**13, {}, {}, (10**13, 0, 0)),
        (
            12000,
            {"limit": 12000, "used": 12000},
            {"deductible": 2000, "deductible_used": 2000},
            (0, 12000, 0),
        ),
        (
            20000,
            {
                "deductible": 6000,
                "deductible_used": 2000,
                "copay": 1000,
                "coinsurance_bps": 2000,
            },
            {"sublimit": 3000},
            (12000, 3000, 5000),
        ),
        (10000, {"sublimit": 6000}, {"deductible": 5000}, (6000, 4000, 0)),
        (
            7000,
            {"deductible": 6000, "oop": 2000, "oop_used": 500},
            {"limit": 0},
            (5500, 0, 1500),
        ),
    ],
)
def test_hand_examples(gross, a, b, expected):
    result = estimate(Bill(gross=gross), [terms(False, **b), terms(True, **a)])
    assert (result.primary, result.secondary, result.patient) == expected


@settings(max_examples=1200, derandomize=True, deadline=None, database=None)
@given(st.data(), st.integers(0, 10**13))
def test_ledger_properties(data, gross):
    def pick(limit):
        return data.draw(st.integers(0, limit))

    def plan(first):
        limit, deductible = pick(10**13), pick(gross)
        cap = pick(gross) if pick(1) else None
        return terms(
            first,
            limit=limit,
            used=pick(limit),
            deductible=deductible,
            deductible_used=pick(deductible),
            copay=pick(gross),
            coinsurance_bps=pick(10000),
            oop=cap,
            oop_used=pick(cap or 0),
            sublimit=pick(10**13),
        )

    x = pick(gross)
    y = pick(gross - x)
    z = pick(gross - x - y)
    bill = Bill(
        gross=gross, excluded=x, nonpayable=y, adjustment=z, advance=pick(gross - z)
    )
    a, b = plan(True), plan(False)
    v = estimate(bill, [b, a])
    verify(v, bill, [a, b])
    assert v == estimate(bill, [a, b])
    assert 0 <= v.primary <= min(a.limit - a.used, a.sublimit, v.eligible)
    assert 0 <= v.secondary <= min(b.limit - b.used, b.sublimit, v.eligible - v.primary)
    assert v.secondary == min(v.eligible - v.primary, v.second.normal)
    assert v.patient >= x + y and v.patient + v.primary + v.secondary + z == gross
    assert estimate(bill.model_copy(update={"advance": 0}), [a, b]).patient == v.patient
    for part in (v.first, v.second):
        assert part.deductible_before == part.deductible_applied + part.deductible_after
        assert part.normal <= v.eligible
