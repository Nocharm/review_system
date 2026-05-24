"""Document model persistence test."""

from sqlmodel import Session, select

from app.models import Block, Document, HeaderField, Section, Stage


def test_document_persists_with_fields_and_blocks(session: Session) -> None:
    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)

    session.add(HeaderField(document_id=doc.id, key="title", label="제목", value="구매 품의"))
    session.add(Block(document_id=doc.id, section=Section.purpose, html="<p>목적</p>", order=0))
    session.commit()

    loaded = session.get(Document, doc.id)
    assert loaded.stage == Stage.draft
    assert loaded.status.value == "normal"

    fields = session.scalars(select(HeaderField).where(HeaderField.document_id == doc.id)).all()
    blocks = session.scalars(select(Block).where(Block.document_id == doc.id)).all()
    assert [f.value for f in fields] == ["구매 품의"]
    assert blocks[0].section == Section.purpose
    assert blocks[0].html == "<p>목적</p>"
