# ClaimDesk AI · feature tour

[Download the 46-second captioned recording](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/tour.mp4) · [Open the sample request letter](assets/reliability/draft.pdf) · [Hear the 38-second audio summary](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/summary.wav)

The examples below come from the local app. The examples use fictional patients, employers, bills and plan amounts. The officer exercise uses published policy wording. Gemini was off for the recording.

![Six editable examples in Explore demo](assets/reliability/scenarios.png)

## 1. Emergency admission

Choose **Pending**, then **Check my next step**. The hospital has already raised the request. ClaimDesk prepares a question about the existing reference and outstanding documents. Switching to **Declined** clears that answer and changes the action.

![Follow up on the existing request](assets/reliability/pending.png)

## 2. Conflicting reports

Select **Check this case**. One record refers to the left knee and another to the right. The application stops before displaying a payment estimate. Choose **Replace with corrected report** and check again.

![A conflict blocks the cost estimate until corrected](assets/reliability/conflict.png)

## 3. Two insurance policies

The corrected records and the **Two insurance policies** example use the same simulated plans. Open **How we checked this** and select **Independent check**. Cedar Health contributes ₹1,43,392.68. The eligible balance limits Harbour Care to ₹20,932.52, even though its standalone benefit is higher. The patient share for these fictional terms is zero.

![The seven roles and the reconciled simulated contributions](assets/reliability/verification.png)

Inspect [the full result](assets/reliability/agents.png), [the pre-authorization PDF](assets/reliability/draft.pdf) or the [spoken estimate](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/summary.wav). The PDF is a draft for review.

## 4. A balance that looks wrong

Confirm the figures and click **Reconcile payments**. The hospital is asking for ₹15,000, but only ₹10,000 remains after credits. Change the deposit from ₹20,000 to ₹15,000 and confirm again. The new balance should match the request.

![The posted payments leave a ₹5,000 discrepancy](assets/reliability/balance.png)

## 5. Cashless declined

Choose **Review my letter**. Check the reason against the source and edit the request for clarification. A refusal of direct billing leaves reimbursement eligibility open.

![Reason for the refusal and an editable review request](assets/reliability/declined.png)

## 6. Officer review

Select **PRUHealth Group**, then **Request practice review**. Open the findings and compare them to the cited pages. Revise the response, confirm review and use **Show reply to employee**. The response stays in this tab.

![Officer practice session with policy evidence and a draft response](assets/reliability/review.png)

The [workplace flow](GROUP_INSURANCE.md) uses separate operations, HR and employee accounts. Compare the [employee question](assets/reliability/employee.png) with the [officer’s private review](assets/reliability/officer.png).

## Three-minute live presentation

Start the [records app](../README.md#run-locally) offline. Open [Explore demo](http://127.0.0.1:8000/#demo). No login, bill or medical code is needed for the practice scenarios. Index the public editions beforehand for officer review. Keep all entries fictional.

| Time | Show | Explain |
|---|---|---|
| 0:00–0:30 | From Home, choose **I’m at the hospital now**, **Pending**, then **Check my next step**. | “A family needs the existing request reference and the next outstanding document. The app gives them a question to ask the hospital.” |
| 0:30–1:20 | In **Explore demo**, choose **Conflicting reports**. Run **Check this case**, replace the report with the corrected one, then check again. | “The documents disagree on the treatment side. We hold payment estimates until the conflict is resolved. The same extraction and verification path runs again.” |
| 1:20–1:45 | Show the two simulated contributions, open the draft and play part of the audio. | “The calculated contributions are ₹1,43,392.68 and ₹20,932.52. The plans are fictional. The server checks the amounts before generating a draft.” |
| 1:45–2:15 | Choose **All scenarios**, **A balance that looks wrong**, confirm the example inputs and **Reconcile payments**. | “₹2 lakh minus ₹1.7 lakh paid by insurers and a ₹20,000 deposit leaves ₹10,000. The hospital asked for ₹15,000. Ask for the missing ₹5,000 explanation.” |
| 2:15–3:00 | Open **Officer review**, select PRUHealth Group, request practice review and check the evidence. Edit the draft, acknowledge review and show the reply. | “The source is a public policy. The employer schedule is missing. An officer can ask about a waiver without promising payment. This practice reply stays on screen.” |

For a shorter presentation, use the [recorded tour](assets/reliability/tour.mp4) and pause on the independent check and the discharge balance.

---

## Archived walkthrough for the historical case workspace

Use the full offline workspace after [setup](../README.md). Confirm the green Local mode indicator, working speakers and Demo Mutual Learning Plan version 1. Keep [invoice.pdf](../samples/interview/invoice.pdf), [conflict.pdf](../samples/interview/conflict.pdf) and [corrected.pdf](../samples/interview/corrected.pdf) together. All three are fictional. Leave model consent off. The initial page should be idle.

| Time | Action and narration |
|---|---|
| 0:00–0:20 | “A family has two employer plans. Adding their limits doesn’t tell them what they will owe. The employee plan can change with the patient, and the second plan cannot pay twice for the same expense.” Point to the household example, then start with a fresh upload. |
| 0:20–0:40 | Upload invoice.pdf. Type **How much will I pay after both plans?** Select **Start new analysis**. In **Documents and evidence**, show Zoya, M103, the dated hip replacement and quoted invoice total. |
| 0:40–1:00 | Open **Agent activity**. Show extraction, both schedule reads and reconciliation. In **Assistant** ask **How much did the second insurer contribute and why?** Select the Learning Plan under Policy source and ask **What is the room rent limit?** Open clause 1.4. The schedule is still needed. This separate wording does not determine campus payments. |
| 1:00–1:28 | Return to **Financial breakdown**. The ₹7,82,345.67 eligible bill hits Cedar’s ₹2,80,000 remaining limit. Harbour’s independent ₹3,80,000 benefit is below the ₹5,02,345.67 residue. The patient owes ₹1,22,345.67. Select a flow and toggle percentages. |
| 1:28–1:43 | On **Overview** select **Compare scenarios**, check **Use only primary insurance**, and select **Calculate comparison**. Removing secondary cover adds ₹3,80,000 to the share. Select **Restore original**. |
| 1:43–2:10 | Select **Edit details**. Attach invoice.pdf and conflict.pdf together. Select **Recheck analysis**. Point out right versus left hip and the unavailable outputs. Submit invoice.pdf with corrected.pdf and select **Resume analysis**. Confirm the same amounts return after the new evidence passes review. |
| 2:10–2:35 | Open **Generated outputs**. Download primary and secondary drafts and the financial report. Point to the revision and draft markings. Select English, **Generate audio**, then play the opening sentence. Show Hindi and Marathi as additional offline options. |
| 2:35–3:00 | “FastAPI hosts React and a checkpointed LangGraph. Seven roles share a case. Python verifies the money independently. We tested 1,200 generated contracts, 32 labelled documents and 31 workflow scenarios. These are synthetic benchmarks. Insurers are simulated and today’s run uses no live model.” |

## Fallback

If a provider is unavailable, stay in local mode. If the machine cannot run the demo, introduce the [silent browser recording](assets/offline-walkthrough.webm) as a **previously recorded offline synthetic run**. Pause it at the evidence, flow and recovery steps and play the [separate real WAV](assets/outputs/summary.wav). Never represent playback as live inference. The [primary](assets/outputs/ClaimDesk-primary.pdf), [secondary](assets/outputs/ClaimDesk-secondary.pdf), [report](assets/outputs/ClaimDesk-report.pdf) and [integer-paise ledger](assets/outputs/ledger.json) also work offline.

For extra time, start the missing schedule sample. Confirm that M108 pauses. Supply S108, resume, refresh and inspect the new revision. For the original two-member example see the [worked comparison](STAGE_5_EVALUATION.md#financial-verification).
