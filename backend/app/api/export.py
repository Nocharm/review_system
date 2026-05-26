"""approved 품의문서를 .docx로 내려받는 라우터."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session, select

from app.api.deps import get_document_or_404
from app.db import get_session
from app.docx.builder import build_docx
from app.models import Block, Document, HeaderField, Stage, WorkflowEvent

router = APIRouter(tags=["export"])

_DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@router.get("/documents/{document_id}/docx")
def export_docx(
    session: Session = Depends(get_session),
    doc: Document = Depends(get_document_or_404),
) -> Response:
    if doc.stage != Stage.approved:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"docx export requires stage approved, got {doc.stage.value}",
        )

    fields = session.scalars(
        select(HeaderField).where(HeaderField.document_id == doc.id).order_by(HeaderField.order)
    ).all()
    blocks = session.scalars(
        select(Block).where(Block.document_id == doc.id).order_by(Block.order)
    ).all()
    events = session.scalars(
        select(WorkflowEvent).where(WorkflowEvent.document_id == doc.id).order_by(WorkflowEvent.id)
    ).all()

    data = build_docx(list(fields), list(blocks), list(events))
    return Response(
        content=data,
        media_type=_DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="document-{doc.id}.docx"'},
    )
