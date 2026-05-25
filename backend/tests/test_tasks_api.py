"""작업 resolve / 메시지 API 테스트."""

from fastapi.testclient import TestClient


def _doc_with_comment(client: TestClient) -> dict:
    """문서 1건 + 첫 블록에 코멘트 1건(→작업 자동 파생)을 만들고 결과를 반환."""
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    created = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "보강 필요"},
    ).json()
    return {"doc": doc, "comment": created["comment"], "task": created["task"]}


def test_resolve_task_also_resolves_linked_comment(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    doc_id = ctx["doc"]["id"]
    task_id = ctx["task"]["id"]
    block_id = ctx["doc"]["blocks"][0]["id"]
    block_html_before = ctx["doc"]["blocks"][0]["html"]

    response = client.post(f"/tasks/{task_id}/resolve", headers={"X-Role": "drafter"})
    assert response.status_code == 200
    task = response.json()
    assert task["status"] == "resolved"
    assert task["resolved_at"] is not None
    assert task["resolved_by"] == "drafter"

    # 연결된 코멘트도 resolved
    comments = client.get(f"/documents/{doc_id}/comments").json()
    assert comments[0]["status"] == "resolved"
    assert comments[0]["resolved_at"] is not None

    # 블록 본문(HTML)은 변경되지 않음 (수동 완료는 본문 불변)
    block = client.get(f"/documents/{doc_id}").json()["blocks"][0]
    assert block["id"] == block_id
    assert block["html"] == block_html_before


def test_resolve_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/resolve").status_code == 404


def test_post_and_list_chat_messages(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    task_id = ctx["task"]["id"]

    posted = client.post(f"/tasks/{task_id}/messages", json={"content": "이 코멘트 반영해줘"})
    assert posted.status_code == 201
    msg = posted.json()
    assert msg["role"] == "user"  # Phase 2는 user 메시지만 (assistant는 Phase 3)
    assert msg["content"] == "이 코멘트 반영해줘"

    listed = client.get(f"/tasks/{task_id}/messages")
    assert listed.status_code == 200
    assert [m["content"] for m in listed.json()] == ["이 코멘트 반영해줘"]


def test_post_message_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/messages", json={"content": "x"}).status_code == 404


def test_list_messages_missing_task_404(client: TestClient) -> None:
    assert client.get("/tasks/9999/messages").status_code == 404


def test_post_empty_message_rejected(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    task_id = ctx["task"]["id"]
    assert client.post(f"/tasks/{task_id}/messages", json={"content": ""}).status_code == 422
