"""API 공용 의존성: 역할 헤더 파싱, 문서 404 헬퍼."""

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session

from app.db import get_session
from app.models import Document, Role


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
