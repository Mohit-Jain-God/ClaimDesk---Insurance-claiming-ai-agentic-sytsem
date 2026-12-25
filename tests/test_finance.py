import json
from pathlib import Path

import pytest

from claimdesk.finance import coordinate

CASES = json.loads((Path(__file__).parent / "fixtures/secondary.json").read_text())


@pytest.mark.parametrize("case", CASES)
def test_all_supplied_examples(case):
    split = coordinate(
        case["eligible_paise"],
        case["primary_paid_paise"],
        case["secondary_normal_paise"],
    )
    assert split.secondary_paid_paise == case["secondary_paid_paise"]
    assert split.patient_paise == case["patient_paise"]


@pytest.mark.parametrize("bad", [-1, "1", 1.0, True, None, False])
@pytest.mark.parametrize("position", range(3))
def test_strict_paise(position, bad):
    inputs = [10, 0, 0]
    inputs[position] = bad
    with pytest.raises(ValueError):
        coordinate(*inputs)


@pytest.mark.parametrize("payments", [(11, 0), (0, 11)])
def test_above_bill(payments):
    with pytest.raises(ValueError):
        coordinate(10, *payments)


def test_small_balances():
    for bill in range(16):
        for primary in range(bill + 1):
            for normal in range(bill + 1):
                split = coordinate(bill, primary, normal)
                assert 0 <= split.secondary_paid_paise <= normal
                assert split.patient_paise >= 0
                assert split.patient_paise == 0 or split.secondary_paid_paise == normal
                assert (
                    primary + split.secondary_paid_paise + split.patient_paise == bill
                )
    assert coordinate(701, 699, 1).patient_paise == 1
