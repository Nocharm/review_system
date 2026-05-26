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
        select(WorkflowEvent).where(WorkflowEvent.document_id == doc.id).order_by(WorkflowEvent.id)
    ).all()
    return [WorkflowEventRead.model_validate(e, from_attributes=True) for e in events]
