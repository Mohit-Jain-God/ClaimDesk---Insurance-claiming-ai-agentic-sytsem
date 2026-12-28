# Three-minute walkthrough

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
