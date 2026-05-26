# Phase 5 — `.docx` Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** approved 단계의 품의문서를 `.docx`(머리말 표 + 본문 섹션 + 결재란 + 변경 이력)로 내려받는 GET 엔드포인트를 추가한다.

**Architecture:** `python-docx`로 .docx를 in-memory bytes로 생성. 본문 블록의 제한 HTML(7개 허용 태그)을 stdlib `html.parser`로 파싱해 Word 단락/run/목록으로 매핑. 결재란은 Phase 4의 `WorkflowEvent` 이력에서 latest submit/approve를 뽑아 구성. 다운로드 엔드포인트는 `stage=approved` 가드 외엔 역할 무관(읽기 전용).

**Tech Stack:** FastAPI · python-docx · stdlib `html.parser` · pytest · ruff.

---

## Context

스펙(`docs/spec.md` L103–106) `.docx` 출력 요건:
- **승인(approved) 단계에서만** 다운로드 가능.
- 구성: **머리말 표 + 본문 섹션(제한 HTML → 워드 서식 매핑) + 결재란(기안/검토/승인 + WorkflowEvent 이력 반영)**.
- 본문 HTML과 docx 출력은 **저장·diff·docx 동일 HTML 기준**(불변식).

**선결 결정(이 계획에 반영):**
- **결재란 = 3행 표(기안/검토/승인)** — spec literal 충족. 검토 행은 별도 review-완료 전이가 없으므로 "검토 완료 · {approve 타임스탬프}"로 표기(approve가 review-passed를 함의). 표 아래 **변경 이력** 섹션이 모든 이벤트(reject 사유 포함)를 시간순 나열해 "WorkflowEvent 이력 반영"을 충족.
- **HTML 매핑**: `<p>` → paragraph, `<strong>` → bold run, `<em>` → italic run, `<ul>/<li>` → "List Bullet" paragraph, `<ol>/<li>` → "List Number" paragraph, `<br>` → line break in current run. 허용 외 태그는 무시(이미 새니타이즈됨 전제).
- **다운로드 가드**: stage가 approved가 아니면 409(workflow와 동일 매트릭스). 인증/역할 강제는 v1 범위 밖.
- **파일명**: `document-{id}.docx` — 데모용 단순 규칙.
- 새 라이브러리 1개(`python-docx`) 추가, ORM/마이그레이션 변경 없음.

**Phase 4 기준선:** master에 67 passed, ruff clean. 새 작업은 `feat/phase5-docx-export` 브랜치에서 진행.

---

## File Structure

**신규 생성:**
- `backend/app/docx/__init__.py` — 빈 패키지 마커.
- `backend/app/docx/html_to_docx.py` — 제한 HTML→docx 매핑 (`apply_html(doc, html)`).
- `backend/app/docx/builder.py` — `build_docx(document, fields, blocks, events) -> bytes`.
- `backend/app/api/export.py` — `GET /documents/{id}/docx` 라우터.
- `backend/tests/test_docx_html_mapping.py` — 매핑 단위 테스트.
- `backend/tests/test_docx_builder.py` — 빌더 단위 테스트(in-memory docx 재파싱).
- `backend/tests/test_export_api.py` — 다운로드 통합 테스트.

**수정:**
- `backend/requirements.txt` — `python-docx==1.1.2` 추가.
- `backend/app/models/template.py` — `SECTION_LABELS: dict[Section, str]` 추가(섹션 → 한글 라벨).
- `backend/app/main.py` — `export_router` 등록.

---

## Task P5-T1: python-docx 의존성 + 제한 HTML→docx 매핑

**Files:**
- Modify: `backend/requirements.txt`
- Create: `backend/app/docx/__init__.py`, `backend/app/docx/html_to_docx.py`
- Test: `backend/tests/test_docx_html_mapping.py`

- [ ] **Step 1: 의존성 추가** — `backend/requirements.txt`에 한 줄 추가(기존 핀과 동일 스타일):
```
python-docx==1.1.2
```
설치:
```bash
cd backend && .venv/bin/pip install -r requirements.txt
```
설치 검증: `.venv/bin/python -c "import docx; print(docx.__version__)"` → `1.1.2`.

- [ ] **Step 2 (TDD): 매핑 테스트 작성(실패 확인)** — `backend/tests/test_docx_html_mapping.py`:

```python
"""제한 HTML을 docx 단락/run/목록으로 매핑하는 단위 테스트."""

import docx

from app.docx.html_to_docx import apply_html


def _new_docx() -> docx.document.Document:
    return docx.Document()


def test_plain_paragraph() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>hello</p>")
    texts = [p.text for p in doc.paragraphs if p.text]
    assert texts == ["hello"]


def test_strong_run_is_bold() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>plain <strong>bold</strong></p>")
    p = next(p for p in doc.paragraphs if p.text)
    assert [r.text for r in p.runs] == ["plain ", "bold"]
    assert [bool(r.bold) for r in p.runs] == [False, True]


def test_em_run_is_italic() -> None:
    doc = _new_docx()
    apply_html(doc, "<p><em>x</em></p>")
    p = next(p for p in doc.paragraphs if p.text)
    assert p.runs[0].italic is True


def test_br_inserts_line_break() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>line1<br>line2</p>")
    p = next(p for p in doc.paragraphs if "line1" in p.text and "line2" in p.text)
    # python-docx에는 line break 헬퍼 API가 없으므로 XML에서 <w:br/>을 직접 찾는다.
    breaks = p._p.findall(
        ".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}br"
    )
    assert len(breaks) == 1


def test_ul_li_becomes_bullet_paragraphs() -> None:
    doc = _new_docx()
    apply_html(doc, "<ul><li>a</li><li>b</li></ul>")
    bullets = [p for p in doc.paragraphs if p.style.name == "List Bullet"]
    assert [p.text for p in bullets] == ["a", "b"]


def test_ol_li_becomes_number_paragraphs() -> None:
    doc = _new_docx()
    apply_html(doc, "<ol><li>x</li></ol>")
    numbers = [p for p in doc.paragraphs if p.style.name == "List Number"]
    assert [p.text for p in numbers] == ["x"]


def test_empty_html_adds_nothing() -> None:
    doc = _new_docx()
    before = len(doc.paragraphs)
    apply_html(doc, "")
    assert len(doc.paragraphs) == before
```

- [ ] **Step 3: 실패 확인** — Run from `backend/`:
```
.venv/bin/python -m pytest tests/test_docx_html_mapping.py -q
```
Expected: 7 FAIL (ModuleNotFoundError: `app.docx.html_to_docx`).

- [ ] **Step 4: 패키지 마커** — `backend/app/docx/__init__.py` (빈 파일):
```python
```

- [ ] **Step 5: 매핑 모듈** — `backend/app/docx/html_to_docx.py`:
```python
"""제한 HTML(p/strong/em/ul/ol/li/br)을 python-docx 문서에 매핑."""

from html.parser import HTMLParser

from docx.document import Document as DocxDocument


class _HtmlToDocxParser(HTMLParser):
    """HTML 토큰을 받아 paragraph/run을 docx에 누적한다 — 허용 외 태그는 무시(이미 새니타이즈됨 전제)."""

    def __init__(self, doc: DocxDocument) -> None:
        super().__init__(convert_charrefs=True)
        self._doc = doc
        self._paragraph = None
        self._bold = 0  # 중첩 허용을 위한 카운터
        self._italic = 0
        self._list_style: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "p":
            self._paragraph = self._doc.add_paragraph()
        elif tag == "strong":
            self._bold += 1
        elif tag == "em":
            self._italic += 1
        elif tag == "br":
            if self._paragraph is None:
                self._paragraph = self._doc.add_paragraph()
            self._paragraph.add_run().add_break()
        elif tag == "ul":
            self._list_style = "List Bullet"
        elif tag == "ol":
            self._list_style = "List Number"
        elif tag == "li":
            self._paragraph = self._doc.add_paragraph(style=self._list_style or "List Bullet")

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self._paragraph = None
        elif tag == "strong":
            self._bold = max(0, self._bold - 1)
        elif tag == "em":
            self._italic = max(0, self._italic - 1)
        elif tag in ("ul", "ol"):
            self._list_style = None
        elif tag == "li":
            self._paragraph = None

    def handle_data(self, data: str) -> None:
        if not data:
            return
        if self._paragraph is None:
            # 새니타이즈 후 정상 입력엔 없지만, 방어적으로 단락 생성.
            self._paragraph = self._doc.add_paragraph()
        run = self._paragraph.add_run(data)
        if self._bold > 0:
            run.bold = True
        if self._italic > 0:
            run.italic = True


def apply_html(doc: DocxDocument, html: str) -> None:
    """HTML을 파싱해 doc 끝에 paragraph/run을 추가한다."""
    parser = _HtmlToDocxParser(doc)
    parser.feed(html)
```

- [ ] **Step 6: 통과 확인** — Run from `backend/`:
```
.venv/bin/python -m pytest tests/test_docx_html_mapping.py -q -W error::DeprecationWarning
```
Expected: 7 passed.

만약 python-docx가 DeprecationWarning을 발생시켜 실패하면, 우리 코드가 아니라 라이브러리 잡음이다. 그 경우 `backend/pyproject.toml`의 `[tool.pytest.ini_options]`에 다음을 추가하라:
```toml
filterwarnings = ["error::DeprecationWarning", "ignore::DeprecationWarning:docx"]
```
다시 실행 후 통과 확인.

- [ ] **Step 7: 전체 통과 + 린트**

Run: `.venv/bin/python -m pytest -q -W error::DeprecationWarning && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: PASS (74 passed — 기존 67 + 신규 7), ruff clean.

- [ ] **Step 8: Commit** — `PROGRESS.md` 갱신 후:
```bash
git add backend/requirements.txt backend/app/docx/__init__.py backend/app/docx/html_to_docx.py backend/tests/test_docx_html_mapping.py PROGRESS.md
git commit -m "feat(backend): add python-docx with html-to-docx mapping — python-docx 도입·HTML→Word 매핑"
```
(만약 Step 6에서 pyproject.toml을 수정했다면 그것도 같이 add.)

---

## Task P5-T2: SECTION_LABELS + build_docx (머리말 표 + 본문 + 결재란 + 변경 이력)

**Files:**
- Modify: `backend/app/models/template.py`
- Create: `backend/app/docx/builder.py`
- Test: `backend/tests/test_docx_builder.py`

- [ ] **Step 1: SECTION_LABELS 추가** — `backend/app/models/template.py` 끝에 추가:
```python
SECTION_LABELS: dict[Section, str] = {
    Section.purpose: "목적",
    Section.reason: "사유",
    Section.details: "세부내용",
    Section.budget: "예산",
    Section.expected_effect: "기대효과",
    Section.attachment: "첨부",
}
```

- [ ] **Step 2 (TDD): 빌더 테스트 작성(실패 확인)** — `backend/tests/test_docx_builder.py`:
```python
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


def _approved_doc_with_events() -> tuple[
    Document, list[HeaderField], list[Block], list[WorkflowEvent]
]:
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
    data = build_docx(doc, fields, blocks, events)
    assert data[:2] == b"PK"  # ZIP 매직(.docx는 ZIP 컨테이너)
    parsed = docxlib.Document(io.BytesIO(data))
    texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "품의서" in texts
    assert "업무 효율" in texts
    assert "향상" in texts


def test_build_docx_includes_header_field_table() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(doc, fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    header = parsed.tables[0]
    rows_text = [(r.cells[0].text, r.cells[1].text) for r in header.rows]
    assert ("제목", "2026 사무용품 구매") in rows_text


def test_build_docx_section_labels_and_lists() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(doc, fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    para_texts = [p.text for p in parsed.paragraphs]
    assert "목적" in para_texts
    assert "예산" in para_texts
    bullets = [p for p in parsed.paragraphs if p.style.name == "List Bullet"]
    assert [p.text for p in bullets] == ["모니터", "키보드"]


def test_build_docx_approval_block_has_three_rows() -> None:
    doc, fields, blocks, events = _approved_doc_with_events()
    data = build_docx(doc, fields, blocks, events)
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
    data = build_docx(doc, fields, blocks, events)
    parsed = docxlib.Document(io.BytesIO(data))
    texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "변경 이력" in texts
    assert "submit" in texts
    assert "approve" in texts
```

- [ ] **Step 3: 실패 확인**
```
.venv/bin/python -m pytest tests/test_docx_builder.py -q
```
Expected: 5 FAIL (ModuleNotFoundError: `app.docx.builder`).

- [ ] **Step 4: 빌더 구현** — `backend/app/docx/builder.py`:
```python
"""approved 품의문서를 .docx 바이트로 직렬화 — 머리말 표·본문·결재란·변경 이력."""

from io import BytesIO

from docx import Document as docx_new

from app.docx.html_to_docx import apply_html
from app.models import (
    Block,
    Document,
    HeaderField,
    WorkflowEvent,
    WorkflowEventType,
)
from app.models.template import SECTION_LABELS


def build_docx(
    document: Document,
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

    # 결재란(3행): 기안/검토/승인 — spec L106의 3칸 구조 충족.
    doc.add_heading("결재", level=2)
    approval = doc.add_table(rows=3, cols=2)
    approval.style = "Table Grid"
    submit_event = _latest_event(events, WorkflowEventType.submit)
    approve_event = _latest_event(events, WorkflowEventType.approve)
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
```

- [ ] **Step 5: 통과 확인**
```
.venv/bin/python -m pytest tests/test_docx_builder.py -q -W error::DeprecationWarning
```
Expected: 5 passed.

- [ ] **Step 6: 전체 + 린트**
```
.venv/bin/python -m pytest -q -W error::DeprecationWarning && .venv/bin/ruff check . && .venv/bin/ruff format --check .
```
Expected: PASS (79 passed — 74 + 5), ruff clean.

- [ ] **Step 7: Commit** — `PROGRESS.md` 갱신 후:
```bash
git add backend/app/models/template.py backend/app/docx/builder.py backend/tests/test_docx_builder.py PROGRESS.md
git commit -m "feat(backend): build approval docx with header table and approval block — 머리말 표·결재란 포함 docx 빌더"
```

---

## Task P5-T3: `GET /documents/{id}/docx` 라우터 + approved 가드

**Files:**
- Create: `backend/app/api/export.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_export_api.py`

- [ ] **Step 1 (TDD): export API 테스트 작성(실패 확인)** — `backend/tests/test_export_api.py`:
```python
"""GET /documents/{id}/docx — approved 가드 + 응답 헤더·바디 검증."""

import io

import docx as docxlib
from fastapi.testclient import TestClient


def test_export_docx_requires_approved(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    # draft 상태에서는 다운로드 불가 → 409.
    res = client.get(f"/documents/{doc_id}/docx")
    assert res.status_code == 409


def test_export_docx_after_approve_returns_file(client: TestClient) -> None:
    doc_id = client.post("/documents").json()["id"]
    client.post(f"/documents/{doc_id}/submit", headers={"X-Role": "drafter"})
    client.post(f"/documents/{doc_id}/approve", headers={"X-Role": "approver"})

    res = client.get(f"/documents/{doc_id}/docx")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert f'filename="document-{doc_id}.docx"' in res.headers["content-disposition"]

    parsed = docxlib.Document(io.BytesIO(res.content))
    paragraph_texts = "\n".join(p.text for p in parsed.paragraphs)
    assert "품의서" in paragraph_texts
    assert "결재" in paragraph_texts
    assert "변경 이력" in paragraph_texts


def test_export_docx_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999/docx").status_code == 404
```

- [ ] **Step 2: 실패 확인**
```
.venv/bin/python -m pytest tests/test_export_api.py -q
```
Expected: 3 FAIL (라우트 없음).

- [ ] **Step 3: 라우터 구현** — `backend/app/api/export.py`:
```python
"""approved 품의문서를 .docx로 내려받는 라우터."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session, select

from app.api.deps import get_document_or_404
from app.db import get_session
from app.docx.builder import build_docx
from app.models import Block, Document, HeaderField, Stage, WorkflowEvent

router = APIRouter(tags=["export"])

_DOCX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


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
        select(HeaderField)
        .where(HeaderField.document_id == doc.id)
        .order_by(HeaderField.order)
    ).all()
    blocks = session.scalars(
        select(Block).where(Block.document_id == doc.id).order_by(Block.order)
    ).all()
    events = session.scalars(
        select(WorkflowEvent)
        .where(WorkflowEvent.document_id == doc.id)
        .order_by(WorkflowEvent.id)
    ).all()

    data = build_docx(doc, list(fields), list(blocks), list(events))
    return Response(
        content=data,
        media_type=_DOCX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="document-{doc.id}.docx"'
        },
    )
```

- [ ] **Step 4: 라우터 등록** — `backend/app/main.py`:
다른 라우터 import 근처에 추가:
```python
from app.api.export import router as export_router
```
`app.include_router(workflow_router)` 다음 줄에 추가:
```python
app.include_router(export_router)
```

- [ ] **Step 5: 통과 확인**
```
.venv/bin/python -m pytest tests/test_export_api.py -q -W error::DeprecationWarning
```
Expected: 3 passed.

- [ ] **Step 6: 전체 + 린트**
```
.venv/bin/python -m pytest -q -W error::DeprecationWarning && .venv/bin/ruff check . && .venv/bin/ruff format --check .
```
Expected: PASS (82 passed — 79 + 3), ruff clean.

- [ ] **Step 7: Commit** — `PROGRESS.md` 갱신(+ Phase 5 완료 요약) 후:
```bash
git add backend/app/api/export.py backend/app/main.py backend/tests/test_export_api.py PROGRESS.md
git commit -m "feat(backend): expose docx download for approved documents — approved 문서 docx 다운로드"
```

---

## Verification

**자동(필수):**
```bash
cd backend
.venv/bin/python -m pytest -q -W error::DeprecationWarning   # 82 passed, warning-clean
.venv/bin/ruff check .                                       # All checks passed!
.venv/bin/ruff format --check .                              # already formatted
```

**수동 end-to-end (서버 기동 후 docx 다운로드까지):**
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000   # 별도 터미널
```
```bash
# 1) 문서 생성 + 일부 본문 채우기 (드래프트)
DID=$(curl -s -XPOST localhost:8000/documents | python -c 'import sys,json;print(json.load(sys.stdin)["id"])')
BID=$(curl -s localhost:8000/documents/$DID | python -c 'import sys,json;print(json.load(sys.stdin)["blocks"][0]["id"])')
curl -s -XPUT localhost:8000/documents/$DID/blocks/$BID -H 'Content-Type: application/json' \
  -d '{"html":"<p>업무 효율 <strong>향상</strong></p>"}' > /dev/null

# 2) draft 상태에서 다운로드 시도 → 409
curl -s -o /dev/null -w '%{http_code}\n' localhost:8000/documents/$DID/docx   # → 409

# 3) submit → approve
curl -s -XPOST localhost:8000/documents/$DID/submit -H 'X-Role: drafter' > /dev/null
curl -s -XPOST localhost:8000/documents/$DID/approve -H 'X-Role: approver' > /dev/null

# 4) approved 상태에서 다운로드 → .docx 파일
curl -s -OJ localhost:8000/documents/$DID/docx
ls -la document-$DID.docx
file document-$DID.docx   # → "Microsoft Word ..."

# 5) Word/Pages에서 열어 머리말 표·본문·결재란·변경 이력이 보이는지 육안 확인.
```

검증 포인트:
- draft/review 상태에서 다운로드는 409.
- approved 후 200 + 올바른 Content-Type + 파일명.
- 다운로드된 .docx를 다시 파이썬으로 파싱했을 때 "품의서", "결재", "변경 이력" 모두 포함.
- 본문에 `<strong>`이 굵게 표시, `<ul>/<li>`가 글머리 기호로 표시.

---

## Self-Review Notes

- **Spec coverage (L103–106):** approved-only 다운로드(T3), 머리말 표(T2), 본문 섹션 매핑(T1+T2), 결재란 3칸 기안/검토/승인(T2), WorkflowEvent 이력 반영(T2 변경 이력 섹션). 모두 매핑됨.
- **Type/이름 일관성:** `apply_html(doc, html)`, `build_docx(document, fields, blocks, events) -> bytes`, `SECTION_LABELS: dict[Section, str]`, `_DOCX_MEDIA_TYPE` — 전 태스크 동일 시그니처 사용.
- **이월/정리:** 없음(Phase 4까지 깨끗).
- **범위 밖:** 머리말 표 폰트/색상 등 시각 디자인, 결재란 도장 이미지, 다중 템플릿, 결재선 라우팅 — v1 범위 밖.

---

## Execution Handoff

브랜치 권장: `feat/phase5-docx-export` (Phase 1/2/3/4 컨벤션과 동일).

**두 가지 실행 옵션:**
1. **Subagent-Driven (추천)** — 태스크마다 fresh subagent + 2단계 리뷰, 태스크 사이 점검.
2. **Inline Execution** — 이 세션에서 executing-plans로 체크포인트 배치 실행.
