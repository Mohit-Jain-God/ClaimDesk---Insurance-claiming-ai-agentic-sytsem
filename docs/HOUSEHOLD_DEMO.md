# Two patients, three records, two plans

Choose **Sen household** on the home page and select **Start new analysis**. The sample loads three fictional files only after submission. To repeat the run manually, upload the [physiotherapy invoice](../frontend/public/samples/household/invoice.png), [MRI report](../frontend/public/samples/household/report.pdf) and [surgery estimate](../frontend/public/samples/household/estimate.jpg). Filenames and upload order do not establish ownership.

> My husband needs knee surgery costing 4.5 lakh and I have physiotherapy bills of 30 thousand. We have two corporate insurance policies. How much will we need to pay?

Without files, the assistant records both expenses and asks for member IDs. Reply **Physiotherapy M101, knee surgery M102** or attach the complete set of records. A text-only estimate still needs supporting evidence before letters are available.

## Read the result

Open **Documents and evidence** to check OCR against the originals. The bill and estimated cost belong to different members. The surgery estimate documents ACL reconstruction and identifies the knee. The question uses the broader description “knee surgery”. This match is a demo assumption for evidence comparison only. It creates no diagnosis or coverage rule.

| Member and expense | Submitted | Employee plan | Dependent plan standalone | Dependent payment | Patient |
|---|---:|---|---:|---|---:|
| Priya · M101 · Physiotherapy | ₹30,000 | Cedar ₹18,000 | ₹16,400 | Harbour ₹12,000 | ₹0 |
| Aarav · M102 · ACL reconstruction | ₹4,50,000 | Harbour ₹3,52,400 | ₹2,80,000 | Cedar ₹97,600 | ₹0 |
| Household | ₹4,80,000 | ₹3,70,400 | — | ₹1,09,600 | ₹0 |

The dependent plan pays the smaller of its own benefit and the remaining eligible balance. Cedar contributes ₹1,15,600 total and Harbour contributes ₹3,64,400. These figures apply only to [fictional campus-v1 schedules](INSURANCE_API.md) and these records. No supplied schedule establishes a ₹34,000 share.

See the [financial report](assets/household/ClaimDesk-report.pdf), [ledger in integer paise](assets/household/ledger.json), [agent activity](assets/household/activity.png), [output controls](assets/household/outputs.png) and [offline English summary](assets/household/summary.wav).

![Payment flows for the two members](assets/household/sankey.png)

## Check each draft

| Member | Primary request | Secondary coordination |
|---|---|---|
| Priya | [Cedar Health](assets/household/ClaimDesk-M101-primary.pdf) | [Harbour Care](assets/household/ClaimDesk-M101-secondary.pdf) |
| Aarav | [Harbour Care](assets/household/ClaimDesk-M102-primary.pdf) | [Cedar Health](assets/household/ClaimDesk-M102-secondary.pdf) |

Each letter includes its member’s treatment, facility, cited findings, policy identifiers and payment calculation. An invoice also allows a reimbursement draft. No request is sent. In a completed cost analysis, a missing clinical finding disables that member’s letters. An explicit request to prepare drafts waits for all required evidence. Any contradiction blocks the release of the entire calculation.

## Review-only code references

The offline demo uses two narrow service descriptions in demo-pt-v1. These synthetic matching rules require a labelled physiotherapy or physical therapy procedure, a positive service line and no documented code on that record. See the [CMS therapeutic exercise discussion in A56566](https://www.cms.gov/medicare-coverage-database/view/article.aspx?articleid=56566) for 97110 and the [CMS evaluation table in MM9782, page 4](https://www.cms.gov/outreach-and-education/medicare-learning-network-mln/mlnmattersarticles/downloads/mm9782.pdf#page=4) for 97161. A reviewer must check treatment notes, time and contact requirements or evaluation complexity. A generic invoice alone supplies no code. An operator reference configured with CLAIMDESK_CODE_REFERENCE replaces the bundled patterns. These US references supply no eligibility, units or reimbursement amounts for the fictional plans.

## Reproduce

From the repository root in the [configured Python environment](../README.md#run-locally), use the following commands. Regenerating the sample is optional. The browser test requires the built app running on loopback port 8000 with offline speech and OCR installed.

```powershell
python -m samples.household
python -m pytest -q tests/test_household.py
npm --prefix frontend run build
npm --prefix frontend test -- household.spec.ts
```

The browser test renames all three files, uploads them, checks both ledgers, reads the downloaded PDF text for cross-member leakage and saves the report, drafts, chart, activity, ledger and WAV under local-output/household-desktop and local-output/household-mobile. A second test exercises clarification in chat. All records are fictional. The test uses local extraction and mock insurers.
