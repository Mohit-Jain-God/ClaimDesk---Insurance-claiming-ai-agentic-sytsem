# Engineering decisions

| Decision | Reason and consequence |
| --- | --- |
| Use the assessment lesser-of rule with supplied payer order and normal benefits | The starter specifies one calculation step. Inferring eligibility or a deductible would require policy terms and independent tests. The sample PDFs supply inputs only. |
| Limit offline extraction to labelled statements | The demo can show a source page for each value and decline ambiguous inputs. PyMuPDF supplies native text and renders scans. Pillow normalizes images and Tesseract reads them locally. |
| Keep the API stateless | FastAPI, Pydantic, multipart parsing and Uvicorn support the entry workflow. No saved patient record or checkpoint is needed for a single submission. |
| Ship one frontend build with the API | React and TypeScript handle form state and accessibility. Vite builds local assets, including Inter and Lucide icons. The browser requires one origin. |
| Limit current question handling to a local phrase router | A repeatable cost explanation can use the validated ledger directly. Live providers and a seven-role graph require separate permissions, evaluation and recovery tests. |
| Use independent financial and browser tests | Pytest and HTTPX exercise domain and API contracts. Playwright drives installed Chrome against the running service. Test fixtures stay outside inference. |
