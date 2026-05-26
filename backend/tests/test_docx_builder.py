"""build_docx — approved 품의문서를 .docx 바이트로 생성."""

import io
from datetime import datetime, timezone

import docx as docxlib

from app.docx.builder import build_docx
from app.models import (
    Block,
    DocStatus,
    Document,
    HeaderField,
    Role,
    Section,
    Stage,
    WorkflowEvent,
    WorkflowEventType,
)


def _ts(year: int, month: int = 1, day: int = 1) -> datetime:
    return datetime(year, month, day, tzinfo=timezone.utc)


def _approved_doc_with_events() -> (
    tuple[Document, list[HeaderField], list[Block], list[WorkflowEvent]]
):
    doc = Document(id=1, stage=Stage.approved, status=DocStatus.normal)
    fields = [
        HeaderField(
            id=1, document_id=1, key="title", label="제목", value="2026 사무용품 구매", order=0
        ),
    ]
    blocks = [
        Block(
            id=1,
            document_id=1,
            section=Section.purpose,
            html="<p>업무 효율 <strong>향상</strong></p>",
            order=0,
        ),
        Block(
            id=2,
            document_id=1,
            section=Section.budget,
            html="<ul><li>모니터</li><li>키보드</li></ul>",
            order=3,
        ),
    ]
    events = [
        WorkflowEvent(
            id=1,
            document_id=1,
            event_type=WorkflowEventType.submit,
            actor_role=Role.drafter,
            from_stage=Stage.draft,
            to_stage=Stage.review,
            created_at=_ts(2026, 5, 20),
        ),
        WorkflowEvent(
            id=2,
            document_id=1,
            event_type=WorkflowEventType.approve,
            actor_role=Role.approver,
            from_stage=Stage.review,
            to_stage=Stage.approved,
            created_at=_ts(2026, 5, 21),
        ),
    ]
    return doc, fields, blocks, events


def test_build_docx_is_valid_docx() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(fields, blocks, events)
    assert data[:2] == b"PK"  # .docx는 ZIP 컨테이너
    parsed = docxlib.Document(io.BytesIO(data))
    texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "품의서" in texts
    assert "업무 효율" in texts
    assert "향상" in texts


def test_build_docx_includes_header_field_table() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    header = parsed.tables[0]
    rows_text = [(r.cells[0].text, r.cells[1].text) for r in header.rows]
    assert ("제목", "2026 사무용품 구매") in rows_text


def test_build_docx_section_labels_and_lists() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    para_texts = [p.text for p in parsed.paragraphs]
    assert "목적" in para_texts
    assert "예산" in para_texts
    bullets = [p for p in parsed.paragraphs if p.style.name == "List Bullet"]
    assert [p.text for p in bullets] == ["모니터", "키보드"]


def test_build_docx_approval_block_has_three_rows() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    # 첫 표 = 머리말, 두 번째 표 = 결재란.
    approval = parsed.tables[1]
    labels = [r.cells[0].text for r in approval.rows]
    assert labels == ["기안", "검토", "승인"]
    contents = [r.cells[1].text for r in approval.rows]
    assert "drafter" in contents[0]
    assert "검토 완료" in contents[1]
    assert "approver" in contents[2]


def test_build_docx_includes_event_history() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "변경 이력" in texts
    assert "submit" in texts
    assert "approve" in texts


def test_build_docx_event_history_includes_reject_reason() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    # 거절 이벤트(사유 포함)를 중간에 끼워 넣는다 — 변경 이력에 사유가 나타나야 한다.
    events.insert(
        1,
        WorkflowEvent(
            id=99,
            document_id=1,
            event_type=WorkflowEventType.reject,
            actor_role=Role.reviewer,
            from_stage=Stage.review,
            to_stage=Stage.draft,
            reason="근거 자료 부족",
            created_at=_ts(2026, 5, 20),
        ),
    )
    data = build_docx(fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "reject" in texts
    assert "근거 자료 부족" in texts
