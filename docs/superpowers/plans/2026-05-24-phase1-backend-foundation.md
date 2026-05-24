# Phase 1: Backend Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** FastAPI 백엔드 골격을 세우고, 품의문서(Document) + 머리말 필드 + 본문 블록을 SQLite에 저장/조회/수정하며 블록 HTML을 저장 직전 새니타이즈하는, pytest로 검증 가능한 토대를 만든다.

**Architecture:** monorepo `backend/`에 FastAPI + SQLModel(SQLite). 모듈은 단일 책임으로 분리: `config`(설정), `db`(엔진/세션), `models`(엔티티+템플릿 상수), `html`(새니타이즈), `api`(라우터). HTML 허용 태그 집합은 sanitize·(후속)diff·docx가 공유하는 단일 기준.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, SQLite, nh3, pydantic-settings, pytest, httpx, Docker.

---

## 전체 단계 로드맵 (이 계획은 Phase 1만 상세)

스펙(`docs/spec.md`)이 "각 단계 끝마다 합의 후 진행"을 요구하므로 단계별로 계획을 쓴다. 각 단계는 독립적으로 테스트 가능한 산출물을 낸다.

- **Phase 1 (이 문서): 백엔드 토대** — 스캐폴드, Document/HeaderField/Block 모델, 영속화, HTML 새니타이즈, 문서 CRUD API.
- **Phase 2: 협업** — Comment 생성 시 Anchor+Task 자동 파생, 작업 목록, **수동 Task resolve(+연결 Comment resolve)**, ChatMessage.
- **Phase 3: AI diff** — `LlmProvider` Protocol + 결정론적 `MockProvider`, `build_diff_html`(단어 단위 `<ins>`/`<del>`, 백엔드 계산), Suggestion 생성/수락(Block 갱신 + Task·Comment resolve), **정책 B**(수락 시 동일 블록 타 pending → `stale`).
- **Phase 4: 워크플로우 + 출력** — 역할×단계 상태머신(`X-Role` 강제), WorkflowEvent 기록, reject 사유 필수, approved 편집 잠금, `.docx` export(approved 가드).
- **Phase 5: 프론트** — Next.js 단일 화면(TipTap 편집기, 역할 토글, 작업 목록, 작업별 AI 챗), docker-compose에 frontend 서비스 추가.

> **Phase 1 비범위(후속 단계에서 처리):** 역할 권한 강제(Phase 4), Comment/Task/Suggestion/Workflow 엔티티(Phase 2~4), 프론트(Phase 5). Phase 1의 문서 편집 API는 아직 역할 게이팅을 하지 않는다(의도적, Phase 4에서 추가).

---

## File Structure (Phase 1)

```
backend/
  app/
    __init__.py
    main.py              # FastAPI app, lifespan(create tables), /health, router include
    config.py            # Settings (pydantic-settings)
    db.py                # engine, get_session, create_db_and_tables
    models/
      __init__.py        # re-export 엔티티/enum/템플릿 상수
      enums.py           # Stage, DocStatus, Section
      document.py        # Document, HeaderField, Block
      template.py        # DEFAULT_HEADER_FIELDS, DEFAULT_SECTIONS
    html/
      __init__.py
      sanitize.py        # ALLOWED_TAGS, sanitize_html()
    api/
      __init__.py
      schemas.py         # 요청/응답 Pydantic 스키마
      documents.py       # 문서 라우터
  tests/
    __init__.py
    conftest.py          # session(in-memory) + client(override) fixture
    test_health.py
    test_models.py
    test_sanitize.py
    test_documents_api.py
  requirements.txt
  requirements-dev.txt
  pyproject.toml         # pytest pythonpath, ruff
  Dockerfile
  .dockerignore
  .env.example
docker-compose.yml
```

> **네이밍 주의:** 스펙의 머리말 "Field" 엔티티는 코드에서 **`HeaderField`** 로 명명한다 — `sqlmodel.Field`(컬럼 정의자)와의 이름 충돌을 피하기 위함. 테이블명은 `headerfield`.

---

### Task 1: 백엔드 스캐폴드 + /health

**Files:**
- Create: `backend/app/__init__.py` (빈 파일)
- Create: `backend/app/main.py`
- Create: `backend/requirements.txt`
- Create: `backend/requirements-dev.txt`
- Create: `backend/pyproject.toml`
- Create: `backend/tests/__init__.py` (빈 파일)
- Create: `backend/tests/conftest.py`
- Test: `backend/tests/test_health.py`

- [ ] **Step 1: 의존성 파일 작성**

`backend/requirements.txt`:
```
fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlmodel==0.0.22
nh3==0.2.20
pydantic-settings==2.7.1
```

`backend/requirements-dev.txt`:
```
-r requirements.txt
pytest==8.3.4
httpx==0.28.1
ruff==0.8.4
```

> 버전은 설치 시점에 호환 안 되면 설치 오류 메시지를 보고 가장 가까운 안정 버전으로 조정한다.

- [ ] **Step 2: pytest 설정 작성**

`backend/pyproject.toml`:
```toml
[tool.pytest.ini_options]
pythonpath = ["."]

[tool.ruff]
line-length = 100
target-version = "py312"
```

- [ ] **Step 3: 의존성 설치**

Run (backend 디렉터리에서):
```bash
cd backend && python -m venv .venv && . .venv/bin/activate && uv pip install -r requirements-dev.txt
```
Expected: 설치 성공. `uv` 없으면 `pip install -r requirements-dev.txt`.

- [ ] **Step 4: conftest 작성 (client fixture)**

`backend/tests/conftest.py`:
```python
"""테스트 공용 fixture — FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(name="client")
def client_fixture() -> TestClient:
    return TestClient(app)
```

- [ ] **Step 5: 실패하는 테스트 작성**

`backend/tests/test_health.py`:
```python
def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 6: 테스트 실패 확인**

Run: `cd backend && pytest tests/test_health.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.main'` (아직 main 없음).

- [ ] **Step 7: 최소 구현**

`backend/app/__init__.py`: (빈 파일)

`backend/app/main.py`:
```python
"""FastAPI 앱 진입점."""

from fastapi import FastAPI

app = FastAPI(title="review_system")


@app.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "ok"}
```

`backend/tests/__init__.py`: (빈 파일)

- [ ] **Step 8: 테스트 통과 확인**

Run: `cd backend && pytest tests/test_health.py -v`
Expected: PASS.

- [ ] **Step 9: 커밋**

`PROGRESS.md`에 한 줄 추가 후:
```bash
git add backend/app backend/tests backend/requirements.txt backend/requirements-dev.txt backend/pyproject.toml PROGRESS.md
git commit -m "feat(backend): scaffold FastAPI app with health endpoint — 백엔드 스캐폴드 및 헬스 엔드포인트"
```

---

### Task 2: 설정 + DB 토대

**Files:**
- Create: `backend/app/config.py`
- Create: `backend/app/db.py`
- Create: `backend/.env.example`
- Modify: `backend/app/main.py` (lifespan에서 테이블 생성)
- Test: `backend/tests/test_db.py`

- [ ] **Step 1: 실패하는 테스트 작성**

`backend/tests/test_db.py`:
```python
from sqlmodel import Session

from app.db import get_session


def test_get_session_yields_session():
    gen = get_session()
    session = next(gen)
    assert isinstance(session, Session)
    gen.close()
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd backend && pytest tests/test_db.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.db'`.

- [ ] **Step 3: Settings 구현**

`backend/app/config.py`:
```python
"""환경 변수 기반 앱 설정."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/review_system.db"
    llm_provider: str = "mock"  # mock | anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5"
    anthropic_base_url: str = ""


settings = Settings()
```

- [ ] **Step 4: DB 엔진/세션 구현**

`backend/app/db.py`:
```python
"""SQLite 엔진과 세션 제공."""

from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

# SQLite + 멀티스레드(FastAPI) 호환을 위해 check_same_thread 비활성화.
_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)
engine = create_engine(settings.database_url, connect_args=_connect_args)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

> SQLite 파일 경로(`./data/...`)의 디렉터리는 docker volume 또는 로컬에서 미리 존재해야 한다. Task 6에서 docker volume으로 처리.

- [ ] **Step 5: .env.example 작성**

`backend/.env.example`:
```
# DB (SQLite 파일 경로)
DATABASE_URL=sqlite:///./data/review_system.db

# LLM provider: mock | anthropic
LLM_PROVIDER=mock
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-haiku-4-5
ANTHROPIC_BASE_URL=
```

- [ ] **Step 6: main.py에 lifespan 추가**

`backend/app/main.py` 전체를 아래로 교체:
```python
"""FastAPI 앱 진입점."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="review_system", lifespan=lifespan)


@app.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 7: 테스트 통과 확인**

Run: `cd backend && pytest tests/test_db.py tests/test_health.py -v`
Expected: PASS (2 passed). `test_health`는 `TestClient(app)`를 context manager 없이 쓰므로 lifespan startup이 실행되지 않아 실제 DB 파일을 만들지 않는다.

- [ ] **Step 8: 커밋**

```bash
git add backend/app/config.py backend/app/db.py backend/app/main.py backend/.env.example backend/tests/test_db.py PROGRESS.md
git commit -m "feat(backend): add settings and SQLite session foundation — 설정·SQLite 세션 토대"
```

---

### Task 3: 도메인 enum + Document/HeaderField/Block 모델 + 템플릿 상수

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/enums.py`
- Create: `backend/app/models/document.py`
- Create: `backend/app/models/template.py`
- Modify: `backend/tests/conftest.py` (in-memory `session` fixture 추가)
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: enum 구현**

`backend/app/models/enums.py`:
```python
"""문서 워크플로우/구조 enum."""

import enum


class Stage(str, enum.Enum):
    draft = "draft"
    review = "review"
    approved = "approved"


class DocStatus(str, enum.Enum):
    normal = "normal"
    rejected = "rejected"


class Section(str, enum.Enum):
    purpose = "purpose"            # 목적
    reason = "reason"              # 사유
    details = "details"           # 세부내용
    budget = "budget"             # 예산
    expected_effect = "expected_effect"  # 기대효과
    attachment = "attachment"     # 첨부
```

- [ ] **Step 2: 모델 구현**

`backend/app/models/document.py`:
```python
"""품의문서 핵심 엔티티: Document, HeaderField, Block."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from app.models.enums import DocStatus, Section, Stage


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    stage: Stage = Field(default=Stage.draft)
    status: DocStatus = Field(default=DocStatus.normal)
    reject_reason: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class HeaderField(SQLModel, table=True):
    """머리말 고정 필드(키-값). 스펙의 'Field' 엔티티."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    key: str
    label: str
    value: str = ""
    order: int = 0


class Block(SQLModel, table=True):
    """본문 섹션의 리치텍스트 블록(허용 태그 제한 HTML 저장)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    section: Section
    html: str = ""
    order: int = 0
```

- [ ] **Step 3: 템플릿 상수 구현**

`backend/app/models/template.py`:
```python
"""품의서 템플릿 1종: 머리말 7필드 + 본문 6섹션."""

from app.models.enums import Section

# (key, label) — 한국 품의서 관례 기준 7개.
DEFAULT_HEADER_FIELDS: list[tuple[str, str]] = [
    ("doc_number", "문서번호"),
    ("draft_date", "기안일"),
    ("drafter", "기안자"),
    ("department", "부서"),
    ("title", "제목"),
    ("effective_date", "시행일"),
    ("amount", "금액"),
]

# 본문 섹션 6개(순서 고정).
DEFAULT_SECTIONS: list[Section] = [
    Section.purpose,
    Section.reason,
    Section.details,
    Section.budget,
    Section.expected_effect,
    Section.attachment,
]
```

- [ ] **Step 4: models 패키지 re-export**

`backend/app/models/__init__.py`:
```python
"""모델 패키지 — 엔티티/enum/템플릿 상수 re-export."""

from app.models.document import Block, Document, HeaderField
from app.models.enums import DocStatus, Section, Stage
from app.models.template import DEFAULT_HEADER_FIELDS, DEFAULT_SECTIONS

__all__ = [
    "Block",
    "Document",
    "HeaderField",
    "DocStatus",
    "Section",
    "Stage",
    "DEFAULT_HEADER_FIELDS",
    "DEFAULT_SECTIONS",
]
```

- [ ] **Step 5: conftest에 in-memory session fixture 추가**

`backend/tests/conftest.py` 전체를 아래로 교체:
```python
"""테스트 공용 fixture — in-memory DB 세션 + override된 TestClient."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.db import get_session
from app.main import app


@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session) -> TestClient:
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()
```

> `import app.models`가 한 번은 실행돼야 `SQLModel.metadata`에 테이블이 등록된다. conftest는 `app.main`을 import하고, Task 5에서 main이 라우터→모델을 import하므로 등록된다. Task 3 시점에는 `test_models.py`가 직접 모델을 import하므로 문제없다.

- [ ] **Step 6: 실패하는 테스트 작성**

`backend/tests/test_models.py`:
```python
from app.models import Block, Document, HeaderField, Section, Stage


def test_document_persists_with_fields_and_blocks(session):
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

    fields = session.query(HeaderField).filter_by(document_id=doc.id).all()
    blocks = session.query(Block).filter_by(document_id=doc.id).all()
    assert [f.value for f in fields] == ["구매 품의"]
    assert blocks[0].section == Section.purpose
    assert blocks[0].html == "<p>목적</p>"
```

- [ ] **Step 7: 테스트 통과 확인**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 8: 커밋**

```bash
git add backend/app/models backend/tests/conftest.py backend/tests/test_models.py PROGRESS.md
git commit -m "feat(backend): add document data model and template constants — 문서 데이터 모델·템플릿 상수"
```

---

### Task 4: HTML 새니타이즈 모듈

**Files:**
- Create: `backend/app/html/__init__.py` (빈 파일)
- Create: `backend/app/html/sanitize.py`
- Test: `backend/tests/test_sanitize.py`

- [ ] **Step 1: 실패하는 테스트 작성**

`backend/tests/test_sanitize.py`:
```python
from app.html.sanitize import sanitize_html


def test_keeps_allowed_tags():
    html = "<p>Hello <strong>world</strong> and <em>more</em></p>"
    assert sanitize_html(html) == html


def test_keeps_lists():
    html = "<ul><li>a</li><li>b</li></ul>"
    assert sanitize_html(html) == html


def test_strips_script_and_content():
    result = sanitize_html("<p>ok</p><script>alert(1)</script>")
    assert "<p>ok</p>" in result
    assert "script" not in result
    assert "alert" not in result


def test_strips_disallowed_attributes():
    result = sanitize_html('<p style="color:red" onclick="x()">hi</p>')
    assert "style" not in result
    assert "onclick" not in result
    assert "hi" in result


def test_strips_disallowed_tag_but_keeps_text():
    result = sanitize_html("<div><span>text</span></div>")
    assert "div" not in result
    assert "span" not in result
    assert "text" in result
```

- [ ] **Step 2: 테스트 실패 확인**

Run: `cd backend && pytest tests/test_sanitize.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.html'`.

- [ ] **Step 3: 새니타이즈 구현**

`backend/app/html/__init__.py`: (빈 파일)

`backend/app/html/sanitize.py`:
```python
"""저장·diff·docx가 공유하는 허용 태그 기준으로 블록 HTML을 새니타이즈."""

import nh3

# 편집기·새니타이즈·docx 매핑이 공유하는 단일 허용 태그 집합.
ALLOWED_TAGS: set[str] = {"p", "strong", "em", "ul", "ol", "li", "br"}


def sanitize_html(html: str) -> str:
    """허용 태그만 남기고 속성/스크립트를 제거한 HTML을 반환."""
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes={},  # 어떤 태그에도 속성 미허용
    )
```

- [ ] **Step 4: 테스트 통과 확인**

Run: `cd backend && pytest tests/test_sanitize.py -v`
Expected: PASS (5 passed).

> 만약 `test_keeps_allowed_tags`가 nh3의 태그 자동정렬/닫힘 차이로 실패하면, 출력을 보고 기대 문자열을 nh3 정규화 결과에 맞춘다(예: 자기닫힘 `<br>` → `<br />`). 동작(허용 태그 보존, 비허용 제거)은 그대로다.

- [ ] **Step 5: 커밋**

```bash
git add backend/app/html backend/tests/test_sanitize.py PROGRESS.md
git commit -m "feat(backend): add HTML sanitizer with shared allowlist — 공유 허용목록 HTML 새니타이저"
```

---

### Task 5: 문서 CRUD API

생성 시 템플릿(7 머리말 + 6 섹션)을 시드하고, 조회/필드수정/블록수정을 제공한다. 블록 HTML은 저장 직전 새니타이즈한다.

**Files:**
- Create: `backend/app/api/__init__.py` (빈 파일)
- Create: `backend/app/api/schemas.py`
- Create: `backend/app/api/documents.py`
- Modify: `backend/app/main.py` (라우터 include)
- Test: `backend/tests/test_documents_api.py`

- [ ] **Step 1: 응답/요청 스키마 작성**

`backend/app/api/schemas.py`:
```python
"""문서 API 요청/응답 스키마."""

from pydantic import BaseModel

from app.models.enums import DocStatus, Section, Stage


class HeaderFieldRead(BaseModel):
    id: int
    key: str
    label: str
    value: str
    order: int


class BlockRead(BaseModel):
    id: int
    section: Section
    html: str
    order: int


class DocumentRead(BaseModel):
    id: int
    stage: Stage
    status: DocStatus
    reject_reason: str | None
    fields: list[HeaderFieldRead]
    blocks: list[BlockRead]


class FieldUpdate(BaseModel):
    value: str


class BlockUpdate(BaseModel):
    html: str
```

- [ ] **Step 2: 실패하는 테스트 작성**

`backend/tests/test_documents_api.py`:
```python
def test_create_document_seeds_template(client):
    response = client.post("/documents")
    assert response.status_code == 201
    body = response.json()
    assert body["stage"] == "draft"
    assert body["status"] == "normal"
    assert len(body["fields"]) == 7
    assert len(body["blocks"]) == 6
    assert {f["key"] for f in body["fields"]} >= {"title", "amount"}
    assert [b["section"] for b in body["blocks"]][0] == "purpose"


def test_get_document(client):
    doc_id = client.post("/documents").json()["id"]
    response = client.get(f"/documents/{doc_id}")
    assert response.status_code == 200
    assert response.json()["id"] == doc_id


def test_get_missing_document_404(client):
    assert client.get("/documents/9999").status_code == 404


def test_update_field_value(client):
    body = client.post("/documents").json()
    doc_id = body["id"]
    field_id = body["fields"][0]["id"]

    response = client.patch(
        f"/documents/{doc_id}/fields/{field_id}", json={"value": "신규 장비 구매"}
    )
    assert response.status_code == 200
    assert response.json()["value"] == "신규 장비 구매"


def test_update_block_sanitizes_html(client):
    body = client.post("/documents").json()
    doc_id = body["id"]
    block_id = body["blocks"][0]["id"]

    response = client.put(
        f"/documents/{doc_id}/blocks/{block_id}",
        json={"html": '<p onclick="x()">목적<script>bad()</script></p>'},
    )
    assert response.status_code == 200
    html = response.json()["html"]
    assert "onclick" not in html
    assert "script" not in html
    assert "목적" in html
```

- [ ] **Step 3: 테스트 실패 확인**

Run: `cd backend && pytest tests/test_documents_api.py -v`
Expected: FAIL — 라우터 미존재로 404 또는 import 에러.

- [ ] **Step 4: 라우터 구현**

`backend/app/api/__init__.py`: (빈 파일)

`backend/app/api/documents.py`:
```python
"""품의문서 생성/조회/수정 라우터."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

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
    fields = (
        session.query(HeaderField)
        .filter_by(document_id=doc.id)
        .order_by(HeaderField.order)
        .all()
    )
    blocks = (
        session.query(Block).filter_by(document_id=doc.id).order_by(Block.order).all()
    )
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
    session.add(field)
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

    doc = session.get(Document, document_id)
    doc.updated_at = datetime.now(timezone.utc)
    session.add(block)
    session.add(doc)
    session.commit()
    session.refresh(block)
    return BlockRead.model_validate(block, from_attributes=True)
```

> 조회는 `session.query(Model).filter_by(...).order_by(...).all()` 스타일을 쓴다(테스트와 일관). SQLModel `Session`은 SQLAlchemy `Session`을 상속하므로 동작한다.

- [ ] **Step 5: main.py에 라우터 등록**

`backend/app/main.py` 전체를 아래로 교체:
```python
"""FastAPI 앱 진입점."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.db import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="review_system", lifespan=lifespan)
app.include_router(documents_router)


@app.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 6: 테스트 통과 확인**

Run: `cd backend && pytest -v`
Expected: 전체 PASS (health, db, models, sanitize, documents).

- [ ] **Step 7: 커밋**

```bash
git add backend/app/api backend/app/main.py backend/tests/test_documents_api.py PROGRESS.md
git commit -m "feat(backend): add document CRUD API with template seeding — 문서 CRUD API·템플릿 시드"
```

---

### Task 6: Docker 구성 (실행 토대)

**Files:**
- Create: `backend/Dockerfile`
- Create: `backend/.dockerignore`
- Create: `docker-compose.yml` (루트)

- [ ] **Step 1: Dockerfile 작성**

`backend/Dockerfile`:
```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt

COPY app ./app

RUN useradd -m appuser && mkdir -p /app/data && chown -R appuser /app/data
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: .dockerignore 작성**

`backend/.dockerignore`:
```
.venv/
__pycache__/
*.pyc
tests/
data/
.env
.pytest_cache/
.ruff_cache/
```

- [ ] **Step 3: docker-compose 작성**

`docker-compose.yml` (루트):
```yaml
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: sqlite:////app/data/review_system.db
      LLM_PROVIDER: mock
    volumes:
      - ./backend/data:/app/data
```

> `sqlite:////app/data/...`(슬래시 4개)는 절대경로. volume으로 데이터가 재시작 후에도 유지된다. frontend 서비스는 Phase 5에서 추가.

- [ ] **Step 4: 빌드 + 기동 검증**

Run:
```bash
DOCKER_BUILDKIT=1 docker compose build backend
docker compose up -d backend
curl -s localhost:8000/health
```
Expected: `{"status":"ok"}`. 이어서 `curl -s -X POST localhost:8000/documents` 로 문서 생성(201) 확인.

- [ ] **Step 5: 정리 + 커밋**

```bash
docker compose down
git add backend/Dockerfile backend/.dockerignore docker-compose.yml PROGRESS.md
git commit -m "chore(backend): add Docker build and compose for local run — 로컬 실행용 Docker·compose"
```

---

## Self-Review

**Spec/Design 커버리지 (Phase 1 범위 한정):**
- 품의서 템플릿 1종(머리말 7 + 본문 6) → Task 3 상수 + Task 5 시드. ✓
- 본문 HTML 허용 태그 제한 + 저장 직전 새니타이즈 → Task 4 + Task 5 `update_block`. ✓
- 허용 태그 집합을 단일 기준으로 공유 → `ALLOWED_TAGS` (Task 4). diff/docx는 후속 단계에서 같은 집합 참조. ✓
- 임베디드 파일 DB(SQLite) → Task 2 + Task 6 volume. ✓
- stage/status 분리 모델 → Task 3 enum/모델. ✓ (전이 강제는 Phase 4)
- 로컬 한 번에 기동 → Task 6 docker-compose. ✓
- **후속 단계로 미룬 항목(의도적):** 역할 X-Role 강제(P4), Comment/Anchor/Task/ChatMessage/Suggestion/WorkflowEvent(P2~4), diff·LLM(P3), docx(P4), 프론트(P5).

**Placeholder 스캔:** TBD/TODO 없음. 모든 코드 스텝에 실제 코드·명령·기대 출력 포함. nh3 정규화 차이 대처는 명령 결과 기반으로 명시.

**타입/시그니처 일관성:** `sanitize_html(str)->str`, `get_session()` generator, `Document/HeaderField/Block` 필드명, `DocumentRead/BlockRead/HeaderFieldRead` 스키마명이 Task 3·4·5 전반 일치. `HeaderField`(코드) ↔ "Field"(스펙) 매핑 명시. 조회는 `session.query(...).filter_by(...)` 로 통일.
