"""Route a member's own words to a next action, never to an eligibility decision."""

import re

from . import claim_state, policy

GENERAL = "General benefits question"

_EXAMPLES = {
    "cashless": "Will the insurance company pay the hospital directly for me without me paying upfront?",
    "reimbursement": "I paid the entire hospital bill from my pocket. How can I get it reimbursed?",
    "outpatient": "I only saw the doctor in the clinic for an outpatient consultation.",
}


def suggested_topic(case):
    """Rank advice topics only. Never infer a payment or admission from similarity."""
    question = case["question"].strip()
    if not question or re.search(
        r"\b(?:if|not|no|never|denied|deposit|declined|refused)\b|n['’]t\b",
        question,
        re.IGNORECASE,
    ):
        return "clarify"
    if not case.get("edition"):
        return "clarify"
    key = case["edition"]
    vector = policy.query_vector(key, question)
    first, second, _ = sorted(
        (
            (float(vector @ policy.query_vector(key, example)), topic)
            for topic, example in _EXAMPLES.items()
        ),
        reverse=True,
    )
    # Conservative routing heuristics, not probabilities of eligibility.
    return first[1] if first[0] >= 0.68 and first[0] - second[0] >= 0.12 else "clarify"


def identify(case):
    text = (case["treatment"] + ". " + case["question"]).casefold().replace("’", "'")
    text = re.sub(r"\bcash[ -]?(?:leass|less|les)\b", "cashless", text)
    text = re.sub(r"\badmit+ed\b", "admitted", text)
    text = " ".join(text.split())

    def has(pattern):
        return bool(re.search(r"\b(?:" + pattern + r")\b", text))

    # Suppress negated and hypothetical facts before deciding what is already known.
    negative = has(
        r"(?:not|never|wasn't|isn't|no|without) (?:been |being |an? )?(?:admitted|hospitali[sz]ed|admission|hospital stay)"
    )
    planned = has(
        r"(?:planned|upcoming|scheduled) (?:hospital |hospitalisation |hospitalization )?(?:admission|surgery|stay)|(?:will|may|might|going to|need to|if i) (?:be |get )?admitted|admitted (?:tomorrow|next week)|before admission"
    )
    admitted = has(
        r"admitted|hospitali[sz]ed|in[- ]?patient|stayed (?:overnight|in (?:the )?hospital)|(?:i am|i'm|still) in (?:the )?hospital"
    )
    clinic = has(
        r"opd|out[- ]?patient|clinic visit|(?:only )?(?:visited|went to) (?:a |the )?clinic|consultation only"
    ) and not has(r"(?:no|not|without) (?:an? )?(?:opd|out[- ]?patient|clinic)")
    daycare = has(r"day[- ]?care|same[- ]day (?:surgery|procedure)")
    settings = [
        s
        for s, on in (
            ("daycare", daycare),
            ("outpatient", clinic),
            ("planned", planned and not negative),
            ("admitted", admitted and not (planned or negative or daycare)),
        )
        if on
    ]
    setting = settings[0] if len(settings) == 1 else "unknown"
    unpaid = has(
        r"(?:not|never|haven't|hasn't|hadn't|isn't|wasn't) (?:yet )?paid|unpaid|didn't pay|yet to pay"
    )
    deposit = has(r"deposit|advance|part payment|partly paid")
    paid = has(
        r"(?:i|we|already|have|has|and|just) (?:have |had |already )?paid|paid (?:it|in full|my|the|out of pocket)|settled (?:my |the )?bill"
    ) and not has(
        r"(?:insurer|insurance|company|tpa|they) (?:has |already )?paid|if (?:i |we )?paid"
    )
    if unpaid and not has(r"(?:i|we) (?:already )?paid"):
        paid = False
    paid = paid and (
        not deposit or has(r"paid (?:the )?(?:full|final) bill|paid in full")
    )
    if has(
        r"part(?:ial)?(?:ly)? (?:paid|of|payment)|paid (?:only )?(?:half|part|some|a portion)|if (?:i|we) (?:have )?paid"
    ):
        paid = False
    state = claim_state.extract(text, setting, paid, unpaid, deposit)
    denied = state["cashless"] == "REJECTED"
    outside = has(r"out[ -]of[ -]network|non[- ]network|not (?:in|a) (?:the )?network")
    # A person asking about an existing request needs a follow-up, not a second request.
    follow_up = state["cashless"] not in {"UNKNOWN", "NOT_REQUESTED", "REJECTED"}
    wants_direct = has(
        r"cashless|pre[- ]?auth\w*|pay (?:the hospital )?directly|without paying|pay upfront"
    )
    wants_refund = has(r"reimburs\w*|money back|claim back|refund")
    if (
        state["conflict"]
        or len(settings) > 1
        or (
            state["hypothetical"]
            and not denied
            and not follow_up
            and has(r"rejected|declined|denied|refused")
        )
        or (paid and unpaid)
        or (wants_direct and wants_refund and not (paid or denied))
    ):
        kind = "clarify"
    elif denied:
        kind = "alternative"
    elif follow_up:
        kind = "cashless"
    elif setting == "outpatient":
        kind = "outpatient"
    elif paid or wants_refund:
        kind = "reimbursement"
    elif outside:
        kind = "alternative"
    elif has(r"(?:already |was |been |got )discharged|after discharge"):
        kind = "reimbursement"
    elif wants_direct or setting in {"admitted", "planned", "daycare"}:
        kind = "cashless"
    else:
        kind = suggested_topic(case)
    state["journey"] = (
        "HUMAN_REVIEW"
        if state["conflict"] or len(settings) > 1
        else "REJECTION_REVIEW"
        if denied
        else "ADDITIONAL_INFORMATION"
        if state["cashless"] == "INFORMATION_REQUESTED"
        else "SETTLEMENT_REVIEW"
        if state["cashless"] == "SETTLED" or state["payment"] == "REFUND_PENDING"
        else "CASHLESS_FOLLOW_UP"
        if follow_up
        else "REIMBURSEMENT"
        if kind == "reimbursement"
        else "CASHLESS_PREPARATION"
        if kind == "cashless"
        else "COVERAGE_ENQUIRY"
    )
    return {
        "state": state,
        "kind": kind,
        "setting": setting,
        "paid": bool(paid and not unpaid),
        "denied": denied,
        "follow_up": follow_up,
    }


def next_action(route, findings):
    kind = route["kind"]
    found = {f["kind"] for f in findings}
    setting = route["setting"]
    if kind == "cashless":
        title = "Ask the hospital to request cashless approval"
        if "cashless" not in found:
            title = "Check whether cashless care is available"
        action = (
            "With cashless care, the insurer pays the hospital directly for approved charges. You may still owe part of the bill. Ask for the request number and any missing paperwork."
            if setting == "admitted"
            else "With cashless care, the insurer pays the hospital directly for approved charges. Before planned care, ask the insurance desk to check your plan and send the estimate."
        )
        ask = "Can you check my plan and request cashless approval? Please give me the reference number and tell me which costs I might have to pay."
        if "cashless" not in found:
            action = "Cashless means the insurer pays the approved amount directly to the hospital. We couldn’t verify this facility in the wording. Ask the hospital insurance desk if your plan supports it."
        if route["follow_up"]:
            title = "Check the final bill with the hospital insurance desk"
            action = "Initial approval can change. Ask for the claim reference, when the final bill was sent and which charges the insurer has agreed to pay."
            ask = "Has the insurer received the final bill? Can I have the reference number, the written decision and a breakdown of any amount I owe?"
    elif kind == "reimbursement":
        title = "Prepare a reimbursement request"
        action = "Ask the insurer’s claims team where to send your paperwork and when it’s due. Keep a copy of each document and the submission receipt."
        if not route["paid"]:
            action = "If you pay the bill yourself, reimbursement is how you ask the insurer to repay eligible expenses. Check the submission deadline with the claims team."
        ask = "Which records do you need for reimbursement, where should I submit them securely and what is the deadline?"
    elif kind == "alternative":
        title = "Ask why cashless care is unavailable"
        action = "Get the reason in writing. Ask the insurer about reimbursement and keep the itemised bill and payment receipts."
        ask = "Why was direct payment unavailable, and can I still apply for reimbursement under this plan?"
        if not route["denied"]:
            title = "Check payment options for this hospital"
            action = "Ask the insurer whether it can arrange direct payment here. If you need to pay first, confirm the reimbursement steps and deadline."
            ask = "Is direct payment possible at this hospital under my plan? If I pay first, which documents will you need?"
    elif kind == "outpatient":
        title = "Check your outpatient benefit"
        action = "Ask your benefits team whether your plan includes clinic visits and whether the provider qualifies."
        ask = "Does my group plan include this clinic visit, medicines or tests? What limits and claim process apply?"
    else:
        title = "How you claim depends on where you received care"
        action = "The next step depends on whether you stayed in hospital, visited a clinic or already paid the bill. The insurer must confirm which costs qualify."
        ask = "Which benefit applies to my visit and what is the next step to claim?"
    state = route.get("state", {})
    if state.get("conflict"):
        title = "Check the latest written status"
        action = (
            "The details conflict. Check the latest message before taking another step."
        )
        ask = "What status does the latest insurer message show?"
    elif state.get("cashless") in {"REQUESTED", "PENDING", "INFORMATION_REQUESTED"}:
        title = "Follow up on the existing request"
        action = "Ask the hospital insurance desk to follow up with the insurer or claims administrator. Check which documents are missing. Initial approval can change after the final bill."
        ask = "Could you share my cashless request reference, current status and any pending documents? Who will follow up and when?"
    elif state.get("journey") == "SETTLEMENT_REVIEW":
        title = "Compare the settlement and hospital receipt"
        action = "Check the amount actually received and whether your deposit or refund has been credited."
        ask = "Please provide the settlement statement and a list of all credits and refunds."
    elif route.get("denied"):
        action += " A refusal of direct payment alone does not settle whether reimbursement is available."
        ask = "Please share the written reason, the relevant policy clause and any missing records. Can I request reconsideration or apply for reimbursement?"
    elif state.get("hypothetical") and kind == "clarify":
        title = "Check whether a decision has been made"
        ask = "Has the hospital received a written decision or are you asking about a possible refusal?"
    return {
        "kind": kind,
        "setting": setting,
        "title": title,
        "action": action,
        "ask": ask,
    }
