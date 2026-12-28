# ClaimDesk patient and buyer assessment

27 December 2026 · India · Local records workspace

**Decision.** Keep ClaimDesk as a prototype. Pause patient-facing payment advice and broad sales claims. Test one use case with a benefits support team first. Can a caregiver and a reviewer explain a disputed hospital balance faster and more accurately than they can with the same documents and a simple checklist?

## Evidence and limits

This is a technical and product walkthrough. No patient or company was interviewed. The patient questions below are invented decision scenarios. No real patient records or insurer accounts were used. A published dispute and existing services help test whether the proposed work matters. They cannot establish adoption, accuracy across hospitals or willingness to pay.

I exercised eight local API requests across five scenario groups, repeated the discharge case in desktop Chrome at 1440 × 960 and inspected the two indexed policy PDFs. I reviewed the current coverage, bill and rejection code. No Gemini call, live insurer lookup, submission, mobile test or broad regression run was made. The eight requests were deliberately chosen to expose failure modes. A percentage accuracy score would be misleading.

## Who, what, when, where, why and how

| Question | Proposed first use |
|---|---|
| Who has the problem? | An employee or caregiver with a final bill, deposit receipts and an insurer or third-party administrator message. A benefits support specialist is the repeat user. |
| What decision? | Does the hospital's stated balance match the recorded payments? Which amount is unexplained? Who can resolve it? |
| When? | When a final cashless settlement or short-payment statement arrives. An initial approval is a different state. |
| Where? | At a hospital billing desk or inside a broker's helpdesk ticket. A local desktop installation suits an assisted pilot better than an urgent family interaction. |
| Why switch? | The hospital shows its charges, the insurer shows its decision and the family has receipts. A useful product ties the three together, with a source for every amount. |
| How? | Read the documents for one episode, separate transfers from approvals, let the reviewer correct facts, reconcile in paise and prepare the next question with the relevant pages. |

## What happened in the running product

| Patient decision | Observation | Assessment |
|---|---|---|
| A. “My mother needs a ₹4,50,000 knee replacement. We have two plans. Which one first, and what will we pay?” | With two indexed personal editions and unconfirmed order, four roles ran. The app withheld a payout appropriately. Four of the six excerpts concerned braces or immobilizers. The others concerned critical illness and overseas travel. Neither directly relevant joint-replacement page was surfaced. | Safe abstention on payment. Poor preparation for the insurer call. Showing a verified page can still mislead if its subject differs. |
| B. “They are asking for ₹37,400 at discharge. Is that right?” | A bill showed ₹1,86,400 total, ₹25,000 advance and ₹1,24,000 cashless payment **received**. The checker omitted that credit, compared ₹1,61,400 with ₹37,400 and flagged ₹1,24,000. Confirmed on the desktop results screen. | Highest priority defect. The balance is arithmetically correct. The screen cautions that a discrepancy is a question, but still creates a needless dispute. |
| C. “Why is the invoice higher than the subtotal?” | On a second, deliberately simple bill, the checker detected a ₹1,600 gap between the ₹11,300 subtotal and ₹12,900 total, and two identical ₹650 dressing entries. | Useful. Ask about adjustments and the time of each service. A repeated charge alone does not establish a billing error. |
| D. “They asked for a discharge summary. What now?” | A labelled rejection produced a relevant question and draft. A natural paragraph conveying the same missing record produced neither a specific reason nor a draft. A cashless refusal that explicitly allowed reimbursement still prompted a reconsideration draft. A supplied response date was not carried into a structured next step. | The phrasing controls the result too much. Identify the type of notice before suggesting a remedy. Keep the quoted deadline, source and uncertainty visible. |
| E. “Does the medical coding agent improve this estimate?” | Both fictional ₹4,88,125 runs reported seven completed roles. With and without a printed test code, the split stayed ₹2,80,000 plus ₹2,08,125, with ₹0 patient share and two drafts. Only the code listing changed. | Correct to avoid making a code set a payout. This run demonstrates transcription, not a coding decision or a marginal benefit from a separate agent. |

For A, the indexed [ICICI Lombard edition, page 19](../local-output/issuer-downloads/complete-health-insurance-ICIHLIP25035V082425.pdf#page=19) and [HDFC ERGO edition, page 29](https://www.hdfcergo.com/docs/default-source/downloads/policy-wordings/health/optima-secure-revision-pw.pdf#page=29) both contain joint-replacement wording. Presence on a page does not establish individual coverage. For B, see the [fictional input](../local-output/fictional-discharge-review.pdf) and [desktop result](../local-output/discharge-review.png).

## How a real dispute changes the design

In a published Chennai Insurance Ombudsman decision, the insurer relied on alleged non-disclosure. The enrolment form had no place for the relevant disclosure, and the policy coverage also mattered. The insurer was directed to settle subject to the decision's terms. See [award IO/CHN/A/GI/0003/2017-2018](https://cioins.co.in/GIC/mediclaim/Individual%20Mediclaim%20-Gen27.pdf#page=77). This is one historical decision, not a prediction for another patient.

A useful assistant would ask for the actual signed enrolment or proposal form, identify the insurer's allegation and locate the corresponding question and answer. If that form is missing it would generate a request for the copy. The current rejection screen takes one letter or pasted text and produces template questions. It cannot compare those records.

Two further boundaries matter in India.

- The [IRDAI health master circular, section 18, reproduced PDF](https://elpee.co.in/wp-content/uploads/2026/11/398_Master_Circular_on_Health_Insurance_Business_29052024.pdf#page=10) describes policyholder choice for indemnity claims and coordination by the chosen insurer subject to terms. The sample employee-first rule cannot be a general recommendation. Benefit policies require different handling.
- A cashless access refusal can leave a reimbursement option. For one specific example see [HDFC ERGO Arogya Sanjeevani group wording, page 22](https://www.hdfcergo.com/docs/default-source/downloads/policy-wordings/health/arogya-sanjeevani-policy-group-pw.pdf#page=22). Do not infer a final claim rejection from the cashless decision alone.

## Are the agents earning their place?

The [guided workflow](../claimdesk/guided.py) contains seven connected local roles. The [bill and decision tools](../claimdesk/document_review.py) are separate. The independent financial check cannot catch errors in those tools. Seven executions do not establish that seven autonomous agents are required.

| Role | Actual contribution | Recommendation and evidence of value |
|---|---|---|
| Supervisor | Classifies the question and routes a coverage check according to supplied evidence. The user already selected the workflow. | Keep simple routing. Add a specialist decision only if classification reduces wrong turns between authorization, settlement, missing documents and denial. |
| Document intelligence | Reads labelled fields and flags conflicts. Unread payment types can disappear. | High value. Show all source amounts and flag unassigned money. Measure omitted payments and incorrect field assignments. |
| Medical coding | Lists codes actually printed on documents. | Fold into extraction. Only add specialist review if a code mismatch changes an evidence request. Never infer illness or coverage from the code. |
| Insurance | Retrieves genuine excerpts for personal plans and checks invented schedules in simulation. | Keep retrieval with a relevance check. Measure whether the cited page addresses the actual treatment and applicable edition. |
| Benefits | Applies deterministic coordination to simulated terms or supplied confirmed amounts. | Keep as a tested calculator. It cannot discover missing benefits. Separate hospital balance, total patient share and expected reimbursement. |
| Critic | Checks the proposed financial result before release. A prior one-paisa fault test was blocked. | Keep independent checks. Also require evidence completeness and relevance. Test an omitted insurer payment and a wrong-patient document. |
| Communication | Creates reports, drafts and audio from reviewed results. | Keep as an output service. Measure whether users identify the right recipient, missing record and next action without a follow-up call. |

The best test of an agent is to remove it and measure a specific loss against the same cases. Compare a checklist and deterministic calculator, then add extraction, evidence retrieval and document classification one at a time. Record corrections, missed credits, irrelevant clauses, elapsed reviewer time and cost. Retain a safety check even if it rarely fires.

## Patient experience and company economics

**Patient.** The task-based home screen is easier to navigate than insurance terminology. The user still has to act as the case manager. A patient can have one hospital episode that crosses the bill, coverage and rejection screens. The app does not carry a single evidence-backed account across those tasks. The personal estimate asks for numbers a family planning surgery might not yet know.

**Recommended first screen.** Ask “What is the hospital asking you to pay?” Allow “I don't know yet”. Accept a bill, receipt and insurer message together. Show where each figure came from. Put agent activity behind “How we checked this”. Prioritize an explanation and an editable next question over a count of completed roles.

**A better discharge result for case B**

> The hospital shows ₹37,400 remaining. The three entries on this bill support that balance. Bill ₹1,86,400 less deposit ₹25,000 less insurer payment recorded as received ₹1,24,000. Confirm with the billing desk that this is the final statement. This check does not confirm policy eligibility.

If the insurer amount is only authorized, the app should instead say that the posted payment is unknown and request the hospital payment ledger. It should not subtract a promised amount as a payment received.

**Buyer hypothesis.** A broker or employee-benefits support desk handling repeated cases is a better first interview than a consumer subscription buyer. [Plum already provides claims updates, policy information, a hotline and support tickets](https://www.plumhq.com/support). [IRDAI's Bima Bharosa portal](https://bimabharosa.irdai.gov.in/Home/FAQ) already provides complaint registration and tracking. ClaimDesk has to improve the quality of the evidence supplied to those channels. A hospital might value fewer clarification calls. An insurer would require a different operational and integration case. No buyer commitment has been established.

Monthly value to test = eligible cases × minutes saved per case ÷ 60 × loaded hourly staff cost, less staff correction time, software, implementation and review costs. For illustration only, 300 cases × 8 minutes ÷ 60 × ₹500/hour gives ₹20,000 monthly gross time capacity. This is neither revenue nor cash savings. A pilot must measure whether the freed time is usable.

## What would make this worth building?

1. **Before a pilot**, correct the missed cashless credit, distinguish payment from authorization, surface relevant joint-replacement clauses and separate a request for information from a refusal. Preserve a hold for contradictory or incomplete evidence.
2. **Interview five caregivers and three frontline reviewers** about their most recent case without collecting identifiable medical records. Ask what they could not answer, which documents they had, who they contacted, what they typed twice and what ultimately resolved the case. Ask the budget owner about actual volume, handling time and repeat contacts.
3. **Run a small assisted comparison** on 20 synthetic cases spanning deposits, partial payments, refunds, conflicting notices, missing documents and unfamiliar bill layouts. Have an experienced reviewer set the expected outcomes first. Alternate the order of manual and assisted work. Count time through correction, missed credits, false alarms, correct next actions and requests for more documents.
4. **Proposed pilot gate**, not a measured result. Require zero unsupported payment instructions or false final denials, at least 18 of 20 correct next actions and at least 25% lower median total handling time without a deterioration in accuracy. Stop and investigate any safety failure. A small pilot does not prove production readiness. Require an identified buyer and a privacy and access review before considering real records.

## Implementation follow-up

The observations above describe the original build. The [updated discharge check](../START-HERE.md) accepts a bill, supporting receipts and a pasted insurer message together. It shows the evidence for a reported balance and a question to ask. Approval without payment leaves the amount open. English phrase matching separates common document requests, cashless refusals and explicit claim denials. Ambiguous results need review. The [repeat walkthrough](../local-output/patient_after.log) retrieved joint replacement wording on ICICI Lombard page 19 and HDFC ERGO page 29. Neither excerpt establishes personal eligibility. The script checks whether dates enter the draft. They are deliberately displayed separately as source quotations.

This work does not establish a persistent case across planning and discharge. It cannot authenticate a receipt, check a live policy balance or interpret every bill layout. The product and buyer hypotheses remain untested with people.

## Pilot worksheet

Use only fictional materials. Ask each participant to think aloud before explaining the interface. Keep notes anonymous. A facilitator can start with the following prompts.

| Question | What to observe |
| --- | --- |
| Who would you contact first, and why? | Whether the person distinguishes a billing question from an insurer decision |
| What amount can you explain from these records? | Whether they can point to the deposit, received credit and original page |
| When would you follow up? | Whether they can locate a quoted date and recognize an uncertain deadline |
| Where would you look for proof that a payment arrived? | Whether they identify an approval as insufficient |
| Why might the requested balance differ? | Whether they ask about adjustments without assuming an overcharge |
| How would you hand this to the next person? | What they copy, edit, print, repeat or discard |

For each independently prepared exercise, record the reviewer’s expected action before running the comparison. Log an anonymous exercise ID, method, order, elapsed minutes including corrections, action chosen, missed credits, false alerts, extra document requests and any unsupported payment or denial statement. Compare matched exercises using the gates above. Do not count model calls or agent activity as customer outcomes.

## Reproduce the local observations

From the running project with the installed policy library, use the local [walkthrough script](../local-output/patient_walkthrough.py) with `python local-output/patient_walkthrough.py`. See the [request summaries](../local-output/patient_walkthrough.log) and [direct page check](../local-output/patient_source_check.log). These files remain in this workspace. The script calls loopback only and generates its own documents. There were no external model calls or retries in the walkthrough. The desktop pass independently confirmed case B. No application logic was changed by this review.
