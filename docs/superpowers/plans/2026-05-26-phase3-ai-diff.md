# Phase 3 — AI Diff / Suggestion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 작업별 AI 챗 요청으로 LLM(Mock)이 블록 전/후 HTML diff(Suggestion)를 제안하고, 수락 시 본문 갱신 + 연결 작업·코멘트 자동 resolve + 같은 블록 다른 pending 제안을 stale로 전이하는 백엔드 기능을 추가한다.

**Architecture:** LLM은 `LlmProvider` Protocol + 결정론적 `MockProvider`로 추상화(키 없이 동작, 같은 입력→같은 출력). diff는 백엔드가 단어 단위로 계산해 `<ins>`/`<del>` 마킹(`app/html/diff.py`). Suggestion 생성/목록/수락/거절은 신규 `app/api/suggestions.py` 라우터에 두고, 작업·코멘트 resolve cascade는 `collaboration.py`의 공용 헬퍼로 단일화한다.

**Tech Stack:** FastAPI · SQLModel · SQLite · nh3(새니타이즈) · Python `difflib`(diff) · pytest · ruff. (AnthropicProvider는 이번 범위 제외 — 키 확보 후 별도 작업.)

---

## Context

PROGRESS.md 기준 Phase 1(백엔드 토대)·Phase 2(협업)는 완료·머지됨(master, 28 passed). core loop에서 아직 비어 있는 고리가 **AI diff/Suggestion**이다:

```
… 검토자 코멘트(=작업 자동 생성) → 기안자가 작업별 AI 챗으로 수정
→ AI가 전/후 HTML diff(Suggestion) 제안 → 수락(본문 갱신 + 작업·코멘트 자동 resolve) → …
```

`docs/spec.md`의 불변식과 빌더 결정(정책 B)을 구현한다:
- **Suggestion 수락 → 해당 Block HTML 갱신 + 연결된 Task·Comment 자동 resolve.**
- **정책 B**(spec.md L82): 같은 블록에 다중 `pending` 제안 허용, 하나 수락 시 나머지 `pending` → `stale`. "수락 후 stale 상태가 사용자에게 보여야 한다"(L85) 요건을 status로 충족.
- **Mock 규칙**(spec.md L75): 입력(원본 블록 HTML + 코멘트/요청 텍스트) → 결정론적 before/after. 무작위·외부호출 없음.
- 저장 전 새니타이즈, 저장·diff·docx 동일 HTML 기준(불변식).

**선결 결정(이 계획에 반영):**
- **마이그레이션:** Suggestion은 신규 테이블만 추가 → `SQLModel.metadata.create_all`이 그대로 처리(기존 ALTER 없음). 데모이므로 Alembic 미도입, drop-recreate 허용. (Phase 2와 동일 전략.)
- **FK cascade:** 데모에서 Task/Document를 삭제하는 경로가 없어 orphan이 실제로 발생하지 않음 → `ON DELETE` cascade/relationship 미설정(기존 엔티티와 동일). 향후 삭제 기능 도입 시 재검토.
- **API 형태:** 분리형 — `POST /tasks/{id}/messages`는 user 메시지만 저장(현행 유지), 별도 `POST /tasks/{id}/suggestions`가 LLM 호출→Suggestion 생성.

---

## File Structure

**신규 생성:**
- `backend/app/llm/__init__.py` — 빈 패키지 마커.
- `backend/app/llm/base.py` — `LlmProvider` Protocol + `SuggestionDraft` DTO.
- `backend/app/llm/mock.py` — 결정론적 `MockProvider`.
- `backend/app/llm/factory.py` — `get_provider()` (설정 `llm_provider` 스위치).
- `backend/app/html/diff.py` — `build_diff_html(before, after)` 단어 단위 `<ins>`/`<del>`.
- `backend/app/api/suggestion_schemas.py` — `SuggestionRead`.
- `backend/app/api/suggestions.py` — 생성/목록/수락/거절 라우터.
- `backend/tests/test_diff.py`, `tests/test_llm.py`, `tests/test_suggestions_api.py`.

**수정:**
- `backend/app/models/enums.py` — `SuggestionStatus` enum 추가.
- `backend/app/models/collaboration.py` — `Suggestion` 엔티티 + `resolve_task_and_linked_comment` 헬퍼(아니, 헬퍼는 라우터 계층이므로 collaboration.py 라우터에) — 모델 파일엔 `Suggestion`만.
- `backend/app/models/__init__.py` — `Suggestion`/`SuggestionStatus` re-export.
- `backend/app/api/collaboration.py` — resolve cascade를 공용 헬퍼로 추출(`resolve_task`가 호출), suggestions 라우터가 재사용.
- `backend/app/api/collaboration_schemas.py` — `ChatMessageCreate.content` min_length=1(이월 항목).
- `backend/app/api/documents.py` — `datetime.now(timezone.utc)` → `utcnow()`(이월 항목).
- `backend/app/main.py` — `suggestions_router` 등록.
- `backend/tests/test_tasks_api.py` — 빈 메시지 422 테스트 추가.

---

## Task P3-T1: 이월 정리 (utcnow 통일 · 빈 메시지 검증)

작은 독립 정리부터 처리해 이후 작업의 노이즈를 줄인다.

**Files:**
- Modify: `backend/app/api/documents.py:3` (imports), `:81`, `:102`
- Modify: `backend/app/api/collaboration_schemas.py:5`, `:42-43`
- Test: `backend/tests/test_tasks_api.py`

- [ ] **Step 1: 빈 메시지 거부 테스트(실패 확인)** — `backend/tests/test_tasks_api.py` 끝에 추가:

```python
def test_post_empty_message_rejected(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    task_id = ctx["task"]["id"]
    assert client.post(f"/tasks/{task_id}/messages", json={"content": ""}).status_code == 422
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_tasks_api.py::test_post_empty_message_rejected -q`
Expected: FAIL (현재 빈 문자열 허용 → 201 반환).

- [ ] **Step 3: `ChatMessageCreate`에 min_length 적용** — `backend/app/api/collaboration_schemas.py`:

5번 줄 import를 교체:
```python
from pydantic import BaseModel, Field
```
`ChatMessageCreate`를 교체:
```python
class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1)
```

- [ ] **Step 4: `documents.py`의 시각 함수 통일** — `backend/app/api/documents.py`:

3번 줄 `from datetime import datetime, timezone` 를 삭제하고, 17번 줄 `from app.html.sanitize import sanitize_html` 아래(local import 그룹)에 추가:
```python
from app.models.base import utcnow
```
81번 줄과 102번 줄의 `datetime.now(timezone.utc)` 를 모두 `utcnow()` 로 교체.

- [ ] **Step 5: 전체 테스트 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning`
Expected: PASS (29 passed — 기존 28 + 신규 1).

- [ ] **Step 6: 린트 확인**

Run: `cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: All checks passed / already formatted. (`datetime`/`timezone` 미사용 import 잔존 시 ruff F401로 잡힘 → 제거 확인.)

- [ ] **Step 7: Commit** — 먼저 `PROGRESS.md`에 항목 추가 후 커밋:

```bash
git add backend/app/api/documents.py backend/app/api/collaboration_schemas.py backend/tests/test_tasks_api.py PROGRESS.md
git commit -m "refactor(backend): unify utcnow and reject empty chat content — utcnow 통일·빈 챗 거부"
```

---

## Task P3-T2: `SuggestionStatus` enum + `Suggestion` 모델

**Files:**
- Modify: `backend/app/models/enums.py`
- Modify: `backend/app/models/collaboration.py`
- Modify: `backend/app/models/__init__.py`
- Test: `backend/tests/test_collaboration_models.py`

- [ ] **Step 1: 모델 영속화 테스트(실패 확인)** — `backend/tests/test_collaboration_models.py` 끝에 추가:

```python
def test_suggestion_persists(session: Session) -> None:
    from app.models import (
        Anchor,
        Block,
        Comment,
        Document,
        Section,
        Suggestion,
        SuggestionStatus,
        Task,
    )

    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)
    block = Block(document_id=doc.id, section=Section.purpose, html="<p>old</p>")
    session.add(block)
    session.commit()
    session.refresh(block)

    suggestion = Suggestion(
        task_id=1,
        block_id=block.id,
        before_html="<p>old</p>",
        after_html="<p>new</p>",
        diff_html="<del><p>old</p></del><ins><p>new</p></ins>",
    )
    session.add(suggestion)
    session.commit()
    session.refresh(suggestion)

    assert suggestion.id is not None
    assert suggestion.status == SuggestionStatus.pending
    assert suggestion.created_at is not None
```

> 참고: 이 테스트는 기존 import 스타일을 따른다. 파일 상단에 이미 필요한 import가 있다면 함수 내 import는 생략 가능(중복 시 ruff가 잡지 않으나, 기존 파일 패턴에 맞춰 상단 import로 옮겨도 됨).

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_collaboration_models.py::test_suggestion_persists -q`
Expected: FAIL (ImportError: `Suggestion` / `SuggestionStatus` 없음).

- [ ] **Step 3: `SuggestionStatus` 추가** — `backend/app/models/enums.py` 끝에 추가:

```python
class SuggestionStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    stale = "stale"
```

- [ ] **Step 4: `Suggestion` 엔티티 추가** — `backend/app/models/collaboration.py`:

8번 줄 enum import에 `SuggestionStatus` 추가:
```python
from app.models.enums import ChatRole, ResolveStatus, Role, SuggestionStatus
```
파일 끝에 추가:
```python
class Suggestion(SQLModel, table=True):
    """AI가 만든 블록 수정 제안(전/후 HTML diff). 수락 시 본문 갱신 + 작업·코멘트 resolve."""

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    before_html: str
    after_html: str
    diff_html: str
    status: SuggestionStatus = Field(default=SuggestionStatus.pending)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
```

- [ ] **Step 5: re-export** — `backend/app/models/__init__.py`:

collaboration import에 `Suggestion` 추가:
```python
from app.models.collaboration import Anchor, ChatMessage, Comment, Suggestion, Task
```
enums import에 `SuggestionStatus` 추가(알파벳 위치 — `Stage` 다음):
```python
from app.models.enums import (
    ChatRole,
    DocStatus,
    ResolveStatus,
    Role,
    Section,
    Stage,
    SuggestionStatus,
)
```
`__all__` 엔티티 그룹에 `"Suggestion"`(Stale 아님 — `"Stage"`와 혼동 금지; 엔티티 그룹의 `"HeaderField"`와 `"Task"` 사이), enum 그룹에 `"SuggestionStatus"`(`"Stage"` 다음) 추가:
```python
__all__ = [
    "Anchor",
    "Block",
    "ChatMessage",
    "Comment",
    "Document",
    "HeaderField",
    "Suggestion",
    "Task",
    "ChatRole",
    "DocStatus",
    "ResolveStatus",
    "Role",
    "Section",
    "Stage",
    "SuggestionStatus",
    "DEFAULT_HEADER_FIELDS",
    "DEFAULT_SECTIONS",
]
```

- [ ] **Step 6: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning`
Expected: PASS (30 passed).

- [ ] **Step 7: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/models/ backend/tests/test_collaboration_models.py PROGRESS.md
git commit -m "feat(backend): add Suggestion model and status enum — Suggestion 모델·상태 enum 추가"
```

---

## Task P3-T3: `build_diff_html` — 단어 단위 diff

**Files:**
- Create: `backend/app/html/diff.py`
- Test: `backend/tests/test_diff.py`

- [ ] **Step 1: diff 테스트(실패 확인)** — `backend/tests/test_diff.py`:

```python
"""build_diff_html 단어 단위 diff 테스트."""

from app.html.diff import build_diff_html


def test_diff_pure_insertion_from_empty() -> None:
    assert build_diff_html("", "<p>hello</p>") == "<ins><p>hello</p></ins>"


def test_diff_inserts_word_in_middle() -> None:
    out = build_diff_html("<p>hello world</p>", "<p>hello brave world</p>")
    assert out == "<p>hello <ins>brave </ins>world</p>"


def test_diff_marks_replacement() -> None:
    out = build_diff_html("<p>old</p>", "<p>new</p>")
    assert out == "<del><p>old</p></del><ins><p>new</p></ins>"


def test_diff_no_change_returns_original() -> None:
    assert build_diff_html("<p>same</p>", "<p>same</p>") == "<p>same</p>"
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_diff.py -q`
Expected: FAIL (ModuleNotFoundError: `app.html.diff`).

- [ ] **Step 3: 구현** — `backend/app/html/diff.py`:

```python
"""블록 전/후 HTML을 단어 단위로 비교해 <ins>/<del> 마킹된 diff HTML을 생성."""

import difflib
import re

# 공백 런 또는 비공백 토큰(태그·단어) 단위로 분할 — diff를 단어 경계에서 끊기 위함.
_TOKEN = re.compile(r"\s+|[^\s]+")


def _tokenize(html: str) -> list[str]:
    return _TOKEN.findall(html)


def build_diff_html(before_html: str, after_html: str) -> str:
    """before→after 의 단어 단위 diff를 <ins>(삽입)/<del>(삭제)로 표시한 HTML을 반환.

    백엔드가 결정론적으로 계산한다(같은 입력→같은 출력). 표시 전용이라
    저장되지 않으며, before/after는 이미 새니타이즈된 HTML을 전제로 한다.
    """
    before_tokens = _tokenize(before_html)
    after_tokens = _tokenize(after_html)
    matcher = difflib.SequenceMatcher(a=before_tokens, b=after_tokens, autojunk=False)
    parts: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            parts.append("".join(before_tokens[i1:i2]))
        elif tag == "delete":
            parts.append(f"<del>{''.join(before_tokens[i1:i2])}</del>")
        elif tag == "insert":
            parts.append(f"<ins>{''.join(after_tokens[j1:j2])}</ins>")
        elif tag == "replace":
            parts.append(f"<del>{''.join(before_tokens[i1:i2])}</del>")
            parts.append(f"<ins>{''.join(after_tokens[j1:j2])}</ins>")
    return "".join(parts)
```

- [ ] **Step 4: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_diff.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/html/diff.py backend/tests/test_diff.py PROGRESS.md
git commit -m "feat(backend): add word-level diff HTML builder — 단어 단위 diff HTML 생성기"
```

---

## Task P3-T4: LLM 추상화 계층 (Protocol + Mock + factory)

**Files:**
- Create: `backend/app/llm/__init__.py`, `backend/app/llm/base.py`, `backend/app/llm/mock.py`, `backend/app/llm/factory.py`
- Test: `backend/tests/test_llm.py`

- [ ] **Step 1: LLM 테스트(실패 확인)** — `backend/tests/test_llm.py`:

```python
"""MockProvider 결정론성 + provider factory 테스트."""

from app.llm.factory import get_provider
from app.llm.mock import MockProvider


def test_mock_provider_is_deterministic() -> None:
    provider = MockProvider()
    a = provider.generate_suggestion(original_html="<p>x</p>", task_context="더 명확히")
    b = provider.generate_suggestion(original_html="<p>x</p>", task_context="더 명확히")
    assert a == b
    assert "더 명확히" in a.after_html
    assert a.after_html.startswith("<p>x</p>")


def test_get_provider_returns_mock_by_default() -> None:
    assert isinstance(get_provider(), MockProvider)
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_llm.py -q`
Expected: FAIL (ModuleNotFoundError: `app.llm`).

- [ ] **Step 3: 패키지 마커** — `backend/app/llm/__init__.py` (빈 파일):

```python
```

- [ ] **Step 4: Protocol + DTO** — `backend/app/llm/base.py`:

```python
"""LLM 프로바이더 추상 인터페이스와 제안 결과 DTO."""

from dataclasses import dataclass
from typing import Protocol


@dataclass
class SuggestionDraft:
    """프로바이더가 반환하는 원시 제안 — after_html은 저장 전 새니타이즈된다."""

    after_html: str
    assistant_reply: str


class LlmProvider(Protocol):
    """블록 수정 제안을 생성하는 LLM 인터페이스."""

    def generate_suggestion(self, *, original_html: str, task_context: str) -> SuggestionDraft: ...
```

- [ ] **Step 5: MockProvider** — `backend/app/llm/mock.py`:

```python
"""결정론적 Mock LLM 프로바이더 — 키 없이 같은 입력→같은 출력."""

from app.llm.base import SuggestionDraft


class MockProvider:
    """원본 블록 HTML 끝에 요청 텍스트를 단락으로 덧붙인 결정론적 제안을 생성."""

    def generate_suggestion(self, *, original_html: str, task_context: str) -> SuggestionDraft:
        after_html = f"{original_html}<p>{task_context}</p>"
        reply = f"요청을 반영했습니다: {task_context}"
        return SuggestionDraft(after_html=after_html, assistant_reply=reply)
```

- [ ] **Step 6: factory** — `backend/app/llm/factory.py`:

```python
"""설정의 LLM_PROVIDER 값에 따라 프로바이더 구현을 선택."""

from app.config import settings
from app.llm.base import LlmProvider
from app.llm.mock import MockProvider


def get_provider() -> LlmProvider:
    """현재 설정에 맞는 LLM 프로바이더를 반환. anthropic은 키 확보 후 별도 구현."""
    if settings.llm_provider == "mock":
        return MockProvider()
    raise NotImplementedError(f"LLM provider not implemented: {settings.llm_provider}")
```

- [ ] **Step 7: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_llm.py -q`
Expected: PASS (2 passed).

- [ ] **Step 8: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/llm/ backend/tests/test_llm.py PROGRESS.md
git commit -m "feat(backend): add LLM provider protocol with deterministic mock — LLM 추상화·결정론적 Mock"
```

---

## Task P3-T5: resolve cascade 헬퍼 추출 (리팩터, 동작 불변)

수락 엔드포인트가 작업·코멘트 resolve 불변식을 재사용하도록 `resolve_task`의 cascade를 공용 헬퍼로 뽑는다. 기존 동작·테스트는 그대로 통과해야 한다.

**Files:**
- Modify: `backend/app/api/collaboration.py`

- [ ] **Step 1: 헬퍼 추가 + `resolve_task` 리팩터** — `backend/app/api/collaboration.py`:

3번 줄 아래 datetime import 추가(파일 상단 import 그룹의 stdlib 위치):
```python
from datetime import datetime
```
`_get_task_or_404` 정의 아래에 헬퍼 추가:
```python
def resolve_task_and_linked_comment(
    session: Session, task: Task, role: Role, now: datetime
) -> None:
    """작업을 resolved로 전환하고 연결된 코멘트도 함께 resolve(Block 본문은 불변)."""
    task.status = ResolveStatus.resolved
    task.resolved_at = now
    task.resolved_by = role
    session.add(task)
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            comment.status = ResolveStatus.resolved
            comment.resolved_at = now
            session.add(comment)
```
`resolve_task` 본문을 헬퍼 사용으로 교체:
```python
@router.post("/tasks/{task_id}/resolve", response_model=TaskRead)
def resolve_task(
    task_id: int,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> TaskRead:
    task = _get_task_or_404(session, task_id)
    resolve_task_and_linked_comment(session, task, role, utcnow())
    session.commit()
    session.refresh(task)
    return TaskRead.model_validate(task, from_attributes=True)
```

- [ ] **Step 2: 회귀 없음 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_tasks_api.py -q -W error::DeprecationWarning`
Expected: PASS (기존 resolve cascade 테스트 그대로 통과).

- [ ] **Step 3: 린트 확인**

Run: `cd backend && .venv/bin/ruff check backend/app/api/collaboration.py && .venv/bin/ruff format --check backend/app/api/collaboration.py`
Expected: 통과.

- [ ] **Step 4: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/api/collaboration.py PROGRESS.md
git commit -m "refactor(backend): extract task/comment resolve cascade helper — resolve cascade 공용 헬퍼 추출"
```

---

## Task P3-T6: Suggestion 생성·목록 엔드포인트

**Files:**
- Create: `backend/app/api/suggestion_schemas.py`, `backend/app/api/suggestions.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_suggestions_api.py`

- [ ] **Step 1: 생성/목록 테스트(실패 확인)** — `backend/tests/test_suggestions_api.py`:

```python
"""Suggestion 생성·목록·수락·거절 API 테스트."""

from fastapi.testclient import TestClient


def _doc_block_task(client: TestClient, body: str = "보강 필요") -> tuple[dict, int, int]:
    """문서 1건 + 첫 블록 코멘트 1건(→작업 자동 파생)을 만들고 (doc, block_id, task_id)."""
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    created = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": body},
    ).json()
    return doc, block_id, created["task"]["id"]


def test_create_suggestion_generates_diff_and_assistant_message(client: TestClient) -> None:
    _doc, block_id, task_id = _doc_block_task(client)
    res = client.post(f"/tasks/{task_id}/suggestions")
    assert res.status_code == 201
    s = res.json()
    assert s["status"] == "pending"
    assert s["block_id"] == block_id
    assert s["before_html"] == ""  # 새 문서 블록은 빈 HTML
    assert "보강 필요" in s["after_html"]
    assert "<ins>" in s["diff_html"]
    # assistant 응답이 챗 로그에 저장됨
    roles = [m["role"] for m in client.get(f"/tasks/{task_id}/messages").json()]
    assert roles == ["assistant"]


def test_messages_interleave_user_then_assistant(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    client.post(f"/tasks/{task_id}/messages", json={"content": "친절하게 바꿔줘"})
    client.post(f"/tasks/{task_id}/suggestions")
    roles = [m["role"] for m in client.get(f"/tasks/{task_id}/messages").json()]
    assert roles == ["user", "assistant"]


def test_list_suggestions(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    client.post(f"/tasks/{task_id}/suggestions")
    client.post(f"/tasks/{task_id}/suggestions")
    listed = client.get(f"/tasks/{task_id}/suggestions").json()
    assert len(listed) == 2
    assert [s["id"] for s in listed] == sorted(s["id"] for s in listed)


def test_create_suggestion_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/suggestions").status_code == 404
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_suggestions_api.py -q`
Expected: FAIL (404 라우트 없음 / import 에러).

- [ ] **Step 3: 스키마** — `backend/app/api/suggestion_schemas.py`:

```python
"""AI diff(Suggestion) 요청·응답 스키마."""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import SuggestionStatus


class SuggestionRead(BaseModel):
    id: int
    task_id: int
    block_id: int
    before_html: str
    after_html: str
    diff_html: str
    status: SuggestionStatus
    created_at: datetime
    updated_at: datetime
```

- [ ] **Step 4: 라우터(생성·목록)** — `backend/app/api/suggestions.py`:

```python
"""AI diff 라우터: 제안 생성(LLM)·목록·수락(본문 갱신+cascade resolve+정책 B)·거절."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.collaboration import _get_task_or_404, resolve_task_and_linked_comment
from app.api.deps import get_role
from app.api.suggestion_schemas import SuggestionRead
from app.db import get_session
from app.html.diff import build_diff_html
from app.html.sanitize import sanitize_html
from app.llm.factory import get_provider
from app.models import (
    Block,
    ChatMessage,
    ChatRole,
    Comment,
    Document,
    Role,
    Suggestion,
    SuggestionStatus,
    Task,
)
from app.models.base import utcnow

router = APIRouter(tags=["suggestions"])


def _get_suggestion_or_404(session: Session, suggestion_id: int) -> Suggestion:
    suggestion = session.get(Suggestion, suggestion_id)
    if suggestion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="suggestion not found"
        )
    return suggestion


@router.post(
    "/tasks/{task_id}/suggestions",
    status_code=status.HTTP_201_CREATED,
    response_model=SuggestionRead,
)
def create_suggestion(
    task_id: int,
    session: Session = Depends(get_session),
) -> SuggestionRead:
    task = _get_task_or_404(session, task_id)
    block = session.get(Block, task.block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")

    # 컨텍스트: 원본 코멘트 + 작업별 user 챗 메시지(생성 시점 DB 상태에서 결정론적으로 구성).
    context_parts: list[str] = []
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            context_parts.append(comment.body)
    user_messages = session.scalars(
        select(ChatMessage)
        .where(ChatMessage.task_id == task_id, ChatMessage.role == ChatRole.user)
        .order_by(ChatMessage.id)
    ).all()
    context_parts.extend(m.content for m in user_messages)
    task_context = "\n".join(context_parts)

    draft = get_provider().generate_suggestion(
        original_html=block.html, task_context=task_context
    )
    after_html = sanitize_html(draft.after_html)  # 저장 전 새니타이즈(보안 경계)
    diff_html = build_diff_html(block.html, after_html)

    suggestion = Suggestion(
        task_id=task_id,
        block_id=block.id,
        before_html=block.html,
        after_html=after_html,
        diff_html=diff_html,
    )
    session.add(suggestion)
    # assistant 응답을 챗 로그에 함께 저장(Phase 3에서 assistant 메시지 도입).
    session.add(
        ChatMessage(task_id=task_id, role=ChatRole.assistant, content=draft.assistant_reply)
    )
    session.commit()
    session.refresh(suggestion)
    return SuggestionRead.model_validate(suggestion, from_attributes=True)


@router.get("/tasks/{task_id}/suggestions", response_model=list[SuggestionRead])
def list_suggestions(
    task_id: int,
    session: Session = Depends(get_session),
) -> list[SuggestionRead]:
    _get_task_or_404(session, task_id)
    suggestions = session.scalars(
        select(Suggestion).where(Suggestion.task_id == task_id).order_by(Suggestion.id)
    ).all()
    return [SuggestionRead.model_validate(s, from_attributes=True) for s in suggestions]
```

> 수락/거절 라우터는 P3-T7에서 같은 파일에 추가한다. `Document`/`Role`/`SuggestionStatus` import는 그때 사용되므로, T6 시점에 ruff F401(미사용 import)이 뜨면 T7 코드를 함께 추가하거나, T6에서는 해당 import 줄을 잠시 빼고 T7에서 추가한다. **권장: T6와 T7을 연속 실행**하여 import를 한 번에 맞춘다.

- [ ] **Step 5: 라우터 등록** — `backend/app/main.py`:

10번 줄 `from app.api.documents import router as documents_router` 아래 추가:
```python
from app.api.suggestions import router as suggestions_router
```
`app.include_router(collaboration_router)` 아래 추가:
```python
app.include_router(suggestions_router)
```

- [ ] **Step 6: 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_suggestions_api.py -q -W error::DeprecationWarning`
Expected: PASS (4 passed — 생성/interleave/목록/404).

- [ ] **Step 7: Commit** — `PROGRESS.md` 갱신 후:

```bash
git add backend/app/api/suggestion_schemas.py backend/app/api/suggestions.py backend/app/main.py backend/tests/test_suggestions_api.py PROGRESS.md
git commit -m "feat(backend): generate and list AI suggestions via mock LLM — Mock LLM 제안 생성·목록"
```

---

## Task P3-T7: Suggestion 수락·거절 (본문 갱신 + cascade resolve + 정책 B)

**Files:**
- Modify: `backend/app/api/suggestions.py`
- Test: `backend/tests/test_suggestions_api.py`

- [ ] **Step 1: 수락·거절 테스트(실패 확인)** — `backend/tests/test_suggestions_api.py` 끝에 추가:

```python
def test_accept_updates_block_and_resolves_task_comment(client: TestClient) -> None:
    doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()

    res = client.post(f"/suggestions/{s['id']}/accept", headers={"X-Role": "drafter"})
    assert res.status_code == 200
    assert res.json()["status"] == "accepted"

    block = client.get(f"/documents/{doc['id']}").json()["blocks"][0]
    assert block["html"] == s["after_html"]  # 본문이 after_html로 갱신

    tasks = client.get(f"/documents/{doc['id']}/tasks").json()
    assert tasks[0]["status"] == "resolved"
    assert tasks[0]["resolved_by"] == "drafter"
    comments = client.get(f"/documents/{doc['id']}/comments").json()
    assert comments[0]["status"] == "resolved"


def test_accept_marks_other_pending_on_same_block_stale(client: TestClient) -> None:
    doc = client.post("/documents").json()
    doc_id = doc["id"]
    block_id = doc["blocks"][0]["id"]
    t1 = client.post(
        f"/documents/{doc_id}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "첫째"},
    ).json()["task"]["id"]
    t2 = client.post(
        f"/documents/{doc_id}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "둘째"},
    ).json()["task"]["id"]
    s1 = client.post(f"/tasks/{t1}/suggestions").json()
    client.post(f"/tasks/{t2}/suggestions")

    client.post(f"/suggestions/{s1['id']}/accept")

    s2_after = client.get(f"/tasks/{t2}/suggestions").json()[0]
    assert s2_after["status"] == "stale"  # 정책 B: 같은 블록 다른 pending → stale
    tasks = {t["id"]: t for t in client.get(f"/documents/{doc_id}/tasks").json()}
    assert tasks[t2]["status"] == "open"  # stale 제안의 작업은 아직 open


def test_accept_non_pending_returns_409(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    client.post(f"/suggestions/{s['id']}/accept")
    assert client.post(f"/suggestions/{s['id']}/accept").status_code == 409


def test_reject_does_not_touch_block(client: TestClient) -> None:
    doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    res = client.post(f"/suggestions/{s['id']}/reject")
    assert res.status_code == 200
    assert res.json()["status"] == "rejected"
    block = client.get(f"/documents/{doc['id']}").json()["blocks"][0]
    assert block["html"] == ""  # 거절은 본문 불변


def test_reject_non_pending_returns_409(client: TestClient) -> None:
    _doc, _block_id, task_id = _doc_block_task(client)
    s = client.post(f"/tasks/{task_id}/suggestions").json()
    client.post(f"/suggestions/{s['id']}/reject")
    assert client.post(f"/suggestions/{s['id']}/reject").status_code == 409


def test_accept_missing_suggestion_404(client: TestClient) -> None:
    assert client.post("/suggestions/9999/accept").status_code == 404
```

- [ ] **Step 2: 실패 확인**

Run: `cd backend && .venv/bin/python -m pytest tests/test_suggestions_api.py -q`
Expected: FAIL (accept/reject 라우트 없음).

- [ ] **Step 3: 수락·거절 라우터 추가** — `backend/app/api/suggestions.py` 끝에 추가:

```python
@router.post("/suggestions/{suggestion_id}/accept", response_model=SuggestionRead)
def accept_suggestion(
    suggestion_id: int,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> SuggestionRead:
    suggestion = _get_suggestion_or_404(session, suggestion_id)
    if suggestion.status != SuggestionStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"suggestion not pending: {suggestion.status.value}",
        )

    now = utcnow()
    block = session.get(Block, suggestion.block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")

    # 1) 본문 블록 HTML 갱신(이미 새니타이즈된 after_html). 문서 갱신 시각 반영.
    block.html = suggestion.after_html
    session.add(block)
    doc = session.get(Document, block.document_id)
    if doc is not None:
        doc.updated_at = now
        session.add(doc)

    # 2) 연결된 작업·코멘트 자동 resolve(불변식).
    task = session.get(Task, suggestion.task_id)
    if task is not None:
        resolve_task_and_linked_comment(session, task, role, now)

    # 3) 수락 처리.
    suggestion.status = SuggestionStatus.accepted
    suggestion.updated_at = now
    session.add(suggestion)

    # 4) 정책 B: 같은 블록의 다른 pending 제안을 stale로 전이.
    others = session.scalars(
        select(Suggestion).where(
            Suggestion.block_id == suggestion.block_id,
            Suggestion.id != suggestion.id,
            Suggestion.status == SuggestionStatus.pending,
        )
    ).all()
    for other in others:
        other.status = SuggestionStatus.stale
        other.updated_at = now
        session.add(other)

    session.commit()
    session.refresh(suggestion)
    return SuggestionRead.model_validate(suggestion, from_attributes=True)


@router.post("/suggestions/{suggestion_id}/reject", response_model=SuggestionRead)
def reject_suggestion(
    suggestion_id: int,
    session: Session = Depends(get_session),
) -> SuggestionRead:
    suggestion = _get_suggestion_or_404(session, suggestion_id)
    if suggestion.status != SuggestionStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"suggestion not pending: {suggestion.status.value}",
        )
    suggestion.status = SuggestionStatus.rejected
    suggestion.updated_at = utcnow()
    session.add(suggestion)
    session.commit()
    session.refresh(suggestion)
    return SuggestionRead.model_validate(suggestion, from_attributes=True)
```

- [ ] **Step 4: 전체 통과 확인**

Run: `cd backend && .venv/bin/python -m pytest -q -W error::DeprecationWarning`
Expected: PASS (전체 그린, ~46 passed).

- [ ] **Step 5: 린트 확인**

Run: `cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .`
Expected: All checks passed / already formatted.

- [ ] **Step 6: Commit** — `PROGRESS.md` 갱신(+ Phase 3 완료 요약) 후:

```bash
git add backend/app/api/suggestions.py backend/tests/test_suggestions_api.py PROGRESS.md
git commit -m "feat(backend): accept/reject suggestion with cascade resolve and stale policy — 제안 수락·거절(cascade·정책 B)"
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

**수동 end-to-end (서버 기동 후 core loop 한 바퀴):**
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000   # 별도 터미널
```
```bash
# 1) 문서 생성 → block_id 확보
curl -s -XPOST localhost:8000/documents | python -m json.tool
# 2) 첫 블록에 코멘트(→작업 자동 파생). {doc_id}/{block_id} 치환
curl -s -XPOST localhost:8000/documents/1/comments -H 'X-Role: reviewer' \
  -H 'Content-Type: application/json' -d '{"block_id":1,"body":"문구를 더 명확히"}'
# 3) 작업별 챗 메시지(선택)
curl -s -XPOST localhost:8000/tasks/1/messages \
  -H 'Content-Type: application/json' -d '{"content":"공손하게 바꿔줘"}'
# 4) 제안 생성 → diff_html에 <ins>, before/after 확인
curl -s -XPOST localhost:8000/tasks/1/suggestions | python -m json.tool
# 5) 수락 → 본문 갱신 + 작업·코멘트 resolve 확인
curl -s -XPOST localhost:8000/suggestions/1/accept -H 'X-Role: drafter'
curl -s localhost:8000/documents/1 | python -m json.tool          # block html이 after_html로 바뀜
curl -s localhost:8000/documents/1/tasks | python -m json.tool    # status=resolved
# 6) 정책 B 확인: 같은 블록에 코멘트 둘 → 제안 둘 → 하나 수락 → 나머지 stale
```

검증 포인트:
- 같은 입력으로 4)를 두 번 호출하면 동일 `after_html`/`diff_html`(MockProvider 결정론).
- 5) 수락 후 `GET /documents/1` 블록 HTML = 제안 `after_html`, 연결 작업·코멘트 `resolved`.
- 6) 첫 제안 수락 시 같은 블록 다른 `pending` 제안 → `stale`, 그 작업은 `open` 유지.

---

## Self-Review Notes

- **Spec coverage:** Suggestion 모델(L60)·수락 불변식(L65)·Mock 규칙(L75)·정책 B(L82)·diff 단어 강조 — 모두 T2~T7에 매핑. docx 출력은 Phase 5 범위라 제외.
- **Type consistency:** `SuggestionStatus`(pending/accepted/rejected/stale), `SuggestionDraft(after_html, assistant_reply)`, `build_diff_html(before_html, after_html)`, `resolve_task_and_linked_comment(session, task, role, now)` — 전 태스크 동일 시그니처 사용 확인.
- **이월 처리:** utcnow 통일(T1)·빈 메시지 검증(T1)·`__all__` 정렬(T2)·assistant interleave 테스트(T6)·FK cascade/마이그레이션(Context에서 "미설정/ create_all 유지"로 결정·기록).
- **범위 밖(다음 단계):** AnthropicProvider 실제 구현, 워크플로우 전이·권한 강제(Phase 4), `.docx` 출력(Phase 5), 프론트엔드.

---

## Execution Handoff

브랜치 권장: `feat/phase3-ai-diff` (Phase 1/2 컨벤션과 동일, 완료 후 master 머지).

**두 가지 실행 옵션:**
1. **Subagent-Driven (추천)** — 태스크마다 fresh subagent + 2단계 리뷰, 태스크 사이 점검.
2. **Inline Execution** — 이 세션에서 executing-plans로 체크포인트 배치 실행.
