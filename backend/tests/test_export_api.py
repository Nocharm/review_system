"""GET /documents/{id}/docx — approved 가드 + 응답 헤더·바디 검증."""

import io

import docx as docxlib
from fastapi.testclient import TestClient


def test_export_docx_requires_approved(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    # draft 상태에서는 다운로드 불가 → 409.
    res = client.get(f"/documents/{doc_id}/docx")
    assert res.status_code == 409


def test_export_docx_after_approve_returns_file(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})

    res = client.get(f"/documents/{doc_id}/docx")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert f'filename="document-{doc_id}.docx"' in res.headers["content-disposition"]

    parsed = docxlib.Document(io.BytesIO(res.content))
    paragraph_texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "품의서" in paragraph_texts
    assert "결재" in paragraph_texts
    assert "변경 이력" in paragraph_texts


def test_export_docx_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999/docx").status_code == 404
