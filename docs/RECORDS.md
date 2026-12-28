# ClaimDesk with your records

Run the [local setup](../README.md#run-locally) and open [ClaimDesk](http://127.0.0.1:8000/). The standard launchers start the records workspace on loopback. Nothing is prefilled. **My policies** uses only the selected wording and confirmed amounts. **Try sample plans** starts a separate fictional simulation with no personal policy information. Switching modes clears the form. Neither mode connects to an insurer account.

Follow the [three steps](../START-HERE.md) for one expense. Add a second policy when both cover the same patient. Confirm the payment order with the insurers before requesting a personal estimate. The full bill includes charges that may be outside the eligible amount. Use statements for the eligible amount, first payment and any second plan's benefit on its own. Check each figure before calculating. Complete supporting records can produce a draft request for each plan before settlement. No requests are sent.

## Find your policy

Open [Policy library](http://127.0.0.1:8000/#library). Select a policy, pick an example or type a question, then choose **Search policy**. Try “Can the hospital get paid directly?” or “Which documents do I need for reimbursement?” No invoice or code is needed. Read the guidance and next step, then use **Read passage** and **Open page** to check the context. An absent term does not establish an exclusion. If the result is unclear, describe admission, clinic care, payment or the procedure.

Select **Policy library** and match the insurer, product and UIN to your own contract. The indexed versions are fixed references. An earlier edition, rider or employer-specific endorsement may differ. Select a result to inspect the original page. A verified page match only means the text appears on that page. It cannot establish eligibility or payment.

| Issuer and product | UIN | PDF source | Pages |
|---|---|---|---:|
| Prudential Health India · PRUHealth Group | PRUHLGP27037V012627 | [Issuer downloads](https://prudentialhealth.in/downloads) | 82 |
| ICICI Lombard · Complete Health Insurance | ICIHLIP25035V082425 | [IDFC FIRST Bank copy of insurer wording](https://www.idfcfirst.bank.in/content/dam/idfcfirstbank/pdf/insurance/complete-health-insurance-ICIHLIP25035V082425.pdf) | 32 |
| HDFC ERGO · my Optima Secure | HDFHLIP25041V062425 | [Issuer PDF](https://www.hdfcergo.com/docs/default-source/downloads/policy-wordings/health/optima-secure-revision-pw.pdf) | 53 |

ICICI Lombard’s main website returned HTTP 403 during the download. The bank-hosted version identifies the insurer, product and UIN on page 1. The separate PRUHealth and PRUHealth Guardian documents both printed PRUHLIP27036V012627 on the first page. Neither is included. This library has no verified agreement about which insurer pays first for an individual patient.

The command `python -m claimdesk.public_policies` imports these three versions. It uses a local copy when available, checks the pinned SHA-256, product and UIN, then indexes each original PDF separately. Changed documents need a new review. Download and indexing only occur on an explicit command. PDFs live under local-output/issuer-downloads. The separate local-output/records/policies.sqlite stores original PDFs, metadata and vectors. The **Index your policy wording** control adds a user-supplied edition. Use general wording without personal identifiers. The index persists on disk and anyone with access to this workspace can open its PDFs.

## Estimate a share

1. In **Statement calculator**, use a short reference for each independent expense. Upload an optional statement or type the three amounts. Use one expense per entry. Read attachments before calculating.
2. Check the eligible expense, actual primary payment and independently established secondary benefit for the same eligible expense. Unknown benefits stay blank. A hospital total, sum insured or general coverage limit cannot substitute for a confirmed amount. If either insurer has not determined the benefit, obtain the relevant statement first.
3. Review extracted fields against each source page, confirm the amounts and payer order, then select **Calculate estimate**. The estimate uses the lesser of the independent secondary benefit and the unpaid eligible balance. It excludes non-eligible charges and assumes that the supplied benefit amounts already account for any applicable shared limits. Confirm this method applies to the contract. Use **Print or save PDF** for a copy.

For automated matching, use labelled lines such as “Eligible amount”, “Primary paid” and “Secondary normal benefit”. A duplicate or conflicting amount blocks release. OCR and layout matching can miss fields. Review unfamiliar forms manually. Statement uploads are processed on request without saving case history. Refresh or clear the session to discard the browser form. No approval or submission is made.

## Gemini

The server reads only the Gemini configuration and live switch from the root .env. Existing process variables take precedence. Set CLAIMDESK_LIVE=1, GEMINI_MODEL and GEMINI_API_KEY on the server to enable the controls. The PowerShell launcher's -Offline flag disables them. No key is required for offline review. No call occurs on page load.

- **Question review** sends the question only, after explicit consent, to identify the request and amounts.
- **Statement calculator** can request a vision review of one file at a time. The entire chosen file leaves the device if approved. Proposed evidence is checked against locally observed text. Vision values never determine a payout.
- **Policy library** uses local MiniLM embeddings, keyword ranking and targeted section searches. To request a separate AI explanation, tick the Gemini permission box for this search and choose **Review with Gemini**. This sends the question and up to four short passages from one edition. The PDF, embeddings and account records stay local. No passages means no external request. The server checks that each model quotation is present. Check interpretations yourself against the linked pages. If the provider fails or a quote cannot be verified, the current search result stays visible with a notice. No second request is needed.

Use fictional records only. The public policy and records tools run without an account. The [workplace area](GROUP_INSURANCE.md) uses local accounts. This prototype has no production patient-data security assessment. Keep it on a trusted device. Never share keys, personal documents or insurer login credentials in chat. The demo case archive and mock member directory are unavailable here.

## Verify

From the repository root, run these checks after indexing the public editions. For the browser run, keep the records launcher running on port 8000.

```powershell
python -m pytest -q tests/test_records.py tests/test_policy.py
python -m pytest -qs tests/measure_records.py tests/measure_stage2.py
$env:CLAIMDESK_RECORDS_TEST = '1'
$env:CLAIMDESK_URL = 'http://127.0.0.1:8000'
npm --prefix frontend test -- --project=desktop guided.spec.ts records.spec.ts
```

The browser regression uses generated inputs and local processing. The separate legacy suite requires the [isolated fixture environment](BROWSER_TESTING.md). Neither test suite needs Gemini credentials.
