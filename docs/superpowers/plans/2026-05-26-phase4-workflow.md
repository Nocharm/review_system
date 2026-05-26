# Phase 4 — Workflow & Role Enforcement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 품의문서 단계 전이(submit/approve/reject) API를 추가하고, 전이를 역할×단계로 서버에서 강제하며, approved 단계에서 본문 편집을 잠그고, 모든 전이를 `WorkflowEvent`로 기록한다.

**Architecture:** 새 `WorkflowEvent` 테이블에 모든 전이가 기록된다. 신규 `app/api/workflow.py` 라우터가 4개 엔드포인트(submit/approve/reject + 이벤트 목록)를 제공한다. 편집 잠금은 공용 `ensure_editable(doc)` 가드를 본문 내용 변경 3엔드포인트(블록 PUT, 필드 PATCH, 제안 수락)에 적용한다.

**Tech Stack:** FastAPI · SQLModel · SQLite · Pydantic v2 · pytest · ruff. (LLM·diff·문서 모델·docx 등 기존 인프라 재사용.)

---

## Context

스펙(`docs/spec.md` L87–101) 워크플로우 상태머신:
```
draft ──submit(drafter)──▶ review ──approve(approver)──▶ approved ──▶ (.docx export)
  ▲                          │
  └──── reject(reviewer|approver) ─┘  (stage→draft, status→rejected, 사유 필수)
```

**불변식 (이 계획이 강제):**
- **단계(stage)와 상태(status) 분리.** `reject` 시 `stage=draft`, `status=rejected`, `reject_reason` 필수. `submit` 시 `status=normal`로 자동 초기화(재제출 흐름).
- **전이는 역할×단계로 서버에서 강제** — 권한·단계 위반은 403/409로 명확히 거부.
- **approved 단계 = 문서 편집 잠금** — 본문 콘텐츠를 바꾸는 엔드포인트만 (block PUT, field PATCH, suggestion accept). 코멘트·챗·제안 생성/거절은 허용(부수 상태이며 approved 후엔 UI에서 surface되지 않는 게 일반적이지만 서버는 막지 않음).
- **모든 전이는 `WorkflowEvent`로 기록** — Phase 5 `.docx` 결재란 데이터원. v1에서 UI 타임라인은 제외이지만 데이터+조회는 포함.

**선결 결정(이 계획에 반영):**
- 마이그레이션: 신규 테이블 1개만 추가 → `SQLModel.metadata.create_all` 그대로(Alembic 미도입, Phase 1/2/3 동일 전략).
- FK cascade: 데모에서 Document 삭제 경로 없음 → cascade 미설정.
- 본문 편집 잠금은 narrow 해석(콘텐츠 변경 3엔드포인트). 넓게 잠그려면 별도 작업.
- 역할 강제는 **전이 엔드포인트에만** 적용(스펙 L98). 블록/필드 직접 편집은 역할 무관(기존 동작 유지).

**Phase 3 잔여 정리(이 기회에 함께 처리)**: `accept_suggestion`의 over-defensive 가드(`if doc is not None`)를 explicit 404로 교체(이 Phase에서 ensure_editable을 끼우며 doc 페치를 의무화 — 어차피 None이면 진행 불가).

---

## File Structure

**신규 생성:**
- `backend/app/models/workflow.py` — `WorkflowEvent` SQLModel 엔티티.
- `backend/app/api/workflow.py` — 전이/이벤트 라우터.
- `backend/app/api/workflow_schemas.py` — `RejectRequest`, `DocumentStateRead`, `WorkflowEventRead`.
- `backend/tests/test_workflow_api.py` — 전이·가드·이벤트 기록 테스트.
- `backend/tests/test_edit_lock.py` — approved 잠금 테스트(block/field/accept 3건).

**수정:**
- `backend/app/models/enums.py` — `WorkflowEventType` enum 추가.
- `backend/app/models/__init__.py` — re-export.
- `backend/app/api/deps.py` — `ensure_editable(doc)` 헬퍼 추가.
- `backend/app/api/documents.py` — `update_field`/`update_block`에 `ensure_editable` 호출.
- `backend/app/api/suggestions.py` — `accept_suggestion`에서 doc 페치 의무화 + `ensure_editable` + over-defensive 가드 제거.
- `backend/app/main.py` — `workflow_router` 등록.

---

## Task P4-T1: `WorkflowEvent` 모델 + `WorkflowEventType` enum

**Files:**
- Modify: `backend/app/models/enums.py`
- Create: `backend/app/models/workflow.py`
- Modify: `backend/app/models/__init__.py`
- Test: `backend/tests/test_collaboration_models.py` (기존 파일에 append)

- [ ] **Step 1 (TDD): 모델 영속화 테스트** — `backend/tests/test_collaboration_models.py` 끝에 추가:

```python
def test_workflow_event_persists(session: Session) -> None:
    from app.models import (
        Document,
        Role,
        Stage,
        WorkflowEvent,
        WorkflowEventType,
    )

    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)

    event = WorkflowEvent(
        document_id=doc.id,
        event_type=WorkflowEventType.submit,
        actor_role=Role.drafter,
        from_stage=Stage.draft,
        to_stage=Stage.review,
    )
    session.add(event)
    session.commit()
    session.refresh(event)

    assert event.id is not None
    assert event.reason is None
    assert event.created_at is not None
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_collaboration_models.py::test_workflow_event_persists -q`
Expected: FAIL (ImportError: `WorkflowEvent`/`WorkflowEventType` 없음).

- [ ] **Step 3: enum 추가** — `backend/app/models/enums.py` 끝에 추가:

```python
class WorkflowEventType(str, enum.Enum):
    submit = "submit"
    approve = "approve"
    reject = "reject"
```

- [ ] **Step 4: 엔티티** — 신규 `backend/app/models/workflow.py`:

```python
"""문서 단계 전이 이력 엔티티 — .docx 결재란·추후 타임라인 UI 데이터원."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import utcnow
from app.models.enums import Role, Stage, WorkflowEventType


class WorkflowEvent(SQLModel, table=True):
    """submit/approve/reject 단계 전이 기록 — actor·전후 단계·사유."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    event_type: WorkflowEventType
    actor_role: Role
    from_stage: Stage
    to_stage: Stage
    reason: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
```

- [ ] **Step 5: re-export** — `backend/app/models/__init__.py`:

기존 imports에 다음 추가(알파벳 위치):
```python
from app.models.workflow import WorkflowEvent
```
enums import에 `WorkflowEventType` 추가(`Stage`/`SuggestionStatus` 뒤, 알파벳):
```python
from app.models.enums import (
    ChatRole,
    DocStatus,
    ResolveStatus,
    Role,
    Section,
    Stage,
    SuggestionStatus,
    WorkflowEventType,
)
```
`__all__` 엔티티 그룹 끝(알파벳 — `"Task"` 뒤)에 `"WorkflowEvent"` 추가, enum 그룹 끝(`"SuggestionStatus"` 뒤)에 `"WorkflowEventType"` 추가.

- [ ] **Step 6: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning`
Expected: PASS (49 passed — 기존 48 + 신규 1).

- [ ] **Step 7: 린트 확인**

Run: `cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: clean.

- [ ] **Step 8: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/models/enums.py backend/app/models/workflow.py backend/app/models/__init__.py backend/tests/test_collaboration_models.py PROGRESS.md
git commit -m "feat(backend): add WorkflowEvent model and event-type enum — WorkflowEvent 모델·이벤트 타입 enum"
```

---

## Task P4-T2: 편집 잠금 (`ensure_editable` 가드 + 3 엔드포인트 적용)

**Files:**
- Modify: `backend/app/api/deps.py`
- Modify: `backend/app/api/documents.py`
- Modify: `backend/app/api/suggestions.py`
- Test: `backend/tests/test_edit_lock.py` (신규)

- [ ] **Step 1 (TDD): 잠금 테스트(실패 확인)** — `backend/tests/test_edit_lock.py`:

```python
"""approved 단계 편집 잠금 테스트 — block/field 편집과 suggestion accept만 잠긴다."""

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import Document, Stage


def _approve(session: Session, doc_id: int) -> None:
    """테스트 편의: stage를 approved로 직접 설정(워크플로우 전이 우회)."""
    doc = session.get(Document, doc_id)
    doc.stage = Stage.approved
    session.add(doc)
    session.commit()


def test_block_update_locked_when_approved(client: TestClient, session: Session) -> None:
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    _approve(session, doc["id"])

    res = client.put(
        f"/documents/{doc['id']}/blocks/{block_id}", json={"html": "<p>x</p>"}
    )
    assert res.status_code == 409


def test_field_update_locked_when_approved(client: TestClient, session: Session) -> None:
    doc = client.post("/documents").json()
    field_id = doc["fields"][0]["id"]
    _approve(session, doc["id"])

    res = client.patch(
        f"/documents/{doc['id']}/fields/{field_id}", json={"value": "x"}
    )
    assert res.status_code == 409


def test_suggestion_accept_locked_when_approved(
    client: TestClient, session: Session
) -> None:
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
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_edit_lock.py -q`
Expected: 3 FAIL (잠금 미구현 — 모두 200/201 반환).

- [ ] **Step 3: 가드 헬퍼 추가** — `backend/app/api/deps.py`:

기존 imports에 `Stage` 추가(`from app.models import Document, Role, Stage, Task`). 파일 끝에 추가:

```python
def ensure_editable(doc: Document) -> None:
    """approved 단계에서는 문서 편집을 잠근다 — 본문 변경 시 호출.

    스펙 L99: 'approved 단계에서는 문서 편집 잠금'. block/field 편집과
    suggestion accept(블록 본문 갱신)가 이 가드를 통과해야 한다.
    """
    if doc.stage == Stage.approved:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="document is approved (edit locked)",
        )
```

- [ ] **Step 4: documents.py 적용** — `backend/app/api/documents.py`:

기존 deps import에 `ensure_editable` 추가:
```python
from app.api.deps import ensure_editable, get_document_or_404
```
`update_field`에서 `doc = get_document_or_404(document_id, session)` 다음 줄에 `ensure_editable(doc)` 호출 추가. `update_block`에서도 동일하게 `doc = get_document_or_404(...)` 다음 줄에 `ensure_editable(doc)` 호출 추가.

예시 — `update_field`:
```python
@router.patch("/{document_id}/fields/{field_id}", response_model=HeaderFieldRead)
def update_field(
    document_id: int,
    field_id: int,
    payload: FieldUpdate,
    session: Session = Depends(get_session),
) -> HeaderFieldRead:
    field = session.get(HeaderField, field_id)
    if field is None or field.document_id != document_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="field not found")

    doc = get_document_or_404(document_id, session)
    ensure_editable(doc)
    field.value = payload.value
    doc.updated_at = utcnow()
    session.add(field)
    session.add(doc)
    session.commit()
    session.refresh(field)
    return HeaderFieldRead.model_validate(field, from_attributes=True)
```
(주의: `ensure_editable`은 mutation 전에 호출 — 이미 변경 시작했다면 의미 없음.)

`update_block`도 동일 패턴(`doc = get_document_or_404(...)` → `ensure_editable(doc)` → 그 후 `block.html = sanitize_html(...)`).

- [ ] **Step 5: suggestions.py 적용** — `backend/app/api/suggestions.py`:

deps import에 `ensure_editable` 추가:
```python
from app.api.deps import ensure_editable, get_role, get_task_or_404
```
`accept_suggestion`에서 block 페치 직후 doc 페치를 **의무화**(현재는 옵셔널)하고 `ensure_editable` 호출. 또한 Phase 3 리뷰의 over-defensive 가드 정리: `if doc is not None`을 explicit 404로 교체. 변경 후 본문(기존 본문에서 block 페치 부분부터 doc.updated_at 라인까지):

```python
    now = utcnow()
    block = session.get(Block, suggestion.block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")
    doc = session.get(Document, block.document_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    ensure_editable(doc)

    # 1) 본문 블록 HTML 갱신(이미 새니타이즈된 after_html). 문서 갱신 시각 반영.
    block.html = suggestion.after_html
    session.add(block)
    doc.updated_at = now
    session.add(doc)
```

(이후 task cascade·status accepted·정책 B 부분은 그대로.)

- [ ] **Step 6: 잠금 테스트 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_edit_lock.py -q -W error::DeprecationWarning`
Expected: 3 passed.

- [ ] **Step 7: 회귀 없음 + 전체 통과**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning`
Expected: PASS (52 passed — 49 + 3).

- [ ] **Step 8: 린트 클린**

Run: `cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: clean.

- [ ] **Step 9: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/api/deps.py backend/app/api/documents.py backend/app/api/suggestions.py backend/tests/test_edit_lock.py PROGRESS.md
git commit -m "feat(backend): lock content edits when document approved — approved 단계 본문 편집 잠금"
```

---

## Task P4-T3: 워크플로우 라우터 (submit/approve/reject + 이벤트 목록)

**Files:**
- Create: `backend/app/api/workflow_schemas.py`
- Create: `backend/app/api/workflow.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_workflow_api.py` (신규)

- [ ] **Step 1 (TDD): 워크플로우 API 테스트(실패 확인)** — `backend/tests/test_workflow_api.py`:

```python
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
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_workflow_api.py -q`
Expected: 13 FAIL (라우트/스키마 없음).

- [ ] **Step 3: 스키마** — `backend/app/api/workflow_schemas.py`:

```python
"""워크플로우 전이 요청·응답 스키마."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import DocStatus, Role, Stage, WorkflowEventType


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1)


class DocumentStateRead(BaseModel):
    id: int
    stage: Stage
    status: DocStatus
    reject_reason: str | None
    updated_at: datetime


class WorkflowEventRead(BaseModel):
    id: int
    event_type: WorkflowEventType
    actor_role: Role
    from_stage: Stage
    to_stage: Stage
    reason: str | None
    created_at: datetime
```

- [ ] **Step 4: 라우터** — `backend/app/api/workflow.py`:

```python
"""워크플로우 라우터: submit/approve/reject 전이 + WorkflowEvent 기록·조회."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.deps import get_document_or_404, get_role
from app.api.workflow_schemas import (
    DocumentStateRead,
    RejectRequest,
    WorkflowEventRead,
)
from app.db import get_session
from app.models import (
    Document,
    DocStatus,
    Role,
    Stage,
    WorkflowEvent,
    WorkflowEventType,
)
from app.models.base import utcnow

router = APIRouter(tags=["workflow"])


def _record_event(
    session: Session,
    doc: Document,
    event_type: WorkflowEventType,
    actor_role: Role,
    from_stage: Stage,
    to_stage: Stage,
    reason: str | None = None,
) -> None:
    """전이 직후 호출 — 호출 측이 commit한다(다른 mutation과 한 트랜잭션)."""
    session.add(
        WorkflowEvent(
            document_id=doc.id,
            event_type=event_type,
            actor_role=actor_role,
            from_stage=from_stage,
            to_stage=to_stage,
            reason=reason,
        )
    )


@router.post("/documents/{document_id}/submit", response_model=DocumentStateRead)
def submit_document(
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
    doc: Document = Depends(get_document_or_404),
) -> DocumentStateRead:
    if role != Role.drafter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"submit requires drafter, got {role.value}",
        )
    if doc.stage != Stage.draft:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"submit requires stage draft, got {doc.stage.value}",
        )
    from_stage = doc.stage
    doc.stage = Stage.review
    # 재제출 시 rejected 상태/사유를 정상 흐름으로 초기화(스펙 L97).
    doc.status = DocStatus.normal
    doc.reject_reason = None
    doc.updated_at = utcnow()
    session.add(doc)
    _record_event(session, doc, WorkflowEventType.submit, role, from_stage, doc.stage)
    session.commit()
    session.refresh(doc)
    return DocumentStateRead.model_validate(doc, from_attributes=True)


@router.post("/documents/{document_id}/approve", response_model=DocumentStateRead)
def approve_document(
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
    doc: Document = Depends(get_document_or_404),
) -> DocumentStateRead:
    if role != Role.approver:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"approve requires approver, got {role.value}",
        )
    if doc.stage != Stage.review:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"approve requires stage review, got {doc.stage.value}",
        )
    from_stage = doc.stage
    doc.stage = Stage.approved
    doc.updated_at = utcnow()
    session.add(doc)
    _record_event(session, doc, WorkflowEventType.approve, role, from_stage, doc.stage)
    session.commit()
    session.refresh(doc)
    return DocumentStateRead.model_validate(doc, from_attributes=True)


@router.post("/documents/{document_id}/reject", response_model=DocumentStateRead)
def reject_document(
    payload: RejectRequest,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
    doc: Document = Depends(get_document_or_404),
) -> DocumentStateRead:
    if role not in {Role.reviewer, Role.approver}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"reject requires reviewer or approver, got {role.value}",
        )
    if doc.stage != Stage.review:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"reject requires stage review, got {doc.stage.value}",
        )
    from_stage = doc.stage
    # reject = stage→draft, status→rejected, 사유 저장(스펙 L96).
    doc.stage = Stage.draft
    doc.status = DocStatus.rejected
    doc.reject_reason = payload.reason
    doc.updated_at = utcnow()
    session.add(doc)
    _record_event(
        session, doc, WorkflowEventType.reject, role, from_stage, doc.stage, payload.reason
    )
    session.commit()
    session.refresh(doc)
    return DocumentStateRead.model_validate(doc, from_attributes=True)


@router.get(
    "/documents/{document_id}/workflow-events",
    response_model=list[WorkflowEventRead],
)
def list_workflow_events(
    session: Session = Depends(get_session),
    doc: Document = Depends(get_document_or_404),
) -> list[WorkflowEventRead]:
    events = session.scalars(
        select(WorkflowEvent)
        .where(WorkflowEvent.document_id == doc.id)
        .order_by(WorkflowEvent.id)
    ).all()
    return [WorkflowEventRead.model_validate(e, from_attributes=True) for e in events]
```

- [ ] **Step 5: 라우터 등록** — `backend/app/main.py`:

import 그룹에 추가(다른 라우터 import 근처):
```python
from app.api.workflow import router as workflow_router
```
`app.include_router(suggestions_router)` 다음 줄에 추가:
```python
app.include_router(workflow_router)
```

- [ ] **Step 6: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_workflow_api.py -q -W error::DeprecationWarning`
Expected: 13 passed.

- [ ] **Step 7: 전체 + 린트**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: 65 passed (52 + 13), ruff clean.

- [ ] **Step 8: Commit** — `PROGRESS.md` 갱신(+ Phase 4 완료 요약) 후:

```bash
git add backend/app/api/workflow.py backend/app/api/workflow_schemas.py backend/app/main.py backend/tests/test_workflow_api.py PROGRESS.md
git commit -m "feat(backend): add submit/approve/reject workflow with event log — submit/approve/reject 워크플로우·이벤트 로그"
```

---

## Verification

**자동(필수):**
```bash
cd backend
.venv/bin/python -m pytest -q -W error::DeprecationWarning   # 전체 그린, warning-clean
.venv/bin/ruff check .                                       # All checks passed!
.venv/bin/ruff format --check .                              # already formatted
```

**수동 end-to-end (서버 기동 후 워크플로우 한 바퀴):**
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000   # 별도 터미널
```
```bash
# 1) 문서 생성
DID=$(curl -s -XPOST localhost:8000/documents | python -c 'import sys,json;print(json.load(sys.stdin)["id"])')

# 2) 잘못된 역할 — 403
curl -s -o /dev/null -w '%{http_code}\n' -XPOST localhost:8000/documents/$DID/submit -H 'X-Role: reviewer'   # → 403

# 3) drafter submit → review
curl -s -XPOST localhost:8000/documents/$DID/submit -H 'X-Role: drafter' | python -m json.tool

# 4) reviewer reject — 사유 필수
curl -s -XPOST localhost:8000/documents/$DID/reject -H 'X-Role: reviewer' \
  -H 'Content-Type: application/json' -d '{"reason":"근거 보강 필요"}' | python -m json.tool

# 5) 재제출 → status=normal, reject_reason=null
curl -s -XPOST localhost:8000/documents/$DID/submit -H 'X-Role: drafter' | python -m json.tool

# 6) approver approve → approved
curl -s -XPOST localhost:8000/documents/$DID/approve -H 'X-Role: approver' | python -m json.tool

# 7) approved 후 본문 편집 시도 — 409
B=$(curl -s localhost:8000/documents/$DID | python -c 'import sys,json;print(json.load(sys.stdin)["blocks"][0]["id"])')
curl -s -o /dev/null -w '%{http_code}\n' -XPUT localhost:8000/documents/$DID/blocks/$B \
  -H 'Content-Type: application/json' -d '{"html":"<p>x</p>"}'   # → 409

# 8) 이벤트 이력 조회 — 4건(submit→reject→submit→approve)
curl -s localhost:8000/documents/$DID/workflow-events | python -m json.tool
```

검증 포인트:
- 403/409/422 분기가 모두 명확히 응답.
- reject 후 `reject_reason` 표시, 재제출로 해제.
- approved 후 block/field 편집 + suggestion accept 모두 409.
- workflow-events 목록이 시간순으로 4건 누적.

---

## Self-Review Notes

- **Spec coverage:** 스펙 워크플로우 섹션(L87–101) 전수 매핑 — 상태머신(T3), stage/status 분리·reject_reason 필수·재제출 초기화(T3), 역할×단계 강제(T3), approved 편집 잠금(T2), WorkflowEvent 기록·.docx 데이터원(T1+T3). `.docx` 출력은 Phase 5 범위라 제외(이 계획은 데이터·잠금까지).
- **Type/이름 일관성:** `WorkflowEventType`(submit/approve/reject), `WorkflowEvent(document_id, event_type, actor_role, from_stage, to_stage, reason, created_at)`, `ensure_editable(doc)`, `DocumentStateRead{id,stage,status,reject_reason,updated_at}`, `RejectRequest{reason}`, `WorkflowEventRead{id,event_type,actor_role,from_stage,to_stage,reason,created_at}` — T1·T2·T3 전체에서 동일 시그니처 사용.
- **이월/정리:** Phase 3 최종 리뷰의 Minor #3(`accept_suggestion`의 over-defensive 가드) 정리 — T2에서 explicit 404로 교체.
- **범위 밖(Phase 5):** `.docx` 출력(머리말 표 + 본문 매핑 + 결재란 — WorkflowEvent 이력 반영). 프론트엔드 전체.

---

## Execution Handoff

브랜치 권장: `feat/phase4-workflow` (Phase 1/2/3 컨벤션과 동일).

**두 가지 실행 옵션:**
1. **Subagent-Driven (추천)** — 태스크마다 fresh subagent + 2단계 리뷰, 태스크 사이 점검.
2. **Inline Execution** — 이 세션에서 executing-plans로 체크포인트 배치 실행.
