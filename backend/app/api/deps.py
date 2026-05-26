"""API 공용 의존성: 역할 헤더 파싱, 문서 404 헬퍼."""

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session

from app.db import get_session
from app.models import Document, Role, Stage, Task


def get_role(x_role: str = Header(default=Role.drafter.value, alias="X-Role")) -> Role:
    """X-Role 헤더를 Role enum으로 파싱(강제는 안 함, 저장용). 잘못된 값이면 422."""
    try:
        return Role(x_role)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"invalid X-Role: {x_role}",
        )


def get_document_or_404(document_id: int, session: Session = Depends(get_session)) -> Document:
    """document_id로 Document를 조회 — 없으면 404."""
    doc = session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    return doc


def get_task_or_404(session: Session, task_id: int) -> Task:
    """task_id로 Task를 조회 — 없으면 404."""
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")
    return task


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
