"""Suggestion 생성·목록 API 테스트."""

from fastapi.testclient import TestClient


def _doc_block_task(client: TestClient, body: str = "보강 필요") -> tuple[dict, int, int]:
    """문서 1건 + 첫 블록 코멘트 1건(→작업 자동 파생)을 만들고 (doc, block_id, task_id)."""
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    created = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": body},
    ).json()
    return doc, block_id, created["task"]["id"]


def test_create_suggestion_generates_diff_and_assistant_message(client: TestClient) -> None:
    _doc, block_id, task_id = _doc_block_task(client)
    res = client.post(f"/tasks/{task_id}/suggestions")
    assert res.status_code == 201
    s = res.json()
    assert s["status"] == "pending"
    assert s["block_id"] == block_id
    assert s["before_html"] == ""  # 새 문서 블록은 빈 HTML
    assert "보강 필요" in s["after_html"]
    assert "<ins>" in s["diff_html"]
    roles = [m["role"] for m in client.get(f"/tasks/{task_id}/messages").json()]
    assert roles == ["assistant"]


def test_messages_interleave_user_then_assistant(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    client.post(f"/tasks/{task_id}/messages", json={"content": "친절하게 바꿔줘"})
    client.post(f"/tasks/{task_id}/suggestions")
    roles = [m["role"] for m in client.get(f"/tasks/{task_id}/messages").json()]
    assert roles == ["user", "assistant"]


def test_list_suggestions(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    client.post(f"/tasks/{task_id}/suggestions")
    client.post(f"/tasks/{task_id}/suggestions")
    listed = client.get(f"/tasks/{task_id}/suggestions").json()
    assert len(listed) == 2
    assert [s["id"] for s in listed] == sorted(s["id"] for s in listed)


def test_create_suggestion_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/suggestions").status_code == 404
