"""approved 단계 편집 잠금 테스트 — block/field 편집과 suggestion accept만 잠긴다."""

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import Document, Stage


def _approve(session: Session, doc_id: int) -> None:
    """테스트 편의: stage를 approved로 직접 설정(워크플로우 전이 우회 — 워크플로우 라우터는 P4-T3)."""
    doc = session.get(Document, doc_id)
    doc.stage = Stage.approved
    session.add(doc)
    session.commit()


def test_block_update_locked_when_approved(client: TestClient, session: Session) -> None:
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    _approve(session, doc["id"])

    res = client.put(f"/documents/{doc['id']}/blocks/{block_id}", json={"html": "<p>x</p>"})
    assert res.status_code == 409


def test_field_update_locked_when_approved(client: TestClient, session: Session) -> None:
    doc = client.post("/documents").json()
    field_id = doc["fields"][0]["id"]
    _approve(session, doc["id"])

    res = client.patch(f"/documents/{doc['id']}/fields/{field_id}", json={"value": "x"})
    assert res.status_code == 409


def test_suggestion_accept_locked_when_approved(client: TestClient, session: Session) -> None:
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    task_id = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "보강 필요"},
    ).json()["task"]["id"]
    s = client.post(f"/tasks/{task_id}/suggestions").json()

    _approve(session, doc["id"])

    res = client.post(f"/suggestions/{s['id']}/accept", headers={"X-Role": "drafter"})
    assert res.status_code == 409
