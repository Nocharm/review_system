"""Suggestion 생성·목록 API 테스트."""

import pytest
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


def test_accept_updates_block_and_resolves_task_comment(client: TestClient) -> None:
    doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()

    res = client.post(f"/suggestions/{s['id']}/accept", headers={"X-Role": "drafter"})
    assert res.status_code == 200
    assert res.json()["status"] == "accepted"

    block = client.get(f"/documents/{doc['id']}").json()["blocks"][0]
    assert block["html"] == s["after_html"]  # 본문이 after_html로 갱신

    tasks = client.get(f"/documents/{doc['id']}/tasks").json()
    assert tasks[0]["status"] == "resolved"
    assert tasks[0]["resolved_by"] == "drafter"
    comments = client.get(f"/documents/{doc['id']}/comments").json()
    assert comments[0]["status"] == "resolved"


def test_accept_marks_other_pending_on_same_block_stale(client: TestClient) -> None:
    doc = client.post("/documents").json()
    doc_id = doc["id"]
    block_id = doc["blocks"][0]["id"]
    t1 = client.post(
        f"/documents/{doc_id}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "첫째"},
    ).json()["task"]["id"]
    t2 = client.post(
        f"/documents/{doc_id}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "둘째"},
    ).json()["task"]["id"]
    s1 = client.post(f"/tasks/{t1}/suggestions").json()
    client.post(f"/tasks/{t2}/suggestions")

    client.post(f"/suggestions/{s1['id']}/accept")

    s2_after = client.get(f"/tasks/{t2}/suggestions").json()[0]
    assert s2_after["status"] == "stale"  # 정책 B: 같은 블록 다른 pending → stale
    tasks = {t["id"]: t for t in client.get(f"/documents/{doc_id}/tasks").json()}
    assert tasks[t2]["status"] == "open"  # stale 제안의 작업은 아직 open


def test_accept_non_pending_returns_409(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    client.post(f"/suggestions/{s['id']}/accept")
    assert client.post(f"/suggestions/{s['id']}/accept").status_code == 409


def test_reject_does_not_touch_block(client: TestClient) -> None:
    doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    res = client.post(f"/suggestions/{s['id']}/reject")
    assert res.status_code == 200
    assert res.json()["status"] == "rejected"
    block = client.get(f"/documents/{doc['id']}").json()["blocks"][0]
    assert block["html"] == ""  # 거절은 본문 불변


def test_reject_non_pending_returns_409(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    client.post(f"/suggestions/{s['id']}/reject")
    assert client.post(f"/suggestions/{s['id']}/reject").status_code == 409


def test_accept_missing_suggestion_404(client: TestClient) -> None:
    assert client.post("/suggestions/9999/accept").status_code == 404


def test_reject_keeps_task_and_comment_open(client: TestClient) -> None:
    doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    client.post(f"/suggestions/{s['id']}/reject")
    tasks = client.get(f"/documents/{doc['id']}/tasks").json()
    assert tasks[0]["status"] == "open"  # 거절은 작업을 resolve하지 않음
    comments = client.get(f"/documents/{doc['id']}/comments").json()
    assert comments[0]["status"] == "open"


def test_create_suggestion_sanitizes_provider_output(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """프로바이더가 악성 HTML을 돌려줘도 저장 전에 새니타이즈된다(보안 경계)."""
    from app.api import suggestions
    from app.llm.base import SuggestionDraft

    class _EvilProvider:
        def generate_suggestion(self, *, original_html: str, task_context: str) -> SuggestionDraft:
            return SuggestionDraft(
                after_html="<p>ok</p><script>alert(1)</script>",
                assistant_reply="x",
            )

    monkeypatch.setattr(suggestions, "get_provider", lambda: _EvilProvider())

    _doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    assert "<script>" not in s["after_html"]
    assert "alert(1)" not in s["after_html"]  # clean_content_tags가 콘텐츠까지 제거
