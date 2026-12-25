import random
from decimal import ROUND_HALF_UP, Decimal

import pytest

from claimdesk.benefits import Bill, Plan, estimate, order, standalone, verify


def plan(role="employee", **changes):
    defaults = {
        "provider": "cedar" if role == "employee" else "harbour",
        "policy_id": role,
        "relationship": role,
        "member_id": "EX-23",
        "limit": 1000000,
        "used": 100000,
        "deductible": 10000,
        "deductible_used": 5000,
        "copay": 1000,
        "coinsurance_bps": 2000,
        "oop": 30000,
        "oop_used": 0,
        "sublimit": 200000,
    }
    return Plan(**(defaults | changes))


@pytest.mark.parametrize(
    "amount,expected",
    [
        (0, 0),
        (1, 0),
        (4999, 0),
        (5000, 0),
        (5500, 0),
        (6000, 0),
        (6001, 1),
        (6002, 2),
        (6003, 2),
        (10000, 3200),
        (100000, 75200),
        (200000, 170000),
        (250000, 200000),
        (900000, 200000),
    ],
)
def test_benefit_boundaries(amount, expected):
    assert standalone(amount, plan()).normal == expected


@pytest.mark.parametrize(
    "delta,expected",
    [
        ({"deductible_used": 10000}, 79200),
        ({"copay": 0}, 76000),
        ({"coinsurance_bps": 0}, 94000),
        ({"coinsurance_bps": 10000}, 70000),
        ({"oop_used": 30000}, 100000),
        ({"oop": None}, 75200),
        ({"sublimit": 0}, 0),
        ({"sublimit": 1}, 1),
        ({"used": 999999}, 1),
        ({"used": 1000000}, 0),
        ({"coinsurance_bps": 5000, "oop": None}, 47000),
        ({"sublimit": 75200}, 75200),
    ],
)
def test_terms(delta, expected):
    assert standalone(100000, plan(**delta)).normal == expected


@pytest.mark.parametrize("value", [-1, True, 1.0, "1", None])
def test_invalid_money(value):
    with pytest.raises(ValueError):
        Bill(gross=value)


def test_order_limits_advance_and_tampering():
    a, b = plan(), plan("dependent", sublimit=3000)
    bill = Bill(
        gross=110000, excluded=3000, nonpayable=5000, adjustment=2000, advance=4000
    )
    ledger = estimate(bill, [b, a])
    assert (ledger.primary, ledger.secondary, ledger.patient, ledger.balance) == (
        75200,
        3000,
        29800,
        24800,
    )
    verify(ledger, bill, [a, b])
    with pytest.raises(ValueError):
        verify(
            ledger.model_copy(update={"primary": 75201, "patient": 29799}), bill, [a, b]
        )
    with pytest.raises(ValueError):
        order([a, a])
    with pytest.raises(ValueError):
        order([a, b], "unknown")


def test_randomized_reference():
    rng = random.Random(801)
    for _ in range(300):
        gross = rng.randrange(0, 1500000)
        p = plan(
            coinsurance_bps=rng.randint(0, 10000),
            deductible_used=rng.randint(0, 10000),
            oop_used=rng.randint(0, 30000),
            used=rng.randint(0, 1000000),
            sublimit=rng.randint(0, 1200000),
        )
        b = plan("dependent", sublimit=rng.randint(0, 200000))
        after = max(0, gross - (10000 - p.deductible_used) - 1000)
        coins = int(
            (Decimal(after * p.coinsurance_bps) / 10000).quantize(
                Decimal(1), rounding=ROUND_HALF_UP
            )
        )
        expected = min(
            max(after - coins, gross - (30000 - p.oop_used)),
            p.limit - p.used,
            p.sublimit,
        )
        result = estimate(Bill(gross=gross), [p, b])
        assert result.primary == expected
        verify(result, Bill(gross=gross), [b, p])
