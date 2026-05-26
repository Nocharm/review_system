"""워크플로우(submit/approve/reject)·이벤트 목록 API 테스트."""

from fastapi.testclient import TestClient


def _new_doc(client: TestClient) -> int:
    return client.post("/documents").json()["id"]


def test_submit_drafter_draft_to_review(client: TestClient) -> None:
    doc_id = _new_doc(client)
    res = client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    assert res.status_code == 200
    body = res.json()
    assert body["stage"] == "review"
    assert body["status"] == "normal"
    assert body["reject_reason"] is None


def test_submit_wrong_role_403(client: TestClient) -> None:
    doc_id = _new_doc(client)
    res = client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "reviewer"})
    assert res.status_code == 403


def test_submit_wrong_stage_409(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    assert res.status_code == 409


def test_approve_approver_review_to_approved(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})
    assert res.status_code == 200
    assert res.json()["stage"] == "approved"


def test_approve_wrong_role_403(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "drafter"})
    assert res.status_code == 403


def test_approve_wrong_stage_409(client: TestClient) -> None:
    doc_id = _new_doc(client)
    res = client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})
    assert res.status_code == 409  # stage가 draft인 채 approve 시도


def test_reject_review_to_draft_with_reason(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(
        f"/documents/{doc_id}/reject",
        headers={"X-Role": "reviewer"},
        json={"reason": "근거 자료 보강 필요"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["stage"] == "draft"
    assert body["status"] == "rejected"
    assert body["reject_reason"] == "근거 자료 보강 필요"


def test_reject_empty_reason_422(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(
        f"/documents/{doc_id}/reject", headers={"X-Role": "reviewer"}, json={"reason": ""}
    )
    assert res.status_code == 422


def test_reject_wrong_role_403(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(
        f"/documents/{doc_id}/reject",
        headers={"X-Role": "drafter"},
        json={"reason": "x"},
    )
    assert res.status_code == 403


def test_resubmit_clears_rejected(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(
        f"/documents/{doc_id}/reject",
        headers={"X-Role": "reviewer"},
        json={"reason": "x"},
    )
    res = client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    assert res.status_code == 200
    body = res.json()
    assert body["stage"] == "review"
    assert body["status"] == "normal"
    assert body["reject_reason"] is None


def test_workflow_events_recorded_and_listed(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})

    events = client.get(f"/documents/{doc_id}/workflow-events").json()
    assert [e["event_type"] for e in events] == ["submit", "approve"]
    assert [e["from_stage"] for e in events] == ["draft", "review"]
    assert [e["to_stage"] for e in events] == ["review", "approved"]
    assert [e["actor_role"] for e in events] == ["drafter", "approver"]
    assert all(e["reason"] is None for e in events)


def test_reject_event_records_reason(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(
        f"/documents/{doc_id}/reject",
        headers={"X-Role": "reviewer"},
        json={"reason": "근거 부족"},
    )
    events = client.get(f"/documents/{doc_id}/workflow-events").json()
    assert events[-1]["event_type"] == "reject"
    assert events[-1]["reason"] == "근거 부족"
    assert events[-1]["from_stage"] == "review"
    assert events[-1]["to_stage"] == "draft"


def test_workflow_events_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999/workflow-events").status_code == 404


def test_reject_approver_also_allowed(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    res = client.post(
        f"/documents/{doc_id}/reject",
        headers={"X-Role": "approver"},
        json={"reason": "x"},
    )
    assert res.status_code == 200
    assert res.json()["stage"] == "draft"
    assert res.json()["status"] == "rejected"


def test_approve_when_already_approved_409(client: TestClient) -> None:
    doc_id = _new_doc(client)
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})
    res = client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})
    assert res.status_code == 409
