import pytest
from hypothesis import given
from hypothesis import strategies as st

from claimdesk import guided, intent


@given(st.integers(1, 90), st.integers(1000, 99999))
def test_composite_lakhs(n, tail):
    assert intent.normalize(f"Rs. {n} lacs {tail:,}") == (n * 100000 + tail) * 100


def test_different_money_roles():
    text = "My policy is 5 lakh, hospital bill is 2 lakhs, I paid 30k advance and insurance approved 1.2 lakh."
    facts = intent.grounded_intent(intent.interpret(text), text)["money"]
    assert [(x["entity"], x["paise"]) for x in facts] == [
        ("limit", 50000000),
        ("gross", 20000000),
        ("advance", 3000000),
        ("authorized", 12000000),
    ]
    assert guided.expense_amounts(text) == [20000000]


@pytest.mark.parametrize(
    "bad",
    [
        "₹2 million",
        "₹4Lakhz",
        "₹2.3.4",
        "₹2-3 lakh",
        "₹1,2,3",
        "₹3 lakh 4 lakh",
        "₹1.5 lakh 300",
        "₹3 L / day",
        "₹2 lakh or 3 lakh",
    ],
)
def test_no_prefix(bad):
    with pytest.raises(ValueError):
        guided.expense_amounts("My MRI bill is " + bad)


def test_preserved_single_correction():
    from tests_helpers import pdf

    from claimdesk.document_review import review_files
    from claimdesk.documents import Document

    docs = [
        Document(
            "application/pdf",
            pdf("Hospital invoice\nGrand total: 9420.50\nAdvance paid: 2030"),
        )
    ]
    baseline = review_files("bill", docs, False, None, "")
    assert baseline["balance"]["remaining"] == 739050
    changed = review_files("bill", docs, False, None, "", {"advance": "3020"})
    assert changed["balance"]["remaining"] == 640050
    assert changed["review_fields"]["advance"]["original"] == "2030"
    assert changed["review_fields"]["advance"]["status"] == "Confirmed by user"
    with pytest.raises(ValueError):
        review_files("bill", docs, False, None, "", {"posted": "9999"})


def test_refund_is_only_a_flag():
    from claimdesk.finance import reconcile_statement

    v = reconcile_statement(20000000, 19500000, 17000000, 2000000)
    assert (v["outside"], v["unexplained"], v["liability"], v["remaining"]) == (
        500000,
        2500000,
        3000000,
        1000000,
    )
    assert reconcile_statement(10000, 10000, 8000, 3000)["possible_refund"] == 1000


@pytest.mark.parametrize(
    "text,state",
    [
        ("My hospital refused to accept cashless.", "REJECTED"),
        ("Cashless approval is still pending.", "PENDING"),
        ("If my cashless claim gets rejected, what should I do?", "UNKNOWN"),
        ("My cashless request was not rejected.", "UNKNOWN"),
        ("We submitted a preauth request.", "REQUESTED"),
        ("Cashless reject ho gaya.", "REJECTED"),
        ("Cashless is pending but cashless was rejected.", "UNKNOWN"),
    ],
)
def test_routing(text, state):
    from claimdesk.care_route import identify

    r = identify({"question": text, "treatment": ""})
    assert r["state"]["cashless"] == state
    assert state != "PENDING" or r["follow_up"]


def test_rejection_reason_heading_is_not_second_denial():
    from claimdesk.document_review import rejection

    source = "Cashless request has been rejected.\nReason for rejection: Missing note."
    result = rejection([source])
    assert result["notice"] == "cashless" and result["draft"]
    assert (
        rejection([source + "\nReimbursement claim also rejected."])["notice"]
        == "unclear"
    )


def test_provider_must_preserve_full_amount_span():
    question = "For a hospital bill of ₹2 lakh, how much will I pay?"
    partial = intent.interpret(question).model_copy(update={"amounts": ["₹2"]})
    with pytest.raises(ValueError, match="Unverified"):
        intent.grounded_intent(partial, question)


def test_compare_only_explicit_coordinated_quotes():
    from claimdesk.assistance import OrderComparison, compare_orders

    data = {
        "gross": "1 lakh",
        "a_first": ["60000", "25000.25"],
        "b_first": ["51000", "37000"],
        "both_permitted": True,
        "source_a": "A terms page 5",
        "source_b": "B terms page 7",
    }
    result = compare_orders(OrderComparison(**data))
    assert result == {"a_first": 1499975, "b_first": 1200000, "lower": "b_first"}
    assert (
        compare_orders(OrderComparison(**{**data, "b_first": data["a_first"]}))["lower"]
        == "equal"
    )
    for bad in (
        {"a_first": ["90000", "20000"]},
        {"source_a": "  "},
        {"both_permitted": False},
        {"b_first": ["500"]},
        {"gross": "0"},
        {"source_b": ""},
    ):
        with pytest.raises(ValueError):
            compare_orders(OrderComparison(**{**data, **bad}))
