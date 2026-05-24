"""Document CRUD API tests."""

from fastapi.testclient import TestClient


def test_create_document_seeds_template(client: TestClient) -> None:
    response = client.post("/documents")
    assert response.status_code == 201
    body = response.json()
    assert body["stage"] == "draft"
    assert body["status"] == "normal"
    assert len(body["fields"]) == 7
    assert len(body["blocks"]) == 6
    assert {f["key"] for f in body["fields"]} >= {"title", "amount"}
    assert [b["section"] for b in body["blocks"]][0] == "purpose"


def test_get_document(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    response = client.get(f"/documents/{doc_id}")
    assert response.status_code == 200
    assert response.json()["id"] == doc_id


def test_get_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999").status_code == 404


def test_update_field_value(client: TestClient) -> None:
    body = client.post("/documents").json()
    doc_id = body["id"]
    field_id = body["fields"][0]["id"]
    response = client.patch(
        f"/documents/{doc_id}/fields/{field_id}", json={"value": "신규 장비 구매"}
    )
    assert response.status_code == 200
    assert response.json()["value"] == "신규 장비 구매"


def test_update_block_sanitizes_html(client: TestClient) -> None:
    body = client.post("/documents").json()
    doc_id = body["id"]
    block_id = body["blocks"][0]["id"]
    response = client.put(
        f"/documents/{doc_id}/blocks/{block_id}",
        json={"html": '<p onclick="x()">목적<script>bad()</script></p>'},
    )
    assert response.status_code == 200
    html = response.json()["html"]
    assert "onclick" not in html
    assert "script" not in html
    assert "목적" in html


def test_update_missing_field_404(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    response = client.patch(f"/documents/{doc_id}/fields/9999", json={"value": "x"})
    assert response.status_code == 404


def test_update_missing_block_404(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    response = client.put(f"/documents/{doc_id}/blocks/9999", json={"html": "<p>x</p>"})
    assert response.status_code == 404


def test_endpoints_reject_cross_document_access(client: TestClient) -> None:
    # doc_a의 필드/블록을 doc_b URL로 접근하면 소유권 가드가 404를 반환해야 한다 (문서 간 누수 방지).
    doc_a = client.post("/documents").json()
    doc_b_id = client.post("/documents").json()["id"]
    a_field_id = doc_a["fields"][0]["id"]
    a_block_id = doc_a["blocks"][0]["id"]

    field_resp = client.patch(f"/documents/{doc_b_id}/fields/{a_field_id}", json={"value": "x"})
    block_resp = client.put(f"/documents/{doc_b_id}/blocks/{a_block_id}", json={"html": "<p>x</p>"})
    assert field_resp.status_code == 404
    assert block_resp.status_code == 404
