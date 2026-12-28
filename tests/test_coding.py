import json

from tests_helpers import pdf

from claimdesk.coding import suggest
from claimdesk.documents import Document
from claimdesk.intake import inspect_documents


def test_suggestion_is_reference_scoped(tmp_path, monkeypatch):
    doc = inspect_documents(
        [
            (
                "note",
                Document(
                    "application/pdf",
                    pdf("Discharge summary\nProcedure: Fictional exercise"),
                ),
            )
        ]
    )
    monkeypatch.delenv("CLAIMDESK_CODE_REFERENCE", raising=False)
    assert not suggest(doc)
    path = tmp_path / "authorized.json"
    path.write_text(
        json.dumps(
            [
                {
                    "term": "Fictional exercise",
                    "code": "EXAMPLE",
                    "system": "fictional training set",
                    "version": "1",
                    "source": "Synthetic test assumption",
                }
            ]
        )
    )
    monkeypatch.setenv("CLAIMDESK_CODE_REFERENCE", str(path))
    (result,) = suggest(doc)
    assert (
        result["review_required"]
        and result["page"] == 1
        and result["code"] == "EXAMPLE"
    )
