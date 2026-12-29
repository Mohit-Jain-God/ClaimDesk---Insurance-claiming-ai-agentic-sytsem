# Checking the policy search

A reviewer selects one edition by product identifier. The index and original pages stay on disk locally. Local embeddings, lexical matches and question-specific ranking select candidates. Verify quoted text and page numbers against the pinned original before showing evidence. Optional Gemini receives only the opted-in question and matching passages in this flow. It cannot change the edition or provide a benefit amount.

## Source register

The [edition manifest](../claimdesk/public_policies.py) contains the exact SHA-256 pins, download routine and offline import path. Public wording can change. Reject changed bytes until the edition is reviewed. Verification on 28 December 2026 used the following local editions.

| Wording | UIN | PDF pages | Verification |
|---|---|---:|---|
| [PRUHealth Group](https://prudentialhealth.in/api/media/pruinhlth-prod-prd-yoh0kt-asia-south1-bkt-pinnacle-corp-p2/pinnacle/PRU_Health_Group_Tn_C_f446d5e94d/PRU_Health_Group_Tn_C_f446d5e94d.pdf) | PRUHLGP27037V012627 | 82 | Issuer download matched the pinned bytes. |
| [my: Optima Secure](https://customer-portal-assets.hdfcergo.com/assets/v2/docs/default-source/downloads/policy-wordings/health/optima-secure-revision/optima-secure-revision-pw-647504209314.pdf) | HDFHLIP25041V062425 | 53 | Old link returned HTTP 406. Alternate HDFC ERGO URL matched the same bytes. |
| [Complete Health Insurance](https://www.idfcfirst.bank.in/content/dam/idfcfirstbank/pdf/insurance/complete-health-insurance-ICIHLIP25035V082425.pdf) | ICIHLIP25035V082425 | 32 | Indexed copy from a bank distributor. No new issuer confirmation. |

For the group example, open PDF pages 32–33 for waiting-period language and joint procedures, page 40 for multiple policies, page 43 for reimbursement documentation and page 58 for further conditions. Check the employer schedule and endorsements separately. Never infer the applicable benefit, waiver or remaining balance solely from a public PDF. No universal regulatory rule about payer order was verified here.

## Evidence quality

Run the [reliability evaluation](FINAL_EVALUATION.md) after indexing. For 50 PRUHealth Group questions the first five results included 52 of 53 labelled target pages. All required targets appeared for 49 of 50 questions. All 88 evaluated citations matched the checked source. The missed development query was “Does my plan include room rent?” with page 10 as its labelled target. A missing result should lead to a wording or schedule check.

The older public-edition check returned six exact citations per edition. The 50-question benchmark measures only the group wording. An exact quote establishes provenance. Its relevance and completeness still need review. The local safety test rejected 20 of 20 deliberately unsupported proposals. No external model accuracy is implied.
