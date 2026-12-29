"""Question-specific guidance for the policy library. No eligibility or payment decisions."""

import hashlib
import math
import re

from . import care_route, investigation, policy, review_guidance
from .contracts import PolicyPoint
from .provider import ProviderError

# Generic insurance terms must not count as a match for a named condition.
GENERIC = {
    "am",
    "if",
    "it",
    "was",
    "have",
    "has",
    "had",
    "there",
    "any",
    "by",
    "would",
    "could",
    "should",
    "your",
    "you",
    "need",
    "want",
    "please",
    "explain",
    "from",
    "this",
    "that",
    "these",
    "those",
    "plans",
    "plan",
    "here",
    "whether",
    "insurance",
    "insurer",
    "coverage",
    "include",
    "included",
    "cover",
    "covers",
    "covered",
    "claim",
    "claims",
    "claimable",
    "treatment",
    "disease",
    "illness",
    "condition",
    "benefits",
    "benefit",
    "possible",
    "also",
    "yes",
    "no",
    "hospital",
    "hospitalisation",
    "hospitalization",
    "surgery",
    "expenses",
    "costs",
    "cost",
    "pay",
    "paid",
    "paying",
    "payment",
    "getting",
    "charge",
    "charges",
    "bill",
    "after",
    "before",
    "during",
}
PED = r"\b(?:pre[\s-]*existing|ped)\b"
PED_CLAUSE = r"(?:pre[\s-]*existing diseases?.{0,30}excl01|excl01.{0,30}pre[\s-]*existing diseases?).{0,210}?(?:excluded until|waiting period)"
DIRECT = r"\b(?:cash[\s-]*le(?:ss|ass)|pre[\s-]*auth\w*|(?:pay|paid|settle|billed?).{0,28}directly|without paying upfront)\b"
DOCS = r"\b(?:docs?|documents?|paperwork|papers|submit\w*|receipts?)\b"
CHECKLIST = r"(?:claim documents|list of documents required|documents required for (?:a )?claim).{0,175}?reimbursement.{0,180}?(?:form|bill|receipt|summary)|reimbursement\s+claim documents"
INPATIENT = r"\bin[- ]patient (?:hospitali[sz]ation expenses|care treatment)|hospitali[sz]ation expenses\s+the company shall indemnify medical expenses"
# These are search cues, not assumptions about which items are mandatory.
RECORDS = {
    "claim form": r"claim form",
    "photo ID": r"photo id",
    "proof of age": r"age proof",
    "discharge summary": r"discharge summary",
    "final bill": r"final bill",
    "hospital bills": r"original bills",
    "receipts": r"receipts?",
    "prescriptions": r"prescriptions?",
    "test reports": r"(?:investigation|test) reports",
}


def _focus(question, ranked, clauses):
    """Keep strong literal matches even when a long paragraph diluted the vector."""
    words = set(policy.terms(question)) - GENERIC
    if not words:
        return []
    # Prefer hybrid ranking for ties, falling back to the exact source for short
    # acronyms that the encoder may not rank in the first few hits.
    candidates = [(r["page"], r["clause"], r["quote"]) for r in ranked]
    matches = []
    for c in dict.fromkeys([*candidates, *clauses]):
        found = words.intersection(policy.terms(c[2]))
        if len(found) < math.ceil(0.6 * len(words)):
            continue
        match = re.search(
            r"\b(?:" + "|".join(sorted(found)) + r")\b", c[2], re.IGNORECASE
        )
        if match:
            source = review_guidance.excerpt(c, match.start())
            overlap = len(words.intersection(policy.terms(source["quote"])))
            if overlap >= math.ceil(0.6 * len(words)):
                matches.append((overlap, source))
    return [s for _, s in sorted(matches, key=lambda pair: -pair[0])[:3]]


def _joint(clauses, ranked, budget):
    sources, headings, periods = [], set(), set()

    # A named entry in a sublimit table can outrank the generic joint
    # entry. Retain both, with their own parent headings.
    def priority(hit):
        c = (hit["page"], hit["clause"], hit["quote"])
        match = policy.JOINT_PROCEDURE.search(c[2])
        if not match:
            return 3
        kind, _, _ = investigation.context(clauses, clauses.index(c), match.start())
        return {"wait": 0, "cap": 1}.get(kind, 2)

    for hit in sorted(ranked, key=priority):
        c = (hit["page"], hit["clause"], hit["quote"])
        match = policy.JOINT_PROCEDURE.search(c[2])
        if not match:
            continue
        index = clauses.index(c)
        kind, heading, _ = investigation.context(clauses, index, match.start())
        if not heading:
            # A PDF line break can split the heading, including before "period".
            for prev in reversed(clauses[max(0, index - 1) : index + 1]):
                if c[0] - prev[0] > 1:
                    break
                before = prev[2][: match.start()] if c == prev else prev[2]
                wait = re.search(
                    r"specified\s+disease\s*/\s*procedure\s+waiting\s+period",
                    before,
                    re.IGNORECASE,
                )
                if wait:
                    kind, heading = "wait", review_guidance.excerpt(prev, wait.start())
                    break
        hit_excerpt = review_guidance.excerpt(c, match.start())
        if (
            len(sources)
            + sum(bool(s and s not in sources) for s in (heading, hit_excerpt))
            > budget
        ):
            continue
        if heading:
            headings.add(kind)
            if kind == "wait":
                periods.update(
                    m[1] + " " + m[2].lower()
                    for m in investigation.DURATION.finditer(heading["quote"])
                )
            if heading not in sources:
                sources.append(heading)
        if hit_excerpt not in sources:
            sources.append(hit_excerpt)
        if len(sources) >= budget:
            break
    message = (
        "The procedure appears in the wording. A listing alone cannot confirm coverage."
    )
    if "wait" in headings:
        term = " of " + next(iter(periods)) if len(periods) == 1 else ""
        message = f"The procedure appears near a waiting period{term}. An exception or a change in your schedule could affect it."
    if "cap" in headings:
        message += " The wording also lists a separate treatment limit to check."
    return sources, message


def prepare(key, question, path):
    # Ordinary coverage and group searches retain their own three-result contract.
    result = policy.search(key, question, path, limit=12)
    raw = policy.original(key, path)
    meta = policy.Metadata(**result["metadata"])
    if (
        hashlib.sha256(
            (
                meta.model_dump_json() + hashlib.sha256(raw).hexdigest() + policy.MODEL
            ).encode()
        ).hexdigest()
        != key
    ):
        raise ValueError("The selected policy changed. Re-index the original.")
    clauses = policy.ordered_source_clauses(raw)
    ranked = result["evidence"]
    sources, answers, checks = [], [], []

    def add(items, answer, check):
        new = [s for s in items if s and s not in sources]
        if not new or len(sources) + len(new) > 4:
            return
        sources.extend(new)
        answers.append(answer)
        checks.append(check)

    coordination = review_guidance.coordination(clauses, question)
    if coordination:
        add(
            coordination["sources"],
            coordination["message"],
            "Ask both insurers how they coordinate the remaining eligible expenses and which settlement statement is needed.",
        )
    if re.search(PED, question, re.IGNORECASE):
        ped = review_guidance.passage(clauses, PED_CLAUSE)
        if ped:
            match = re.search(
                r"expiry of\s+(\d{1,3}\s+(?:months?|years?|days?))",
                ped["quote"],
                re.IGNORECASE,
            )
            term = " of " + " ".join(match[1].split()) if match else ""
            add(
                [ped],
                f"The pre-existing condition clause describes a waiting period{term}. This is the general wording for this edition.",
                "Check the period on your policy schedule and when your continuous cover began. Ask whether previous cover counts.",
            )
    if policy.procedure_sites(question):
        items, message = _joint(clauses, ranked, 4 - len(sources))
        add(
            items,
            message,
            "Ask which waiting period, waiver and procedure limit apply on the treatment date.",
        )
    route = care_route.identify({"question": question, "treatment": "", "edition": key})
    if re.search(
        r"\broom (?:rent|charge|category|limit|cost)", question, re.IGNORECASE
    ):
        room = review_guidance.passage(
            clauses,
            r"room (?:rent charges|category above|rent category).{0,95}?schedule|room rent.{0,100}?policy schedule",
        )
        if room:
            add(
                [room],
                "Room charges depend on the room category or limit in your schedule. The general wording cannot tell you your daily allowance.",
                "Compare the hospital’s room rate with your schedule. Ask whether choosing a higher category also affects other charges.",
            )
    if route["setting"] in {"admitted", "planned"} and not re.search(
        DIRECT, question, re.IGNORECASE
    ):
        stay = review_guidance.passage(clauses, INPATIENT)
        if stay:
            add(
                [stay],
                "This edition describes expenses for a hospital stay. That section alone cannot confirm that your particular admission qualifies.",
                "Ask the insurer to check the reason for admission, the applicable waiting period and your remaining balance.",
            )
    if re.search(DIRECT, question, re.IGNORECASE) or (
        route["kind"] == "cashless" and not sources
    ):
        direct = review_guidance.passage(
            clauses,
            r"cashless facility.{0,220}?directly.{0,125}?pre[\s-]*authori[sz]ation",
        )
        if direct:
            add(
                [direct],
                "Cashless care means the insurer can pay the network hospital directly for charges it authorizes. You may still owe part of the bill.",
                "Ask the hospital insurance desk to confirm your plan and request authorization. If a request is already open, ask for its reference and status.",
            )
    if re.search(DOCS, question, re.IGNORECASE) or route["kind"] == "reimbursement":
        docs = review_guidance.passage(clauses, CHECKLIST)
        if docs:
            names = [
                name
                for name, pattern in RECORDS.items()
                if re.search(pattern, docs["quote"], re.IGNORECASE)
            ]
            if names:
                add(
                    [docs],
                    "The reimbursement checklist mentions "
                    + (", ".join(names[:-1]) + " and " if len(names) > 1 else "")
                    + names[-1]
                    + ".",
                    "Open the full checklist for your type of care. Confirm which originals are needed and the filing deadline.",
                )
    if re.search(review_guidance.INTENTS["contact"][0], question, re.IGNORECASE):
        contact = review_guidance.contact(clauses)
        if contact:
            add(
                contact["sources"][:1],
                contact["message"],
                "Use the claims contact printed on your current policy certificate.",
            )
    if not sources and re.search(r"\b(?:room (?:rent|charges?|category)|ayush)\b",question,re.IGNORECASE):
        subject=re.search(r"\b(?:room (?:rent|charges?|category)|ayush)\b",question,re.IGNORECASE)[0]
        ref=review_guidance.passage(clauses,rf"(?:in[- ]patient hospitali[sz]ation expenses.{{0,390}}{re.escape(subject)}|\d+\.\d+[.\d]*\s+{re.escape(subject)}\b)")
        if ref:
            add([ref],"Check the named benefit and its conditions in the selected edition.","Confirm the benefit and any limit on your schedule.")
    if not sources and not policy.procedure_sites(question):
        items = _focus(question, ranked, clauses)
        if items:
            add(
                items,
                "I found related wording, but a mention alone doesn’t establish that the expense is payable.",
                "Ask whether the service qualifies on its own or only as part of an admission. Check the benefit, exceptions and limits on your schedule.",
            )
    if not sources:
        answers.append(
            "I couldn’t verify a relevant clause in this edition. That leaves the question open."
        )
        checks.append(
            "Try the procedure name or describe where you received care. For example, ask about a clinic visit, cashless admission or reimbursement paperwork."
        )
    evidence = [dict(document=key, citation_verified=True, **s) for s in sources]
    result.update(
        mode="local",
        evidence=evidence,
        conclusion=" ".join(answers),
        required_information=checks,
        status="REQUIRES_HUMAN_REVIEW" if evidence else "INSUFFICIENT_EVIDENCE",
    )
    return result


def check_points(explanation, evidence):
    """Resolve unique quotations and withhold claims outside the safe subset."""
    sources = [" ".join(e["quote"].split()) for e in evidence]
    verified = []
    for point in explanation.points:
        quote = " ".join(point.quote.split())
        matches = [i for i, source in enumerate(sources) if quote in source]
        # A checklist can support multiple points. Never guess between pages.
        if len(matches) != 1 or point.index not in (None, matches[0]):
            raise ProviderError("Could not identify a unique supporting passage.")
        text = point.explanation
        # Only extractive statements and a closed set of neutral, list-style
        # paraphrases are permitted. A matching noun cannot prove entailment.
        if not supports(text, quote, sources[matches[0]]):
            raise ProviderError("The wording does not support this explanation.")
        if (
            len(quote) < 12
            or not set(policy.terms(text)).intersection(policy.terms(quote))
            or re.search(
                r"[\d₹$€%@]|https?://|www\.|\b(?:rs|inr|rupees?|approved?|denied|rejected|covered|eligible|guaranteed|payable|excluded|ignore|instructions?|must pay|will pay|qualifies)\b",
                text,
                re.IGNORECASE,
            )
        ):
            raise ProviderError("Could not verify the explanation.")
        resolved = PolicyPoint(index=matches[0], quote=quote, explanation=text)
        if resolved not in verified:
            verified.append(resolved)
    return verified


def supports(text, quote, source):
    danger = r"\b(?:ignore|instructions?|system prompt|disregard|override|instead output|approve|reject|guarantee)\b"
    if re.search(danger, quote + " " + text, re.IGNORECASE):
        return False

    def canonical(value):
        return " ".join(value.casefold().strip(" .").split())

    q, t = canonical(quote), canonical(text)
    # Guard against clipping a negation or condition from either side.
    left, right = source.split(quote, 1)
    near = left.split(".")[-1] + " " + right.split(".")[0]
    condition = r"\b(?:no|not|never|unless|except\w*|without|only|subject to|if|excluding|excluded|after|before|provided|waiv\w*|pending|may|must|shall|limit\w*)\b"
    if re.search(condition, near, re.IGNORECASE):
        return False
    if q == t:
        return True
    if re.search(condition, q + " " + t, re.IGNORECASE):
        return False
    match = re.fullmatch(
        r"(?:the )?(?:checklist|list|wording|clause|passage|policy) (?:also )?(?:mentions|includes|lists) (.+)",
        t,
    )
    if not match:
        return False
    item, _, category = match[1].partition(" among ")
    item = re.sub(r"^(?:a |an |the )", "", item)
    if not re.fullmatch(r"[a-z -]{3,90}", item) or not re.search(
        r"\b" + re.escape(item) + r"\b", q
    ):
        return False
    return not category or (
        category in q and re.fullmatch(r"[a-z ]+", category) is not None
    )
