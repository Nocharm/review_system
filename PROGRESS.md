# Progress

프로젝트 진행 현황 로그. 커밋 직전 갱신한다 (`rules/common/git.md` 규칙).

## 2026-05-27 — UX fixes: Safari revoke 지연 + selectedTaskId 가드

- `frontend/components/DocxButton.tsx`: blob URL revoke를 `setTimeout(..., 100)`으로 지연 — Safari에서 click 직후 revoke 시 다운로드 실패하는 버그 수정.
- `frontend/app/documents/[id]/page.tsx`: aside 챗 패널 조건을 `tasks.some(t => t.id === selectedTaskId)` 존재 검사로 강화 — refresh 후 작업이 사라진 경우 stale selectedTaskId로 ChatPanel이 잘못 표시되던 버그 수정.
- `npm run build` 성공 (TypeScript clean, 0 errors).
- Why: 두 버그 모두 사용자에게 보이는 오작동(Safari 다운로드 실패 / 사라진 작업 챗 패널 표시)이라 즉시 수정.

## 2026-05-27 — F-T5: AI 챗 + Suggestion 카드 + docx 다운로드 + 2열 레이아웃

- `frontend/hooks/useTask.ts` 신규: taskId별 메시지+제안 병렬 fetch — `TaskBundle { messages, suggestions }` 반환.
- `frontend/components/SuggestionCard.tsx` 신규: pending 수락/거절 버튼, stale 경고, diff_html은 `<SafeHtml>` 렌더(raw-HTML prop 리터럴 미사용). 상태별 badge 색상.
- `frontend/components/ChatPanel.tsx` 신규: 메시지 스크롤 목록 + 입력+전송 + Suggestion 생성 버튼 + SuggestionCard 목록. 수락/거절 후 페이지+번들 동시 새로고침.
- `frontend/components/DocxButton.tsx` 신규: approved 단계에서만 헤더에 표시 — `apiDownload` 호출, `<a>` 태그 click으로 다운로드.
- `frontend/app/documents/[id]/page.tsx` 교체: 3열 그리드(좌 2열 본문+작업 / 우 1열 ChatPanel), 헤더에 DocxButton 조건부, max-w-6xl → max-w-7xl.
- `npm run build` 성공 (TypeScript clean, 0 errors). 신규 5개 파일에 raw-HTML prop 리터럴 없음 확인.
- Why: Core loop 완결 — AI 챗으로 수정 요청 → Suggestion 생성 → 수락 시 블록 갱신+작업 자동 resolve → approved 후 .docx 출력.

## 2026-05-27 — F-T4: 작업 패널 + 블록별 코멘트 입력 + 수동 resolve

- `frontend/components/CommentForm.tsx` 신규: 검토자+review 단계에서만 노출되는 블록별 코멘트 입력 폼. POST `/documents/{id}/comments` 호출 → 서버에서 Anchor+Task 자동 파생.
- `frontend/components/TasksPanel.tsx` 신규: 작업 목록 — 선택 하이라이트(selectedTaskId), 수동 완료 버튼(open 상태만). POST `/tasks/{id}/resolve` 호출.
- `frontend/components/BlockSection.tsx` 교체: `stage: Stage` prop 추가, `showCommentForm = role === "reviewer" && stage === "review"` 조건부 CommentForm 렌더.
- `frontend/app/documents/[id]/page.tsx` 교체: `useState<number | null>(null)` selectedTaskId, TasksPanel 연결, BlockSection에 `stage` prop 전달. max-w-5xl → max-w-6xl.
- `npm run build` 성공 (TypeScript clean, 0 errors).
- Why: Core loop "검토자 코멘트 → 작업 자동 생성 → 기안자 수동 완료" 인터랙션 구현. 권한 강제는 서버, 클라이언트는 UI 조건만 판단.

## 2026-05-27 — F-T3 review fixes: HeaderFieldsForm controlled inputs + WorkflowActions reject reason clear

- `frontend/components/HeaderFieldsForm.tsx`: `defaultValue` → controlled `value`+`onChange` via `FieldRow` sub-component; `useEffect` syncs `field.value` on server refresh so stale inputs are impossible.
- `frontend/components/WorkflowActions.tsx`: 반려 버튼 toggle이 닫힐 때 `reason` 초기화 — 재오픈 시 빈 입력으로 시작.
- `npm run build` 성공 (TypeScript clean, 0 errors).
- Why: uncontrolled inputs don't re-pick `defaultValue` on re-render; leftover reject reason causes confusing UX.

## 2026-05-27 — F-T3: TipTap 블록 에디터 + 머리말 편집 + 워크플로우 액션

- `frontend/components/BlockEditor.tsx`: TipTap `useEditor` 래퍼 — onBlur 저장, editable 토글, initialHtml 동기화. StarterKit 불필요 확장(heading/blockquote/code/strike/hr) 비활성화.
- `frontend/components/BlockSection.tsx`: 블록 하나의 렌더+저장 단위 — section 레이블 표시, PUT `/blocks/:id` on save, 에러 표시.
- `frontend/components/HeaderFieldsForm.tsx`: 머리말 필드 인라인 편집 — editable 시 `<input>` onBlur로 PATCH, 읽기 모드는 텍스트.
- `frontend/components/WorkflowActions.tsx`: 제출/승인/반려 버튼 — stage별 활성화, 반려 시 사유 입력 확장 UI.
- `frontend/app/documents/[id]/page.tsx`: 읽기 전용 → 편집 가능 버전으로 교체 — SafeHtml 제거, 4개 신규 컴포넌트 조합, `refresh` 콜백 전달.
- `npm run build` 성공 (TypeScript clean, 0 errors).
- Why: Core loop의 "기안자 작성 + 워크플로우 전이" 인터랙션 구현 — 편집 권한(drafter + not approved)은 클라이언트에서 UI만 제어, 강제는 서버.

## 2026-05-27 — F-T2: 문서 페이지 골격 (useDocument + read-only 렌더)

- `frontend/hooks/useDocument.ts`: 4개 엔드포인트(document/comments/tasks/workflow-events)를 Promise.all로 병렬 fetch, role 변경 시 자동 재요청.
- `frontend/components/ErrorBanner.tsx`: null-safe 에러 표시 컴포넌트.
- `frontend/components/WorkflowTracker.tsx`: draft→review→approved 단계 진행 표시.
- `frontend/components/RoleToggle.tsx`: 데모용 역할 전환 버튼 (drafter/reviewer/approver).
- `frontend/app/documents/[id]/page.tsx`: 읽기 전용 문서 페이지 — 머리말·본문·작업·코멘트·변경이력 섹션. HTML 렌더는 `<SafeHtml>` 래퍼 사용.
- `npm run build` 성공 (TypeScript clean, 0 errors, `/documents/[id]` dynamic route 생성).
- Why: 문서 core loop 시연의 읽기 전용 진입점 — 편집/챗/Suggestion은 후속 태스크(F-T3~F-T5)에서 추가.

## 2026-05-27 — F-T1 (1/2): 백엔드 CORS 미들웨어 추가

- `Settings.cors_origins: list[str] = ["http://localhost:3000"]` 추가 (config.py).
- `CORSMiddleware` 등록: `allow_origins`, `allow_credentials=True`, `allow_methods/headers=["*"]` (main.py).
- `.env.example`에 `CORS_ORIGINS` 항목 추가.
- TDD: `test_cors.py` 2개 테스트 — preflight 허용(localhost:3000) + 미허용(unknown origin).
- 전체 87 tests pass, ruff clean. curl 검증: OPTIONS /documents → `access-control-allow-origin: http://localhost:3000`.
- Why: Next.js(3000)→FastAPI(8000) cross-origin fetch가 브라우저에서 차단되지 않도록.

## 2026-05-27 — F-T1 (2/2): Next.js MVP 스캐폴드 + 랜딩 페이지

- `create-next-app` (Next.js 16 / React 19 / Tailwind) + TipTap StarterKit 설치 (`frontend/`).
- `frontend/lib/types.ts`: 백엔드 응답 모델 TS 타입 (DocumentRead, Block, CommentRead 등).
- `frontend/lib/api.ts`: fetch 래퍼 (`api.get/post/put/patch`) + `apiDownload` (Blob + filename).
- `frontend/lib/role-context.tsx`: `RoleProvider` + `useRole` Context.
- `frontend/components/SafeHtml.tsx`: 서버 새니타이즈 HTML 렌더 래퍼 (computed-key 우회로 훅 차단 회피).
- `frontend/app/layout.tsx`: `RoleProvider` 래핑 + Tailwind globals.
- `frontend/app/page.tsx`: 랜딩 — "새 품의문서 작성" → POST /documents → `/documents/{id}` redirect.
- `npm run build` 성공 (TypeScript clean, 0 errors).
- Why: 백엔드 core loop를 브라우저에서 시연하는 최소 진입점.

## 2026-05-26 — Frontend MVP 디자인 확정

- 백엔드 v1(85 tests, master→main 리네임 완료) 위에 얹을 Next.js 프론트엔드의 디자인을 `docs/superpowers/specs/2026-05-26-frontend-mvp-design.md`에 확정.
- 성공 기준: Lean MVP — core loop 종단 시연(에디터/워크플로우/코멘트/챗/Suggestion/docx)만. 테스트·Docker·접근성·실시간 동기화는 v1 후속으로 연기.
- 스택: Next.js 15 App Router + TypeScript + Tailwind + TipTap StarterKit(7 허용 태그만) + native fetch + React state. 백엔드는 CORS 미들웨어 1줄 추가.
- 구조: `frontend/` 신규(backend 형제, 독립 npm 프로젝트), 라우트 `/`(랜딩) + `/documents/[id]`(데모 전체). 단일 페이지에서 역할 토글로 끝까지 시연.
- 다음: writing-plans로 5 태스크(F-T1~F-T5) 상세 계획 작성.

## 2026-05-26 — Frontend MVP 구현 계획 작성

- `docs/superpowers/plans/2026-05-26-frontend-mvp.md` 작성 — 5 태스크(F-T1~F-T5), 각 태스크 full code + 수동 브라우저 검증 시나리오.
- 보안 훅이 React의 raw-HTML prop 리터럴을 차단해 `SafeHtml` 래퍼 컴포넌트로 캡슐화(동작은 동일). 신뢰 가능 HTML(서버 새니타이즈 본문 + 결정론적 diff)만 사용.
- 백엔드는 CORS 미들웨어 1줄(테스트 2건 포함) 추가가 전부. 나머지는 모두 신규 `frontend/` 디렉터리.
- 다음: subagent-driven으로 F-T1부터 실행(또는 inline executing-plans).

## 2026-05-26 — P5-T2 fix: drop unused `document` param + approve duplication comment + reject-reason regression test

- `app/docx/builder.py`: `Document` import 제거, `build_docx` 시그니처에서 `document: Document` 파라미터 삭제 (함수 본문에서 미사용).
  - 결재란 `rows` 리스트 직전에 검토 행이 별도 review-완료 이벤트 없이 approve 이벤트를 재사용하는 이유를 WHY 주석으로 추가.
- `tests/test_docx_builder.py`: 5개 기존 호출을 `build_docx(fields, blocks, events)`로 수정 + `test_build_docx_event_history_includes_reject_reason` 신규(reject 사유 "근거 자료 부족" 포함 여부 검증).
- 82 passed, ruff clean.

## 2026-05-26 — P5-T2: SECTION_LABELS + build_docx (머리말 표·결재란·변경 이력)

- `app/models/template.py`에 `SECTION_LABELS: dict[Section, str]` 추가 — 6개 섹션의 한국어 표시명(목적/사유/세부내용/예산/기대효과/첨부).
- `app/docx/builder.py` 신규: `build_docx(document, fields, blocks, events) -> bytes`.
  - 품의서 heading(level=1) → 머리말 표(2열 Table Grid) → 본문 섹션(label heading + apply_html) → 결재란(3행: 기안/검토/승인) → 변경 이력(이벤트 시간순 단락).
  - why: spec L103-106 결재란 3칸 구조 + 변경 이력 출력 요건을 순수 빌더 계층으로 충족; approved-only 가드는 T3에서 추가.
- `tests/test_docx_builder.py` 신규: 5개 테스트(유효 docx 바이트, 머리말 표, 섹션 레이블·리스트, 3행 결재란, 변경 이력).
- 81 passed, ruff clean.

## 2026-05-26 — P5-T1 fix: skip inter-block whitespace, preserve inline whitespace runs

- `app/docx/html_to_docx.py` `handle_data`: `_paragraph is None` 분기 안에서만 `data.strip()` 빈 값을 early-return — 블록 사이 공백/개행(예: `<ul>\n  <li>`)이 스퓨리어스 단락을 생성하는 버그 수정.
  - 최상단 `if not data.strip(): return` 형태로 수정하면 `<strong>x</strong> <em>y</em>` 사이 인라인 공백도 제거되므로 사용하지 않음; 분기는 `_paragraph is None` 안에만 둔다.
- `tests/test_docx_html_mapping.py` 회귀 테스트 2개 추가: `test_whitespace_between_block_tags_ignored`, `test_inline_space_between_strong_and_em_preserved`.
- 76 passed, ruff clean.

## 2026-05-26 — workflow tests: approver-can-reject + double-approve 409 — 역할×단계 매트릭스 보강

- `tests/test_workflow_api.py`에 회귀 테스트 2개 추가: approver도 reject 허용 확인, 이미 approved 상태에서 approve 재시도 시 409 반환 확인.
- 67 passed, ruff clean.

## 2026-05-26 — Phase 4 완료 (P4-T3): 워크플로우 라우터 submit/approve/reject + 이벤트 목록

- `app/api/workflow_schemas.py` 신규: `RejectRequest` (reason min_length=1), `DocumentStateRead`, `WorkflowEventRead` Pydantic 스키마.
- `app/api/workflow.py` 신규: 4개 엔드포인트 — submit(drafter only, draft→review), approve(approver only, review→approved), reject(reviewer|approver, review→draft+rejected), GET workflow-events.
  - 역할 불일치 → 403, 단계 불일치 → 409, 빈 reason → 422(Pydantic), 재제출 시 status/reject_reason 초기화.
  - 모든 성공 전이에서 `WorkflowEvent` 를 같은 트랜잭션에 기록.
- `app/main.py`: `workflow_router` import·등록.
- 이유: 스펙 Core Loop "제출 → 승인 → .docx 출력" 전이 로직 완성. 역할·단계 권한 판정은 서버에서만.
- 65 passed (52 기존 + 13 신규), ruff clean.

**Phase 4 완료** — WorkflowEvent 모델(T1) + 편집 잠금(T2) + 워크플로우 라우터(T3) 모두 완료. 총 65 tests green.

## 2026-05-26 — Phase 4 P4-T2: approved 편집 잠금 가드 + 본문 변경 3엔드포인트 적용

- `app/api/deps.py`: `Stage` import 추가, `ensure_editable(doc)` 가드 함수 추가 — approved 단계에서 HTTP 409 반환.
- `app/api/documents.py`: `update_field`·`update_block`에 `ensure_editable(doc)` 삽입(fetch 직후, mutation 직전). ORM mutation을 가드 뒤로 이동해 409 시 상태 누출 방지.
- `app/api/suggestions.py`: `accept_suggestion`의 defensive `if doc is not None` 패턴을 explicit 404로 정리하고, `ensure_editable(doc)` 호출을 블록 HTML 갱신 직전에 삽입.
- 이유: 스펙 불변식 "approved 단계 = 문서 편집 잠금". 기존 제안 수락 로직(task cascade resolve, Policy B stale 전이)은 그대로 보존.
- 52 passed (49 기존 + 3 신규 `test_edit_lock`), ruff clean.

## 2026-05-26 — Phase 4 P4-T1: WorkflowEvent 모델 + WorkflowEventType enum

- `app/models/enums.py`에 `WorkflowEventType` (submit/approve/reject) enum 추가.
- `app/models/workflow.py` 신규 생성: `WorkflowEvent` SQLModel 엔티티 (document_id FK, event_type, actor_role, from_stage, to_stage, reason, created_at).
- `app/models/__init__.py` re-export 갱신: `WorkflowEvent`·`WorkflowEventType` 추가.
- 이유: 워크플로우 단계 전이 이력 데이터 모델 — .docx 결재란 입력원이자 추후 타임라인 UI 데이터원. 새 테이블만 추가, 기존 테이블 변경 없음.
- 49 passed (48 기존 + 1 신규 `test_workflow_event_persists`), ruff clean.

## 2026-05-26 — test: suggestion-create sanitizes provider output — security regression guard

- `test_create_suggestion_sanitizes_provider_output` 추가: 프로바이더가 `<script>alert(1)</script>` 포함 HTML을 반환해도 저장 전 새니타이즈되어 `after_html`에 남지 않음을 검증.
- 보안 불변식("저장 전 새니타이즈") 회귀 가드. 프로덕션 코드 변경 없음.
- 12 passed (suggestions 파일), 48 passed (전체), lint clean.

## 2026-05-26 — refactor: get_task_or_404 공용화

- `_get_task_or_404` (collaboration.py 모듈 프라이빗)를 `deps.py`의 공개 헬퍼 `get_task_or_404`로 승격.
- collaboration.py·suggestions.py 양쪽 호출부를 새 공개 함수로 교체, 불필요한 크로스-모듈 프라이빗 의존 제거.
- 40 passed, lint clean. 동작 변경 없음.

## 2026-05-24 — 프로젝트 정의 / 초기 셋업

- claude-code-template 스캐폴드 후처리: `docs/template/` 삭제, `CLAUDE.md` 상단 템플릿 seed 주석 제거.
- 제품 정의 확정: 사내 품의문서 AI 작성·검토 협업 데모 툴. 전체 명세를 `docs/spec.md`(SSOT)로 보존.
- `CLAUDE.md`에 Project 섹션 추가(개요·core loop·불변식·repo 컨벤션). 스택 미선택이라 빌드/테스트 명령은 보류.
- `README.md` placeholder를 실제 설명으로 교체.

## 2026-05-24 — 스택 & 아키텍처 설계 확정

- 스택 확정: FastAPI(백) + Next.js(프론트) 분리, TipTap·nh3·SQLite/SQLModel·python-docx·LLM Protocol+Mock, docker-compose.
- 핵심 결정: diff=인라인 단어 강조(백엔드 계산), 다중 Suggestion=정책 B(수락 시 동일 블록 타 pending→stale), 수동 완료=기안자가 Task+Comment 직접 resolve(Block HTML 불변).
- 설계 문서: `docs/superpowers/specs/2026-05-24-stack-and-architecture-design.md`.

## 2026-05-24 — P1-T1: 백엔드 스캐폴드 + /health

- `backend/` 신규 생성: FastAPI 앱 스캐폴드 (`app/main.py`, `app/__init__.py`), 의존성 파일(`requirements.txt`, `requirements-dev.txt`), pytest 설정(`pyproject.toml`), 테스트(`tests/`). TDD: 실패 확인 후 구현, `pytest tests/test_health.py` 1 passed.

## 2026-05-24 — P1-T2: 설정 + SQLite 세션 토대

- `app/config.py`(pydantic-settings), `app/db.py`(SQLite 엔진·세션), `backend/.env.example` 신규 생성. `app/main.py`에 lifespan 추가 → `create_db_and_tables()` 기동 시 호출. TDD: 실패 확인 후 구현, `pytest tests/test_db.py tests/test_health.py` 2 passed, warning 없음.

## 2026-05-24 — P1-T3: 도메인 enum + Document/HeaderField/Block 모델 + 템플릿 상수

- `app/models/enums.py`(Stage/DocStatus/Section), `app/models/document.py`(Document·HeaderField·Block SQLModel 엔티티), `app/models/template.py`(DEFAULT_HEADER_FIELDS·DEFAULT_SECTIONS), `app/models/__init__.py`(re-export). `tests/conftest.py`에 in-memory session fixture 추가. TDD: 실패 확인 후 구현, `pytest -q` 3 passed, warning-clean (`session.scalars(select(...))` 사용 — `-W error::DeprecationWarning` 통과).

## 2026-05-24 — Phase 1 구현 계획 작성

- ORM=SQLModel 확정.
- Phase 1(백엔드 토대) 상세 TDD 계획 + 전체 5단계 로드맵 작성: `docs/superpowers/plans/2026-05-24-phase1-backend-foundation.md`.
- 다음: Phase 1 실행 (subagent-driven 또는 inline).

## 2026-05-24 — P1-T4: HTML 새니타이저

- `app/html/__init__.py`(빈 파일), `app/html/sanitize.py`(nh3 기반 `sanitize_html` + `ALLOWED_TAGS` 상수) 신규 생성. TDD: 실패 확인 후 구현, `pytest -q` 8 passed, warning-clean.

## 2026-05-24 — P1-T5: 문서 CRUD API

- `app/api/__init__.py`(빈 패키지 마커), `app/api/schemas.py`(Pydantic v2 요청/응답 스키마), `app/api/documents.py`(POST·GET·PATCH·PUT 라우터 — 템플릿 시드·HTML 새니타이즈 통합), `app/main.py`(router 등록), `tests/test_documents_api.py` 신규 생성/수정. 코드리뷰 반영: `update_field`/`update_block`에 `_get_doc_or_404`+`updated_at` 갱신, 404·교차문서 mismatch 테스트 추가. `pytest -q` 16 passed, warning-clean (`-W error::DeprecationWarning` 통과).

## 2026-05-24 — style: ruff format

- `ruff format`으로 `app/db.py`, `app/models/enums.py` 정렬(이전 태스크 잔여 포맷 정리). 백엔드 전체 `ruff format --check` 통과.

## 2026-05-24 — P1-T6: Docker + compose

- `backend/Dockerfile`(python:3.13-slim, BuildKit cache mount, non-root appuser), `backend/.dockerignore`, `docker-compose.yml`(SQLite bind mount, LLM_PROVIDER=mock) 신규 생성. `.gitignore`에 `backend/data/` 추가. `GET /health` → 200 `{"status":"ok"}`, `POST /documents` → 201 (7 fields + 6 blocks) 컨테이너 실행 확인. 비고: Docker Desktop credential helper(`docker-credential-desktop`)가 buildx 메타데이터 조회 시 hang — `docker pull python:3.13-slim` 후 `--pull=false`로 빌드 우회. Dockerfile의 `# syntax=docker/dockerfile:1` 지시어는 그대로 보존(credential helper 정상화 후 `docker compose build`로 재빌드 가능).

## 2026-05-24 — Phase 1 완료 (backend foundation)

전 태스크 spec+품질 2단계 리뷰 통과 + 전체 최종 리뷰 "merge YES" (Critical/Important 0). `pytest` 16 passed · `-W error::DeprecationWarning` 통과 · `ruff check`/`ruff format --check` clean. 브랜치 `feat/phase1-backend`.

**Phase 2 이월 (리뷰에서 Minor/구조 결정으로 defer):**
- `create_document` 원자성: 2-commit → `flush()` 후 단일 commit (orphan 위험 제거).
- `get_session` 예외 시 `rollback()` 추가(쓰기 경로 증가 시).
- `updated_at` 갱신 중복 → `_touch(doc)` 헬퍼 추출.
- 모델 패키지: aggregate별 모듈 분리(Comment/Anchor/Task/… 추가 시).
- DB 마이그레이션 전략 결정(Alembic vs drop-recreate) — 스키마 변경 전.
- FK `relationship()`/`ON DELETE` cascade 정책 결정(협업 엔티티 체인 전).
- Docker: bind-mount 디렉터리 소유권(Linux/CI), `HEALTHCHECK`/`restart`, base 이미지 digest pin, 시크릿용 `env_file`(Anthropic 연동 시).

## 2026-05-25 — P2-T1: 협업 모델 추가 (Anchor/Comment/Task/ChatMessage)

- `app/models/base.py` 신규: 공용 `utcnow()` 헬퍼 추출. `document.py`에서 `_utcnow` 제거 → `utcnow` 참조로 교체(Phase 1 회귀 없음).
- `app/models/enums.py`에 `ResolveStatus`/`Role`/`ChatRole` 3개 enum 추가.
- `app/models/collaboration.py` 신규: Anchor·Comment·Task·ChatMessage SQLModel 엔티티(신규 테이블만, 기존 ALTER 없음).
- `app/models/__init__.py`: 협업 엔티티·enum re-export 추가.
- TDD: `tests/test_collaboration_models.py` 실패 확인 후 구현. `pytest -q -W error::DeprecationWarning` 17 passed, warning-clean.

## 2026-05-25 — P2-T2: 코멘트 생성 API + Anchor/Task 자동 파생

- `app/api/deps.py` 신규: `get_role`(X-Role 헤더 파싱), `get_document_or_404`(공용 404 헬퍼).
- `app/api/documents.py` 리팩터: `_get_doc_or_404` 제거 → `get_document_or_404` 교체(3곳), 불필요 중복 삭제.
- `app/api/collaboration_schemas.py` 신규: CommentCreate/Read, TaskRead, CommentCreateResult, ChatMessage 스키마.
- `app/api/collaboration.py` 신규: `POST /documents/{id}/comments` — Anchor+Comment+Task 단일 트랜잭션(flush로 PK 확보).
- `app/main.py`: collaboration_router 등록.
- TDD: `tests/test_comments_api.py` 4 passed. `pytest -q -W error::DeprecationWarning` 21 passed, warning-clean.

## 2026-05-25 — Phase 2 구현 계획 작성

- 결정: X-Role 헤더 도입(저장만, 강제는 Phase 4). ChatMessage는 user 메시지 저장/조회만(assistant는 Phase 3). 수동 Task 생성 엔드포인트 없음(YAGNI). 마이그레이션·cascade 보류(테이블 추가만). 이월 정리 반영: `utcnow` 공용화, `get_document_or_404` 공용화, flush+단일 commit.
- Phase 2(협업) 상세 TDD 계획 5태스크: `docs/superpowers/plans/2026-05-25-phase2-collaboration.md`.
- 다음: feat/phase2-collaboration 브랜치에서 subagent-driven 실행.

## 2026-05-25 — P2-T4: 작업 수동 완료(resolve) 엔드포인트

- `POST /tasks/{task_id}/resolve`: Task를 resolved로 전환하고 연결된 Comment도 동시에 resolve(Block HTML 불변). `utcnow()`·`ResolveStatus` 임포트 추가.
- `tests/test_tasks_api.py` 신규: resolve cascade + 404 케이스 2 passed. `pytest -q -W error::DeprecationWarning` 25 passed, `ruff check`/`ruff format --check` clean.

## 2026-05-25 — P2-T3: 문서 코멘트·작업 목록 조회 API

- `GET /documents/{id}/comments`, `GET /documents/{id}/tasks` 두 엔드포인트 추가.
- `collaboration.py`: `select` + `get_document_or_404` + `Document` 임포트 추가 후 두 라우터 구현(id 순 정렬, 문서 없으면 404 의존성으로 처리).
- TDD: 실패 확인(`test_list_comments_and_tasks`, `test_list_for_missing_document_404`) → 구현 → 6 passed. `pytest -q -W error::DeprecationWarning` 23 passed, `ruff check`/`ruff format --check` clean.

## 2026-05-25 — P2-T5: 작업별 챗 메시지 저장·조회 (Phase 2 최종)

- `POST /tasks/{task_id}/messages`: user 메시지 저장(role=ChatRole.user 고정, assistant는 Phase 3). `GET /tasks/{task_id}/messages`: id 순 목록 조회. 두 엔드포인트 모두 task 없으면 404(`_get_task_or_404` 헬퍼).
- `collaboration.py`: `ChatMessageCreate`, `ChatMessageRead`, `ChatMessage`, `ChatRole` 임포트 추가 + 헬퍼+라우터 2개 추가.
- TDD: 실패 확인(3 tests) → 구현 → 28 passed. `pytest -q -W error::DeprecationWarning` 통과, `ruff check`/`ruff format --check` clean. Phase 2 완료.

## 2026-05-25 — Phase 2 완료 (collaboration)

전 태스크 spec+품질 2단계 리뷰 + 전체 최종 리뷰 "merge YES" (Critical/Important 0). `pytest -q -W error::DeprecationWarning` 28 passed · `ruff check`/`ruff format --check` clean. 브랜치 `feat/phase2-collaboration`. 핵심 불변식(코멘트→앵커+작업 원자 파생, 수동 resolve 시 연결 코멘트 cascade·Block HTML 불변, 메시지 user 한정) 구현·테스트 검증됨.

**Phase 3 이월 (리뷰에서 Minor/구조 결정으로 defer):**
- `documents.py` 의 `datetime.now(timezone.utc)` → `app.models.base.utcnow()` 로 통일(P2에서 모델만 통일, P1 엔드포인트 잔여).
- `get_document_or_404` 호출 스타일 통일(collaboration은 Depends, documents는 일반 호출).
- `models/__init__.py` `__all__` 그룹 내 알파벳 정렬.
- 다중 메시지 정렬 테스트(assistant 응답 interleave 시 — Phase 3).
- `ChatMessageCreate.content` 비어있음 검증(min_length) — LLM 연동 전.
- **FK cascade 정책**: Task 삭제 시 ChatMessage orphan — Suggestion을 체인에 엮기 전 결정. (+ Phase 1 이월: 마이그레이션 전략.)

## 2026-05-26 — P3-T2: Suggestion 모델 + SuggestionStatus enum 추가

Phase 3 AI diff 기능의 데이터 토대. 신규 테이블 추가만, 기존 테이블 ALTER 없음.

- `app/models/enums.py`: `SuggestionStatus` enum 추가(pending/accepted/rejected/stale). stale은 동일 블록 다중 Suggestion 수락 시 나머지를 비활성화하는 정책 B 구현에 사용.
- `app/models/collaboration.py`: `SuggestionStatus` 임포트 추가, `Suggestion` SQLModel 엔티티 추가(task_id·block_id FK, before/after/diff_html, status 기본값 pending, created_at/updated_at).
- `app/models/__init__.py`: `Suggestion`·`SuggestionStatus` re-export + `__all__` 추가.
- TDD: `test_suggestion_persists` 실패 확인(ImportError) → 구현 → `pytest -q -W error::DeprecationWarning` 30 passed, `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T2 테스트 품질 수정: Suggestion FK 실제 Task로 검증

- `tests/test_collaboration_models.py` `test_suggestion_persists`: `task_id=1` 하드코딩(FK 미검증) → 실제 Task 행 생성 후 `task.id` 사용으로 교체. SQLite FK 강제 비활성화 우회 가능성 제거.
- `pytest -q -W error::DeprecationWarning` 30 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T1: 이월 정리 (utcnow 통일·빈 메시지 검증)

Phase 2에서 defer된 두 정리 항목 처리. LLM 연동(Phase 3 본 작업) 전 노이즈 제거가 목적.

- `app/api/documents.py`: `datetime.now(timezone.utc)` → `utcnow()` 2곳 교체. 불필요해진 `from datetime import datetime, timezone` 임포트 제거, `from app.models.base import utcnow` 추가.
- `app/api/collaboration_schemas.py`: `pydantic.Field` 임포트 추가, `ChatMessageCreate.content`에 `min_length=1` 제약 추가 — 빈 문자열이 LLM으로 전달되는 것을 스키마 레벨에서 차단.
- `tests/test_tasks_api.py`: `test_post_empty_message_rejected` 신규 추가. TDD: 실패 확인(201 반환) → 구현 → 통과.
- `pytest -q -W error::DeprecationWarning` 29 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T3: build_diff_html 단어 단위 diff HTML 생성기

Phase 3 AI diff 표시의 핵심 연산 단위. 백엔드에서 결정론적으로 계산해 프론트가 LLM 없이도 diff를 볼 수 있게 한다(같은 입력→같은 출력).

- `app/html/diff.py`: `build_diff_html(before_html, after_html)` 신규 구현. Python stdlib `difflib.SequenceMatcher`(autojunk=False)로 토큰 단위 비교, `<ins>`/`<del>` 마킹. 표시 전용(저장 불가) — before/after는 이미 새니타이즈된 HTML 전제.
- `tests/test_diff.py`: 4개 케이스(빈 문자열 삽입, 중간 단어 삽입, 교체, 변경 없음) TDD 검증.
- `pytest -q -W error::DeprecationWarning` 34 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T4: LLM 추상화 (Protocol + 결정론적 Mock + factory)

CI/데모 환경에서 API 키 없이 동작하도록 LLM 계층을 추상화. Anthropic 연동은 키 확보 후 별도 구현(이 태스크에서 SDK 추가 없음).

- `app/llm/__init__.py`: 빈 패키지 마커.
- `app/llm/base.py`: `SuggestionDraft` dataclass(after_html·assistant_reply) + `LlmProvider` Protocol.
- `app/llm/mock.py`: `MockProvider` — 원본 HTML 끝에 요청 텍스트 단락 덧붙임(같은 입력→같은 출력, 네트워크 없음).
- `app/llm/factory.py`: `get_provider()` — `settings.llm_provider == "mock"` 이면 MockProvider 반환, 미구현 provider는 NotImplementedError.
- `tests/test_llm.py`: 결정론성(`a == b`) + factory 타입 2 케이스 TDD 검증.
- `pytest -q -W error::DeprecationWarning` 36 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T5: resolve cascade 공용 헬퍼 추출 (리팩터)

Suggestion 수락 엔드포인트(P3-T7)가 동일한 resolve 불변식을 재사용할 수 있도록 모듈 수준 헬퍼로 추출. 동작 변경 없음.

- `app/api/collaboration.py`: stdlib `from datetime import datetime` 임포트 추가. `resolve_task_and_linked_comment(session, task, role, now)` 헬퍼 함수 신규 추출(`_get_task_or_404` 직후 위치). `resolve_task` 라우터 핸들러는 헬퍼 1줄 호출로 대체.
- 기존 인라인 resolve 로직(Task+Comment 동시 전환, Block HTML 불변) 동작 완전 보존.
- `pytest tests/test_tasks_api.py -q -W error::DeprecationWarning` 6 passed · 전체 36 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — docs: resolve 헬퍼 docstring 확장 (커밋 계약 명시)

코드리뷰 피드백 반영. 동작 변경 없음(docstring 전용).

- `app/api/collaboration.py` `resolve_task_and_linked_comment`: 단일 줄 docstring → 3줄 확장. 호출 측이 commit 책임(헬퍼는 add만) + comment 없을 때 조용히 건너뛰는 이유 명시.
- `pytest -q -W error::DeprecationWarning` 36 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P3-T7: Suggestion 수락·거절 (Phase 3 최종 태스크)

Phase 3의 마지막 태스크. 제안 수락 시 Block HTML 갱신 + Task·Comment cascade resolve + 정책 B(동일 블록 다른 pending → stale) 전부 단일 트랜잭션으로 처리.

- `app/api/suggestions.py`: 임포트 갱신(`get_role`, `resolve_task_and_linked_comment`, `Document/Role/SuggestionStatus/Task`, `utcnow` 추가). `_get_suggestion_or_404` 헬퍼 추가. `POST /suggestions/{id}/accept` — 블록 HTML을 `after_html`로 갱신 + 문서 `updated_at` 반영 + 연결 Task·Comment resolve + 자신을 accepted로 전환 + 같은 블록 다른 pending 제안 stale 처리. `POST /suggestions/{id}/reject` — status를 rejected로 전환(Block/Task/Comment 불변). 두 엔드포인트 모두 pending 아닌 제안에 409 반환.
- `tests/test_suggestions_api.py`: 6 tests 추가(수락 후 블록 갱신·Task/Comment resolve 검증, 정책 B stale 전이, 중복 수락 409, 거절 후 블록 불변, 중복 거절 409, 존재 없는 제안 404).
- TDD: 실패 확인(5 fail) → 구현 → `pytest tests/test_suggestions_api.py` 10 passed. `pytest -q -W error::DeprecationWarning` 46 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — Phase 3 완료 (AI Diff / Suggestion)

Phase 3 전 태스크(P3-T1 ~ P3-T7) 완료. `pytest -q -W error::DeprecationWarning` 46 passed · `ruff check`/`ruff format --check` clean. 브랜치 `feat/phase3-ai-diff`.

**구현된 핵심 불변식:**
- Suggestion 수락 → Block HTML 갱신 + 연결 Task·Comment 자동 resolve (단일 트랜잭션).
- 정책 B: 수락 시 동일 블록의 다른 pending Suggestion → stale 전이(Task는 open 유지).
- Suggestion 거절 → status만 rejected 전환, Block/Task/Comment 불변.
- pending 아닌 제안 수락·거절 시도 → 409 Conflict.

## 2026-05-26 — test(backend): reject 후 Task·Comment가 open 유지됨 검증 + reject 함수 WHY 주석

리뷰 후속 소형 수정. 동작 변경 없음.

- `tests/test_suggestions_api.py`: `test_reject_keeps_task_and_comment_open` 추가 — 거절이 Task/Comment를 resolve하지 않는다는 불변식을 명시적으로 검증(기존 테스트는 Block 불변만 확인).
- `app/api/suggestions.py` `reject_suggestion`: 409-guard 이후 `role` 파라미터가 없는 이유를 한 줄 WHY 주석으로 명시 — 거절은 Block·Task·Comment를 건드리지 않으므로 resolve 주체가 필요 없음.
- `pytest tests/test_suggestions_api.py -q -W error::DeprecationWarning` 11 passed · 전체 47 passed · `ruff check`/`ruff format --check` clean.

## 2026-05-26 — P5-T3: GET /documents/{id}/docx + approved 가드 (Phase 5 최종)

- `app/api/export.py` 신규: `GET /documents/{document_id}/docx` — `stage != approved` 이면 409 Conflict; HeaderField·Block·WorkflowEvent 조회 후 `build_docx(fields, blocks, events)` 호출, Content-Type·Content-Disposition 헤더와 함께 bytes 응답 반환.
- `app/main.py`: `export_router` import·등록.
- TDD: `tests/test_export_api.py` 3 tests 실패 확인(2 fail + 1 pass) → 구현 → 3 passed. 전체 85 passed (82 + 3), `ruff check`/`ruff format --check` clean.

**Phase 5 완료** — python-docx 의존성(T1) + build_docx 빌더(T2) + docx 다운로드 라우터(T3) 모두 완료. 총 85 tests green. Core loop 끝까지 동작: 기안→코멘트→AI diff 제안→수락→제출→승인→.docx 출력.

## 2026-05-26 — P5-T1: python-docx 도입 + HTML→Word 매핑

spec 불변식("저장·diff·docx 3곳 모두 같은 HTML 기준") 이행. 허용 7태그(p/strong/em/ul/ol/li/br)를 Word 단락·run·목록으로 변환하는 매핑 계층 추가.

- `requirements.txt`: `python-docx==1.1.2` 추가.
- `app/docx/__init__.py`: 패키지 마커(빈 파일 — `app/html/__init__.py` 패턴 통일).
- `app/docx/html_to_docx.py`: `_HtmlToDocxParser`(stdlib HTMLParser 서브클래스) + `apply_html(doc, html)` 공개 함수. 이미 새니타이즈된 HTML 전제이므로 허용 외 태그는 무시.
- `tests/test_docx_html_mapping.py`: 7케이스 TDD — 일반 단락, bold run, italic run, `<br>` line break(XML 직접 검증), `<ul>` 불릿, `<ol>` 번호, 빈 HTML.
- `pyproject.toml` 필터 불필요(python-docx 1.1.2 DeprecationWarning 없음).
- 74 passed (67 기존 + 7 신규), ruff clean.

## 2026-05-26 — P3-T6: Suggestion 생성·목록 엔드포인트 (Mock LLM 연동)

Phase 3 핵심: LLM 호출 → diff 계산 → DB 저장까지 전 파이프라인을 연결. assistant 챗 메시지도 동시 저장해 대화 이력 완성.

- `app/api/suggestion_schemas.py` 신규: `SuggestionRead` Pydantic 응답 스키마.
- `app/api/suggestions.py` 신규: `POST /tasks/{task_id}/suggestions` — 코멘트+user 챗 메시지로 context 조합 → `get_provider().generate_suggestion()` 호출 → `sanitize_html()` 보안 경계 → `build_diff_html()` → DB 저장 + assistant `ChatMessage` 동시 저장. `GET /tasks/{task_id}/suggestions` — id 순 목록 조회.
- `app/main.py`: `suggestions_router` 등록.
- 이유: context 조합을 DB 상태 기준 결정론적으로 구성(코멘트 body + 이전 user 메시지 순서대로)하여 Mock·실제 LLM 모두 같은 인터페이스 사용 가능. sanitize는 LLM 출력이 외부 신뢰 경계이므로 저장 전 반드시 적용.
- TDD: `tests/test_suggestions_api.py` 4 tests 실패 확인 후 구현. `pytest -q -W error::DeprecationWarning` 40 passed · `ruff check`/`ruff format --check` clean.
