"""approved 품의문서를 .docx 바이트로 직렬화 — 머리말 표·본문·결재란·변경 이력."""

from io import BytesIO

from docx import Document as docx_new

from app.docx.html_to_docx import apply_html
from app.models import (
    Block,
    HeaderField,
    WorkflowEvent,
    WorkflowEventType,
)
from app.models.template import SECTION_LABELS


def build_docx(
    fields: list[HeaderField],
    blocks: list[Block],
    events: list[WorkflowEvent],
) -> bytes:
    """approved 문서를 .docx 바이트로 직렬화한다."""
    doc = docx_new()

    doc.add_heading("품의서", level=1)

    # 머리말 표(2열): 라벨 | 값.
    if fields:
        header_table = doc.add_table(rows=len(fields), cols=2)
        header_table.style = "Table Grid"
        for i, f in enumerate(fields):
            header_table.rows[i].cells[0].text = f.label
            header_table.rows[i].cells[1].text = f.value

    # 본문 섹션: 섹션명 heading + HTML→Word 매핑.
    for block in blocks:
        doc.add_heading(SECTION_LABELS[block.section], level=2)
        apply_html(doc, block.html)

    # 결재란(3행): 기안/검토/승인 — spec L106의 3칸 구조를 그대로.
    doc.add_heading("결재", level=2)
    approval = doc.add_table(rows=3, cols=2)
    approval.style = "Table Grid"
    submit_event = _latest_event(events, WorkflowEventType.submit)
    approve_event = _latest_event(events, WorkflowEventType.approve)
    # 검토 행은 별도 review-완료 전이가 없어 같은 approve 이벤트를 _format_review로 재사용한다.
    rows = [
        ("기안", _format_actor_ts(submit_event)),
        ("검토", _format_review(approve_event)),
        ("승인", _format_actor_ts(approve_event)),
    ]
    for i, (label, value) in enumerate(rows):
        approval.rows[i].cells[0].text = label
        approval.rows[i].cells[1].text = value

    # 변경 이력: 모든 이벤트(reject 사유 포함) 시간순.
    if events:
        doc.add_heading("변경 이력", level=2)
        for event in events:
            line = f"{event.created_at.isoformat()} · {event.event_type.value} · {event.actor_role.value}"
            if event.reason:
                line += f" · {event.reason}"
            doc.add_paragraph(line)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _latest_event(
    events: list[WorkflowEvent], event_type: WorkflowEventType
) -> WorkflowEvent | None:
    matching = [e for e in events if e.event_type == event_type]
    return matching[-1] if matching else None


def _format_actor_ts(event: WorkflowEvent | None) -> str:
    if event is None:
        return ""
    return f"{event.actor_role.value} · {event.created_at.isoformat()}"


def _format_review(approve_event: WorkflowEvent | None) -> str:
    """검토 행: 별도 review-완료 전이가 없어 approve 시각을 '검토 완료'로 표기."""
    if approve_event is None:
        return ""
    return f"검토 완료 · {approve_event.created_at.isoformat()}"
