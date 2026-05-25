# Phase 2: Collaboration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 검토자가 블록에 코멘트를 달면 Anchor + Task가 자동 파생되고, 기안자가 작업 목록을 보고 작업을 수동 완료(연결 코멘트 함께 resolve)하며, 작업별 챗 메시지를 저장/조회하는 협업 계층을 만든다.

**Architecture:** Phase 1 백엔드(FastAPI + SQLModel/SQLite) 위에 협업 엔티티(Anchor/Comment/Task/ChatMessage)와 라우터를 추가한다. 역할은 `X-Role` 헤더로 받아 저장만 하고 강제하지 않는다(강제는 Phase 4). 조회는 Phase 1과 동일하게 `session.scalars(select(...))`를 쓴다.

**Tech Stack:** Python 3.13, FastAPI, SQLModel, SQLite, pytest (Phase 1과 동일 venv: `backend/.venv`).

---

## 컨텍스트 / 결정사항 (구현자는 반드시 숙지)

- 이 계획은 **Phase 2만** 상세화한다. Phase 3(AI diff/Suggestion·정책 B), Phase 4(워크플로우 전이·역할 강제·.docx), Phase 5(프론트)는 범위 밖.
- **역할 처리:** `X-Role` 헤더(값: `drafter`/`reviewer`/`approver`)를 읽어 `Comment.author_role`, `Task.resolved_by`에 저장한다. **권한 강제는 하지 않는다**(어떤 역할이든 어떤 액션 가능). 헤더 없으면 `drafter` 기본값, 잘못된 값이면 422.
- **ChatMessage는 저장/조회만** — AI 응답(assistant 메시지)·Suggestion 생성은 Phase 3. Phase 2의 메시지 생성은 항상 `role=user`.
- **수동 Task 생성 엔드포인트는 만들지 않는다**(YAGNI — 핵심 루프에 없음). `Task.comment_id`는 nullable로 두어 향후 수동 작업을 허용하지만, Phase 2는 코멘트 파생 작업만 생성한다.
- **마이그레이션 불필요:** Phase 2는 테이블 추가만 하므로 `create_db_and_tables()`(=`SQLModel.metadata.create_all`)가 새 테이블을 생성한다. 기존 테이블 ALTER 없음.
- **FK cascade 보류:** 삭제 연산이 없음(resolve는 status 변경). Phase 1처럼 plain FK 컬럼만 둔다.
- **원자성:** 다중 행 생성(코멘트→앵커→작업)은 `session.flush()`로 PK를 확보한 뒤 **단일 `session.commit()`**으로 처리한다(Phase 1 리뷰 권고 반영).
- **금지 토큰:** 파일 내용에 `exec` 바로 뒤 여는 괄호가 오는 토큰을 쓰지 말 것(레포 보안 훅 오탐). SQLModel 조회는 `session.scalars(select(...))`로 한다.

---

## File Structure (Phase 2)

```
backend/app/
  models/
    base.py            # NEW: utcnow() 공용 타임스탬프 (document.py에서 분리)
    enums.py           # MODIFY: ResolveStatus, Role, ChatRole 추가
    collaboration.py   # NEW: Anchor, Comment, Task, ChatMessage
    document.py        # MODIFY: utcnow를 base에서 import (중복 제거)
    __init__.py        # MODIFY: 신규 엔티티/enum re-export
  api/
    deps.py            # NEW: get_role(X-Role), get_document_or_404
    collaboration_schemas.py  # NEW: 협업 요청/응답 스키마
    collaboration.py   # NEW: 코멘트/작업/메시지 라우터
    documents.py       # MODIFY: _get_doc_or_404 → deps.get_document_or_404 사용
    main.py            # MODIFY: collaboration 라우터 등록
backend/tests/
  test_collaboration_models.py   # NEW (Task 1)
  test_comments_api.py           # NEW (Task 2, 3)
  test_tasks_api.py              # NEW (Task 4, 5)
```

---

### Task 1: 공용 utcnow + 협업 enum + 협업 모델

**Files:**
- Create: `backend/app/models/base.py`
- Modify: `backend/app/models/document.py` (utcnow를 base에서 import)
- Modify: `backend/app/models/enums.py` (ResolveStatus, Role, ChatRole 추가)
- Create: `backend/app/models/collaboration.py`
- Modify: `backend/app/models/__init__.py` (re-export 추가)
- Test: `backend/tests/test_collaboration_models.py`

- [ ] **Step 1: 공용 utcnow 모듈 작성** — `backend/app/models/base.py`:
```python
"""모델 공용 유틸 — UTC 타임스탬프 생성."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
```

- [ ] **Step 2: document.py를 공용 utcnow로 전환** — `backend/app/models/document.py`의 상단 import 블록과 `_utcnow` 정의를 교체한다.

기존:
```python
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from app.models.enums import DocStatus, Section, Stage


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)
```
교체 후:
```python
from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import utcnow
from app.models.enums import DocStatus, Section, Stage
```
그리고 `Document`의 두 필드에서 `default_factory=_utcnow` → `default_factory=utcnow`로 바꾼다. (다른 코드는 건드리지 않는다. `timezone` import 제거됨에 유의.)

- [ ] **Step 3: enum 추가** — `backend/app/models/enums.py` 파일 끝에 아래 3개 enum을 추가한다(기존 Stage/DocStatus/Section은 그대로):
```python
class ResolveStatus(str, enum.Enum):
    open = "open"
    resolved = "resolved"


class Role(str, enum.Enum):
    drafter = "drafter"
    reviewer = "reviewer"
    approver = "approver"


class ChatRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"
```

- [ ] **Step 4: 협업 모델 작성** — `backend/app/models/collaboration.py`:
```python
"""협업 엔티티: Anchor, Comment, Task, ChatMessage."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import utcnow
from app.models.enums import ChatRole, ResolveStatus, Role


class Anchor(SQLModel, table=True):
    """코멘트/작업이 가리키는 문서 내 기준점(v1은 블록 단위)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)


class Comment(SQLModel, table=True):
    """검토자가 블록에 다는 코멘트. 생성 시 Anchor+Task가 자동 파생된다."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    anchor_id: int = Field(foreign_key="anchor.id")
    author_role: Role
    body: str
    status: ResolveStatus = Field(default=ResolveStatus.open)
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: datetime | None = Field(default=None)


class Task(SQLModel, table=True):
    """작업 단위. 코멘트에서 자동 생성되며(comment_id), 향후 수동 생성도 허용(nullable)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    comment_id: int | None = Field(default=None, foreign_key="comment.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    title: str
    status: ResolveStatus = Field(default=ResolveStatus.open)
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: datetime | None = Field(default=None)
    resolved_by: Role | None = Field(default=None)


class ChatMessage(SQLModel, table=True):
    """작업별 챗 메시지. Phase 2는 user 메시지 저장/조회만(assistant는 Phase 3)."""

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id", index=True)
    role: ChatRole
    content: str
    created_at: datetime = Field(default_factory=utcnow)
```

- [ ] **Step 5: __init__ re-export 추가** — `backend/app/models/__init__.py` 전체를 아래로 교체:
```python
"""모델 패키지 — 엔티티/enum/템플릿 상수 re-export."""

from app.models.collaboration import Anchor, ChatMessage, Comment, Task
from app.models.document import Block, Document, HeaderField
from app.models.enums import (
    ChatRole,
    DocStatus,
    ResolveStatus,
    Role,
    Section,
    Stage,
)
from app.models.template import DEFAULT_HEADER_FIELDS, DEFAULT_SECTIONS

__all__ = [
    "Anchor",
    "Block",
    "ChatMessage",
    "Comment",
    "Document",
    "HeaderField",
    "Task",
    "ChatRole",
    "DocStatus",
    "ResolveStatus",
    "Role",
    "Section",
    "Stage",
    "DEFAULT_HEADER_FIELDS",
    "DEFAULT_SECTIONS",
]
```

- [ ] **Step 6: 실패하는 테스트 작성** — `backend/tests/test_collaboration_models.py`:
```python
"""협업 모델 영속화 테스트."""

from sqlmodel import Session, select

from app.models import (
    Anchor,
    Block,
    ChatMessage,
    Comment,
    Document,
    Role,
    Section,
    Task,
)


def test_collaboration_entities_persist_and_link(session: Session) -> None:
    doc = Document()
    session.add(doc)
    session.flush()
    block = Block(document_id=doc.id, section=Section.reason, html="<p>사유</p>", order=0)
    session.add(block)
    session.flush()

    anchor = Anchor(document_id=doc.id, block_id=block.id)
    session.add(anchor)
    session.flush()
    comment = Comment(
        document_id=doc.id,
        block_id=block.id,
        anchor_id=anchor.id,
        author_role=Role.reviewer,
        body="예산 근거 보강 필요",
    )
    session.add(comment)
    session.flush()
    task = Task(document_id=doc.id, comment_id=comment.id, block_id=block.id, title="예산 근거 보강")
    session.add(task)
    session.flush()
    session.add(ChatMessage(task_id=task.id, role="user", content="반영해줘"))
    session.commit()

    loaded_comment = session.get(Comment, comment.id)
    assert loaded_comment.author_role == Role.reviewer
    assert loaded_comment.status.value == "open"
    assert loaded_comment.resolved_at is None

    tasks = session.scalars(select(Task).where(Task.document_id == doc.id)).all()
    assert len(tasks) == 1
    assert tasks[0].comment_id == comment.id
    assert tasks[0].resolved_by is None

    messages = session.scalars(select(ChatMessage).where(ChatMessage.task_id == task.id)).all()
    assert [m.content for m in messages] == ["반영해줘"]
    assert messages[0].role.value == "user"
```

- [ ] **Step 7: 테스트 통과 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_collaboration_models.py -v`
Expected: PASS. 이어서 전체 `pytest -q -W error::DeprecationWarning`로 Phase 1 테스트가 document.py 리팩터 후에도 통과하는지 확인.

- [ ] **Step 8: 커밋**
```bash
git add backend/app/models backend/tests/test_collaboration_models.py PROGRESS.md
git commit -m "feat(backend): add collaboration models (anchor/comment/task/chat) — 협업 모델 추가"
```

---

### Task 2: X-Role 의존성 + 코멘트 생성(Anchor+Task 자동 파생)

**Files:**
- Create: `backend/app/api/deps.py`
- Modify: `backend/app/api/documents.py` (`_get_doc_or_404` → `deps.get_document_or_404`)
- Create: `backend/app/api/collaboration_schemas.py`
- Create: `backend/app/api/collaboration.py`
- Modify: `backend/app/main.py` (collaboration 라우터 등록)
- Test: `backend/tests/test_comments_api.py`

- [ ] **Step 1: 공용 API 의존성 작성** — `backend/app/api/deps.py`:
```python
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
    doc = session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    return doc
```

- [ ] **Step 2: documents.py를 공용 헬퍼로 전환** — `backend/app/api/documents.py`에서 로컬 `_get_doc_or_404` 정의(함수 전체)를 삭제하고, import에 `from app.api.deps import get_document_or_404`를 추가한 뒤, 본문의 `_get_doc_or_404(session, document_id)` 호출 3곳(`get_document`, `update_field`, `update_block`)을 `get_document_or_404(document_id, session)`로 바꾼다.

삭제할 정의:
```python
def _get_doc_or_404(session: Session, document_id: int) -> Document:
    doc = session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not found")
    return doc
```
호출부 예(`get_document`):
```python
    doc = get_document_or_404(document_id, session)
```
`update_field`/`update_block` 내부의 `doc = _get_doc_or_404(session, document_id)` → `doc = get_document_or_404(document_id, session)`. (import 그룹의 local 섹션에 `from app.api.deps import get_document_or_404` 추가.)

- [ ] **Step 3: 협업 스키마 작성** — `backend/app/api/collaboration_schemas.py`:
```python
"""협업(코멘트/작업/메시지) 요청·응답 스키마."""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ChatRole, ResolveStatus, Role


class CommentCreate(BaseModel):
    block_id: int
    body: str


class CommentRead(BaseModel):
    id: int
    block_id: int
    anchor_id: int
    author_role: Role
    body: str
    status: ResolveStatus
    created_at: datetime
    resolved_at: datetime | None


class TaskRead(BaseModel):
    id: int
    comment_id: int | None
    block_id: int
    title: str
    status: ResolveStatus
    created_at: datetime
    resolved_at: datetime | None
    resolved_by: Role | None


class CommentCreateResult(BaseModel):
    comment: CommentRead
    task: TaskRead


class ChatMessageCreate(BaseModel):
    content: str


class ChatMessageRead(BaseModel):
    id: int
    role: ChatRole
    content: str
    created_at: datetime
```

- [ ] **Step 4: 실패하는 테스트 작성** — `backend/tests/test_comments_api.py`:
```python
"""코멘트 생성 API 테스트 — Anchor+Task 자동 파생."""

from fastapi.testclient import TestClient


def _create_doc(client: TestClient) -> dict:
    return client.post("/documents").json()


def test_create_comment_derives_anchor_and_task(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]

    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "예산 근거 보강 필요"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["comment"]["body"] == "예산 근거 보강 필요"
    assert body["comment"]["author_role"] == "reviewer"
    assert body["comment"]["status"] == "open"
    assert body["comment"]["anchor_id"] is not None
    # 코멘트 생성으로 작업이 자동 파생됨
    assert body["task"]["comment_id"] == body["comment"]["id"]
    assert body["task"]["block_id"] == block_id
    assert body["task"]["status"] == "open"


def test_create_comment_defaults_role_to_drafter_when_header_absent(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]
    response = client.post(
        f"/documents/{doc['id']}/comments",
        json={"block_id": block_id, "body": "오타 수정"},
    )
    assert response.status_code == 201
    assert response.json()["comment"]["author_role"] == "drafter"


def test_create_comment_invalid_role_422(client: TestClient) -> None:
    doc = _create_doc(client)
    block_id = doc["blocks"][0]["id"]
    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "manager"},
        json={"block_id": block_id, "body": "x"},
    )
    assert response.status_code == 422


def test_create_comment_block_not_in_document_404(client: TestClient) -> None:
    doc = _create_doc(client)
    other = _create_doc(client)
    other_block_id = other["blocks"][0]["id"]
    # 다른 문서의 블록 id로 코멘트를 달면 404 (소유권 가드)
    response = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": other_block_id, "body": "x"},
    )
    assert response.status_code == 404
```

- [ ] **Step 5: 라우터 작성** — `backend/app/api/collaboration.py`:
```python
"""협업 라우터: 코멘트 생성(Anchor+Task 자동 파생), 작업/메시지."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.api.collaboration_schemas import (
    CommentCreate,
    CommentCreateResult,
    CommentRead,
    TaskRead,
)
from app.api.deps import get_role
from app.db import get_session
from app.models import Anchor, Block, Comment, Role, Task

router = APIRouter(tags=["collaboration"])


@router.post(
    "/documents/{document_id}/comments",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentCreateResult,
)
def create_comment(
    document_id: int,
    payload: CommentCreate,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> CommentCreateResult:
    block = session.get(Block, payload.block_id)
    if block is None or block.document_id != document_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")

    # 코멘트 → Anchor + Task 자동 파생 (단일 트랜잭션, flush로 PK 확보).
    anchor = Anchor(document_id=document_id, block_id=block.id)
    session.add(anchor)
    session.flush()
    comment = Comment(
        document_id=document_id,
        block_id=block.id,
        anchor_id=anchor.id,
        author_role=role,
        body=payload.body,
    )
    session.add(comment)
    session.flush()
    task = Task(
        document_id=document_id,
        comment_id=comment.id,
        block_id=block.id,
        title=payload.body,
    )
    session.add(task)
    session.commit()
    session.refresh(comment)
    session.refresh(task)

    return CommentCreateResult(
        comment=CommentRead.model_validate(comment, from_attributes=True),
        task=TaskRead.model_validate(task, from_attributes=True),
    )
```

- [ ] **Step 6: 라우터 등록** — `backend/app/main.py`에 collaboration 라우터를 등록한다. import 그룹에 `from app.api.collaboration import router as collaboration_router`를 추가하고, `app.include_router(documents_router)` 다음 줄에 `app.include_router(collaboration_router)`를 추가한다. (다른 코드는 변경하지 않는다.)

- [ ] **Step 7: 테스트 통과 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_comments_api.py -v` → PASS.
이어서 전체: `pytest -q -W error::DeprecationWarning` → 모두 PASS(documents.py 리팩터 회귀 없음 확인).

- [ ] **Step 8: 커밋**
```bash
git add backend/app/api backend/app/main.py backend/tests/test_comments_api.py PROGRESS.md
git commit -m "feat(backend): add comment creation with auto anchor/task — 코멘트 생성 시 앵커·작업 자동 파생"
```

---

### Task 3: 코멘트/작업 목록 조회

**Files:**
- Modify: `backend/app/api/collaboration.py` (GET 엔드포인트 2개 추가)
- Modify: `backend/tests/test_comments_api.py` (목록 테스트 추가)

- [ ] **Step 1: 실패하는 테스트 추가** — `backend/tests/test_comments_api.py` 끝에 추가:
```python
def test_list_comments_and_tasks(client: TestClient) -> None:
    doc = _create_doc(client)
    b0 = doc["blocks"][0]["id"]
    b1 = doc["blocks"][1]["id"]
    client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": b0, "body": "코멘트1"},
    )
    client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": b1, "body": "코멘트2"},
    )

    comments = client.get(f"/documents/{doc['id']}/comments")
    tasks = client.get(f"/documents/{doc['id']}/tasks")
    assert comments.status_code == 200
    assert tasks.status_code == 200
    assert [c["body"] for c in comments.json()] == ["코멘트1", "코멘트2"]
    assert len(tasks.json()) == 2
    assert {t["title"] for t in tasks.json()} == {"코멘트1", "코멘트2"}


def test_list_for_missing_document_404(client: TestClient) -> None:
    assert client.get("/documents/9999/comments").status_code == 404
    assert client.get("/documents/9999/tasks").status_code == 404
```

- [ ] **Step 2: 테스트 실패 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_comments_api.py -k "list" -v` → FAIL(엔드포인트 없음, 404/405).

- [ ] **Step 3: GET 엔드포인트 구현** — `backend/app/api/collaboration.py`에 추가한다. 먼저 import를 보강한다:
  - `from sqlmodel import Session, select` (select 추가)
  - `from app.api.collaboration_schemas import (..., CommentRead, TaskRead)` (이미 있음)
  - `from app.api.deps import get_document_or_404, get_role`
  - `from app.models import Anchor, Block, Comment, Document, Role, Task`

그리고 아래 두 라우트를 추가:
```python
@router.get("/documents/{document_id}/comments", response_model=list[CommentRead])
def list_comments(
    document_id: int,
    session: Session = Depends(get_session),
    _doc: Document = Depends(get_document_or_404),
) -> list[CommentRead]:
    comments = session.scalars(
        select(Comment).where(Comment.document_id == document_id).order_by(Comment.id)
    ).all()
    return [CommentRead.model_validate(c, from_attributes=True) for c in comments]


@router.get("/documents/{document_id}/tasks", response_model=list[TaskRead])
def list_tasks(
    document_id: int,
    session: Session = Depends(get_session),
    _doc: Document = Depends(get_document_or_404),
) -> list[TaskRead]:
    tasks = session.scalars(
        select(Task).where(Task.document_id == document_id).order_by(Task.id)
    ).all()
    return [TaskRead.model_validate(t, from_attributes=True) for t in tasks]
```
> `get_document_or_404`는 경로의 `document_id`를 받아 문서 존재를 강제한다(없으면 404). 결과 doc 자체는 쓰지 않으므로 `_doc`로 받는다.

- [ ] **Step 4: 테스트 통과 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_comments_api.py -v` → 모두 PASS. 이어 `pytest -q -W error::DeprecationWarning` 전체 PASS.

- [ ] **Step 5: 커밋**
```bash
git add backend/app/api/collaboration.py backend/tests/test_comments_api.py PROGRESS.md
git commit -m "feat(backend): list comments and tasks for a document — 문서 코멘트·작업 목록 조회"
```

---

### Task 4: 작업 수동 완료(resolve) + 연결 코멘트 resolve

**Files:**
- Modify: `backend/app/api/collaboration.py` (resolve 엔드포인트 추가)
- Test: `backend/tests/test_tasks_api.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `backend/tests/test_tasks_api.py`:
```python
"""작업 resolve / 메시지 API 테스트."""

from fastapi.testclient import TestClient


def _doc_with_comment(client: TestClient) -> dict:
    """문서 1건 + 첫 블록에 코멘트 1건(→작업 자동 파생)을 만들고 결과를 반환."""
    doc = client.post("/documents").json()
    block_id = doc["blocks"][0]["id"]
    created = client.post(
        f"/documents/{doc['id']}/comments",
        headers={"X-Role": "reviewer"},
        json={"block_id": block_id, "body": "보강 필요"},
    ).json()
    return {"doc": doc, "comment": created["comment"], "task": created["task"]}


def test_resolve_task_also_resolves_linked_comment(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    doc_id = ctx["doc"]["id"]
    task_id = ctx["task"]["id"]
    block_id = ctx["doc"]["blocks"][0]["id"]
    block_html_before = ctx["doc"]["blocks"][0]["html"]

    response = client.post(f"/tasks/{task_id}/resolve", headers={"X-Role": "drafter"})
    assert response.status_code == 200
    task = response.json()
    assert task["status"] == "resolved"
    assert task["resolved_at"] is not None
    assert task["resolved_by"] == "drafter"

    # 연결된 코멘트도 resolved
    comments = client.get(f"/documents/{doc_id}/comments").json()
    assert comments[0]["status"] == "resolved"
    assert comments[0]["resolved_at"] is not None

    # 블록 본문(HTML)은 변경되지 않음 (수동 완료는 본문 불변)
    block = client.get(f"/documents/{doc_id}").json()["blocks"][0]
    assert block["id"] == block_id
    assert block["html"] == block_html_before


def test_resolve_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/resolve").status_code == 404
```

- [ ] **Step 2: 테스트 실패 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_tasks_api.py -v` → FAIL(엔드포인트 없음).

- [ ] **Step 3: resolve 엔드포인트 구현** — `backend/app/api/collaboration.py`에 추가한다. import에 `from app.models.base import utcnow`를 보강하고 아래 라우트를 추가:
```python
@router.post("/tasks/{task_id}/resolve", response_model=TaskRead)
def resolve_task(
    task_id: int,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> TaskRead:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")

    now = utcnow()
    task.status = ResolveStatus.resolved
    task.resolved_at = now
    task.resolved_by = role
    session.add(task)

    # 연결된 코멘트도 함께 resolve (Block 본문은 건드리지 않음).
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            comment.status = ResolveStatus.resolved
            comment.resolved_at = now
            session.add(comment)

    session.commit()
    session.refresh(task)
    return TaskRead.model_validate(task, from_attributes=True)
```
> `ResolveStatus`를 import에 추가해야 한다: `from app.models import Anchor, Block, Comment, Document, ResolveStatus, Role, Task`.

- [ ] **Step 4: 테스트 통과 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_tasks_api.py -v` → PASS. 이어 `pytest -q -W error::DeprecationWarning` 전체 PASS.

- [ ] **Step 5: 커밋**
```bash
git add backend/app/api/collaboration.py backend/tests/test_tasks_api.py PROGRESS.md
git commit -m "feat(backend): manual task resolve cascades to linked comment — 작업 수동 완료 시 연결 코멘트 resolve"
```

---

### Task 5: 작업별 챗 메시지 저장/조회

**Files:**
- Modify: `backend/app/api/collaboration.py` (메시지 엔드포인트 2개 추가)
- Modify: `backend/tests/test_tasks_api.py` (메시지 테스트 추가)

- [ ] **Step 1: 실패하는 테스트 추가** — `backend/tests/test_tasks_api.py` 끝에 추가:
```python
def test_post_and_list_chat_messages(client: TestClient) -> None:
    ctx = _doc_with_comment(client)
    task_id = ctx["task"]["id"]

    posted = client.post(f"/tasks/{task_id}/messages", json={"content": "이 코멘트 반영해줘"})
    assert posted.status_code == 201
    msg = posted.json()
    assert msg["role"] == "user"  # Phase 2는 user 메시지만 (assistant는 Phase 3)
    assert msg["content"] == "이 코멘트 반영해줘"

    listed = client.get(f"/tasks/{task_id}/messages")
    assert listed.status_code == 200
    assert [m["content"] for m in listed.json()] == ["이 코멘트 반영해줘"]


def test_post_message_missing_task_404(client: TestClient) -> None:
    assert client.post("/tasks/9999/messages", json={"content": "x"}).status_code == 404


def test_list_messages_missing_task_404(client: TestClient) -> None:
    assert client.get("/tasks/9999/messages").status_code == 404
```

- [ ] **Step 2: 테스트 실패 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_tasks_api.py -k "message" -v` → FAIL.

- [ ] **Step 3: 메시지 엔드포인트 구현** — `backend/app/api/collaboration.py`에 추가한다. import 보강:
  - `from app.api.collaboration_schemas import (..., ChatMessageCreate, ChatMessageRead)`
  - `from app.models import (..., ChatMessage, ChatRole, ...)`

라우트 추가:
```python
def _get_task_or_404(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")
    return task


@router.post(
    "/tasks/{task_id}/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=ChatMessageRead,
)
def create_message(
    task_id: int,
    payload: ChatMessageCreate,
    session: Session = Depends(get_session),
) -> ChatMessageRead:
    _get_task_or_404(session, task_id)
    # Phase 2는 사용자 메시지만 저장한다(assistant 응답·Suggestion 생성은 Phase 3).
    message = ChatMessage(task_id=task_id, role=ChatRole.user, content=payload.content)
    session.add(message)
    session.commit()
    session.refresh(message)
    return ChatMessageRead.model_validate(message, from_attributes=True)


@router.get("/tasks/{task_id}/messages", response_model=list[ChatMessageRead])
def list_messages(
    task_id: int,
    session: Session = Depends(get_session),
) -> list[ChatMessageRead]:
    _get_task_or_404(session, task_id)
    messages = session.scalars(
        select(ChatMessage).where(ChatMessage.task_id == task_id).order_by(ChatMessage.id)
    ).all()
    return [ChatMessageRead.model_validate(m, from_attributes=True) for m in messages]
```

- [ ] **Step 4: 테스트 통과 확인**
Run: `cd backend && . .venv/bin/activate && pytest tests/test_tasks_api.py -v` → PASS. 이어 전체 `pytest -q -W error::DeprecationWarning` PASS, `ruff check .` + `ruff format --check .` clean (안 맞으면 `ruff format <파일>` 후 재확인).

- [ ] **Step 5: 커밋**
```bash
git add backend/app/api/collaboration.py backend/tests/test_tasks_api.py PROGRESS.md
git commit -m "feat(backend): add per-task chat message store/list — 작업별 챗 메시지 저장·조회"
```

---

## Self-Review

**Spec/Design 커버리지 (Phase 2 범위):**
- Comment 생성 → Anchor + Task 자동 파생(단일 트랜잭션) → Task 2 `create_comment`. ✓
- 작업 목록 조회 → Task 3 `list_tasks`. ✓
- 수동 완료: Task resolve + 연결 Comment resolve + Block 불변 → Task 4 `resolve_task` (+테스트가 HTML 불변 단언). ✓
- ChatMessage 저장/조회(user만) → Task 5. ✓
- 역할: X-Role 헤더 저장(강제 X), 잘못된 값 422, 기본 drafter → Task 2 `get_role` + 테스트. ✓
- 신규 엔티티 4개 + enum 3개 → Task 1. ✓
- **이월 결정 반영:** utcnow 공용화(중복 제거), `_get_doc_or_404` → 공용 `get_document_or_404`(중복 제거), flush+단일 commit(원자성). 마이그레이션/cascade는 의도적 보류(문서화됨).
- **후속(Phase 3+):** assistant 메시지·Suggestion·diff(P3), 워크플로우 전이·역할 강제·docx(P4), 프론트(P5).

**Placeholder 스캔:** TBD/TODO 없음. 모든 코드 스텝에 실제 코드·명령·기대 결과 포함.

**타입/시그니처 일관성:** `utcnow()`(base) 단일 출처, `get_document_or_404(document_id, session)` 시그니처가 documents.py·collaboration.py에서 동일, `ResolveStatus`/`Role`/`ChatRole` enum 값이 모델·스키마·테스트에서 일치(`open`/`resolved`, `drafter`/`reviewer`/`approver`, `user`/`assistant`), FK 테이블명(`document`/`block`/`anchor`/`comment`/`task`) 정확. 조회는 전부 `session.scalars(select(...))`(금지 토큰 회피).
```
