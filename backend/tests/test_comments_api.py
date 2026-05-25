"""코멘트 생성 API 테스트 — Anchor+Task 자동 파생."""

from fastapi.testclient import TestClient


def _create_doc(client: TestClient) -> dict:
    return client.post("/documents").json()


def test_create_comment_derives_anchor_and_task(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]

    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "예산 근거 보강 필요"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["comment"]["body"] == "예산 근거 보강 필요"
    assert body["comment"]["author_role"] == "reviewer"
    assert body["comment"]["status"] == "open"
    assert body["comment"]["anchor_id"] is not None
    assert body["task"]["comment_id"] == body["comment"]["id"]
    assert body["task"]["block_id"] == block_id
    assert body["task"]["status"] == "open"


def test_create_comment_defaults_role_to_drafter_when_header_absent(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]
    response = client.post(
        f"/documents/{doc['id']}/comments",
        json={"block_id": block_id, "body": "오타 수정"},
    )
    assert response.status_code == 201
    assert response.json()["comment"]["author_role"] == "drafter"


def test_create_comment_invalid_role_422(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]
    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "manager"},
        json={"block_id": block_id, "body": "x"},
    )
    assert response.status_code == 422


def test_create_comment_block_not_in_document_404(client: TestClient) -> None:
    doc = _create_doc(client)
    other = _create_doc(client)
    other_block_id = other["blocks"][0]["id"]
    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": other_block_id, "body": "x"},
    )
    assert response.status_code == 404


def test_list_comments_and_tasks(client: TestClient) -> None:
    doc = _create_doc(client)
    b0 = doc["blocks"][0]["id"]
    b1 = doc["blocks"][1]["id"]
    client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": b0, "body": "코멘트1"},
    )
    client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": b1, "body": "코멘트2"},
    )

    comments = client.get(f"/documents/{doc['id']}/comments")
    tasks = client.get(f"/documents/{doc['id']}/tasks")
    assert comments.status_code == 200
    assert tasks.status_code == 200
    assert [c["body"] for c in comments.json()] == ["코멘트1", "코멘트2"]
    assert len(tasks.json()) == 2
    assert {t["title"] for t in tasks.json()} == {"코멘트1", "코멘트2"}


def test_list_for_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999/comments").status_code == 404
    assert client.get("/documents/9999/tasks").status_code == 404
