import pytest

from claimdesk.intent import grounded_intent, interpret, normalize


@pytest.mark.parametrize(
    "q,label",
    [
        ("What will I owe?", "COST_ANALYSIS"),
        ("Who pays first?", "MULTI_POLICY_COORDINATION"),
        ("Why was this deducted?", "FINANCIAL_EXPLANATION"),
        ("What if I change the plan?", "WHAT_IF_ANALYSIS"),
        ("Is knee surgery covered?", "COVERAGE_VERIFICATION"),
        ("What is the waiting period?", "POLICY_QUESTION"),
        ("Read this bill", "DOCUMENT_EXTRACTION"),
        ("Which documents are mandatory?", "MISSING_DOCUMENT_ANALYSIS"),
        ("What are the MRI findings?", "MEDICAL_INFORMATION_QUERY"),
        ("Find my procedure code", "PROCEDURE_CODE_QUERY"),
        ("Draft pre-authorization", "PRE_AUTHORIZATION_PREPARATION"),
        ("Please clarify", "CLARIFICATION"),
        ("Order a taxi", "UNSUPPORTED_REQUEST"),
        ("Does this policy cover my knee surgery?", "COVERAGE_VERIFICATION"),
        ("How much will the insurer pay?", "COST_ANALYSIS"),
    ],
)
def test_intents(q, label):
    assert label in interpret(q).intents


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("₹4,50,000", 45000000),
        ("Rs. 450000", 45000000),
        ("INR 450000", 45000000),
        ("4.5 lakh", 45000000),
        ("4 lakh 50 thousand", 45000000),
        ("30k", 3000000),
        ("2 crore", 2000000000),
    ],
)
def test_currency(raw, expected):
    assert normalize(raw) == expected


def test_multiple_people():
    q = "My husband needs knee surgery costing 4.5 lakh and I have physiotherapy bills of 30 thousand. We have two corporate insurance policies. How much will we pay?"
    result = grounded_intent(interpret(q), q)
    assert result["amounts_paise"] == [45000000, 3000000]
    assert len(result["people"]) == 2 and len(result["treatments"]) == 2
    assert "MULTI_POLICY_COORDINATION" in result["intents"]
    # A provider may quote only the relationship noun from a possessive phrase.
    shorter = interpret(q).model_copy(update={"people": ["husband", "I"]})
    assert grounded_intent(shorter, q)["expenses"][0]["person"] == "My husband"
    assert [
        (event["person"], event["treatment"], event["paise"])
        for event in result["expenses"]
    ] == [("My husband", "knee surgery", 45000000), ("I", "physiotherapy", 3000000)]
