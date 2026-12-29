---
name: rag-engineering
description: Implement or verify versioned ClaimDesk policy retrieval and page citations.
---

Read docs/INTELLIGENCE.md and claimdesk/policy.py. Ingest an unfamiliar synthetic PDF twice and then a changed edition. Check the stored hashes and exact source pages. Exercise paraphrases, an unrelated question and an identical clause number in a different product. Run tests/test_policy.py and tests/measure_stage2.py with real local embeddings. Deliver Recall@3, citation matches and observed isolation failures. Keep external documents and the SQLite index outside Git.

## Reliability check

Open the original page for each labelled miss. Compare the library and investigation results against the same edition. Test negation outside the quote, fabricated checklist items and instructions inside retrieved text with tests/test_claimdesk_review.py. Preserve uncertainty on insufficient evidence.
