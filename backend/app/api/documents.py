"""품의문서 생성/조회/수정 라우터."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.schemas import (
    BlockRead,
    BlockUpdate,
    DocumentRead,
    FieldUpdate,
    HeaderFieldRead,
)
from app.db import get_session
from app.html.sanitize import sanitize_html
from app.models import (
    DEFAULT_HEADER_FIELDS,
    DEFAULT_SECTIONS,
    Block,
    Document,
    HeaderField,
)

router = APIRouter(prefix="/documents", tags=["documents"])


def _build_read(session: Session, doc: Document) -> DocumentRead:
    fields = session.scalars(
        select(HeaderField).where(HeaderField.document_id == doc.id).order_by(HeaderField.order)
    ).all()
    blocks = session.scalars(
        select(Block).where(Block.document_id == doc.id).order_by(Block.order)
    ).all()
    return DocumentRead(
        id=doc.id,
        stage=doc.stage,
        status=doc.status,
        reject_reason=doc.reject_reason,
        fields=[HeaderFieldRead.model_validate(f, from_attributes=True) for f in fields],
        blocks=[BlockRead.model_validate(b, from_attributes=True) for b in blocks],
    )


def _get_doc_or_404(session: Session, document_id: int) -> Document:
    doc = session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    return doc


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DocumentRead)
def create_document(session: Session = Depends(get_session)) -> DocumentRead:
    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)

    for order, (key, label) in enumerate(DEFAULT_HEADER_FIELDS):
        session.add(HeaderField(document_id=doc.id, key=key, label=label, order=order))
    for order, section in enumerate(DEFAULT_SECTIONS):
        session.add(Block(document_id=doc.id, section=section, html="", order=order))
    session.commit()

    return _build_read(session, doc)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(document_id: int, session: Session = Depends(get_session)) -> DocumentRead:
    doc = _get_doc_or_404(session, document_id)
    return _build_read(session, doc)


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
    field.value = payload.value

    doc = _get_doc_or_404(session, document_id)
    doc.updated_at = datetime.now(timezone.utc)  # 내용 변경이므로 문서 갱신 시각 반영
    session.add(field)
    session.add(doc)
    session.commit()
    session.refresh(field)
    return HeaderFieldRead.model_validate(field, from_attributes=True)


@router.put("/{document_id}/blocks/{block_id}", response_model=BlockRead)
def update_block(
    document_id: int,
    block_id: int,
    payload: BlockUpdate,
    session: Session = Depends(get_session),
) -> BlockRead:
    block = session.get(Block, block_id)
    if block is None or block.document_id != document_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")
    block.html = sanitize_html(payload.html)  # 저장 직전 새니타이즈 (보안 경계)

    doc = _get_doc_or_404(session, document_id)
    doc.updated_at = datetime.now(timezone.utc)
    session.add(block)
    session.add(doc)
    session.commit()
    session.refresh(block)
    return BlockRead.model_validate(block, from_attributes=True)
