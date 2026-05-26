# Frontend MVP Design — `review_system`

**Date:** 2026-05-26
**Status:** Approved
**Goal:** v1 백엔드(`master`/`main`)가 제공하는 품의문서 core loop를 **한 화면에서 역할 토글로 끝까지 시연 가능한 Next.js MVP**로 묶는다.

## Success criteria (Lean MVP)

루프 종단까지 동작 증명이 목표 — 외부 시연용 폴리시는 v1 범위 밖.

- **반드시**: 한 화면에서 `기안 → 코멘트(=작업) → AI 챗 → Suggestion 수락 → 제출 → 거절(사유)+재제출 → 승인 → docx 다운로드`까지 역할 토글만으로 도달 가능.
- **충분조건**: 텍스트 라벨 + Tailwind 기본 스타일. 에러는 액션 옆 인라인 메시지로. 로딩은 단순 "Loading…".
- **목표 아님**: e2e/단위 테스트, 접근성(ARIA/키보드), 디자인 토큰/테마, Dockerfile/docker-compose, 다국어, 실시간 동기화(폴링/웹소켓).

## Stack

- **Next.js 15 App Router + TypeScript + Tailwind** (`npx create-next-app` 기본값으로 스캐폴드)
- **TipTap** + StarterKit — 활성: `paragraph`, `bold`, `italic`, `bulletList`, `orderedList`, `listItem`, `hardBreak`. 비활성: `heading`, `blockquote`, `code`, `codeBlock`, `strike`, `horizontalRule`, `history shortcuts`. 백엔드 `ALLOWED_TAGS`와 정확히 일치.
- **데이터 페칭**: 네이티브 `fetch` + React `useState`/`useEffect`. SWR/React Query 없음 (Lean).
- **테스트/Docker/배포**: v1 범위 밖. 로컬 `npm run dev`만 지원.

## Backend touch (frontend을 위한 최소 변경 1건)

`backend/app/main.py`에 `CORSMiddleware` 추가 — `frontend`(localhost:3000)에서 `backend`(localhost:8000)로 호출하기 위함.

- `Settings`에 `cors_origins: list[str] = ["http://localhost:3000"]` 추가 (env로 override 가능).
- `.env.example`에 `CORS_ORIGINS=http://localhost:3000` 한 줄 추가.
- `app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])`.

## Project structure

```
review_system/
├── backend/           (기존)
└── frontend/          (신규)
    ├── package.json
    ├── tsconfig.json
    ├── next.config.ts
    ├── tailwind.config.ts
    ├── postcss.config.mjs
    ├── app/
    │   ├── layout.tsx                    # 루트 레이아웃 + Tailwind globals
    │   ├── globals.css
    │   ├── page.tsx                      # 랜딩
    │   └── documents/[id]/page.tsx       # 메인 데모 페이지 (전부 여기서)
    ├── lib/
    │   ├── api.ts                        # fetch 래퍼 — base URL, X-Role 헤더 부착, 에러 throw
    │   └── types.ts                      # 백엔드 응답 모델의 TS 타입 (Document, Block, Comment, Task, Suggestion, …)
    ├── hooks/
    │   └── useDocument.ts                # 4개 GET 병렬 + refresh()
    └── components/
        ├── WorkflowTracker.tsx
        ├── RoleToggle.tsx
        ├── HeaderFieldsForm.tsx
        ├── BlockEditor.tsx               # TipTap 래퍼 (블록별 1 인스턴스)
        ├── BlockSection.tsx              # 섹션 라벨 + BlockEditor + 코멘트 입력
        ├── TasksPanel.tsx                # 작업 목록 + 선택 시 챗
        ├── ChatPanel.tsx                 # 작업 메시지 + 입력 + Suggestion 생성 버튼
        ├── SuggestionCard.tsx            # diff_html 렌더 + 수락/거절
        ├── WorkflowActions.tsx           # submit/approve/reject 버튼 + reject 사유 입력
        └── DocxButton.tsx                # approved-only docx 다운로드
```

`lib/api.ts`에 `API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000"`. 모든 fetch는 현재 역할(`X-Role`) 헤더를 자동으로 부착.

## Routes

| Path | 역할 |
|------|------|
| `/` | 랜딩 — "새 품의문서 작성" 버튼 → `POST /documents` → 응답의 id로 `/documents/{id}` 이동. (옵션: 기존 문서 목록 표시는 v1 밖.) |
| `/documents/[id]` | 메인 데모 — 본 디자인의 모든 패널이 한 화면에 |

## 한 화면 레이아웃 (`/documents/[id]`)

스펙 L35-36의 다섯 패널(워크플로우 트래커, 역할 토글, 작업 목록, 문서 편집 영역, 작업별 AI 챗)을 한 페이지에 배치한다. 정확한 픽셀 레이아웃은 빌더 재량 — 기본 골격은:

```
┌──── 상단 바 ────────────────────────────────────────────────────────────┐
│ WorkflowTracker (draft → review → approved)  RoleToggle  DocxButton(approved 시)
├──── 본문 (좌) ──────────────────────────┬── 사이드 (우, 작업 선택 시) ──┐
│ (rejected 시) 반려 사유 배너            │  ChatPanel
│ HeaderFieldsForm (7 필드 편집)          │   - 메시지 리스트
│ BlockSection × 6                        │   - 입력창 + 전송
│   ├ 섹션 라벨 (목적/사유/…)             │   - "Suggestion 생성" 버튼
│   ├ BlockEditor (TipTap)                │   - SuggestionCard
│   └ 코멘트 입력 (검토자일 때만 노출)    │       (diff_html 렌더 + 수락/거절)
│ TasksPanel (open/resolved)              │
│   └ 작업 클릭 → 우측 ChatPanel 활성     │
│ WorkflowActions (submit/approve/reject) │
└─────────────────────────────────────────┴────────────────────────────────┘
```

역할별 노출 규칙(클라이언트는 표시 가이드만 — 권한 강제는 서버):
- `drafter`: 머리말/블록 편집 가능, "코멘트 달기" 숨김, 챗·Suggestion 사용, submit·재제출 버튼 표시.
- `reviewer`: 머리말/블록 편집은 노출하되 비활성(read-only), "코멘트 달기" 노출, reject 버튼(review 단계).
- `approver`: read-only + approve/reject 버튼(review 단계).
- `approved` 단계: 모든 편집 비활성, DocxButton 활성.

## 데이터 흐름

### `useDocument(id)` 훅

`/documents/{id}`, `/documents/{id}/comments`, `/documents/{id}/tasks`, `/documents/{id}/workflow-events` 4개 GET을 `Promise.all`로 병렬 호출. 반환:

```ts
type DocumentState = {
  document: DocumentRead | null;
  comments: CommentRead[];
  tasks: TaskRead[];
  events: WorkflowEventRead[];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
};
```

### Mutation 패턴

모든 mutation은 `lib/api.ts`의 단일 함수를 통해 호출하고, 성공 응답을 받으면 `refresh()`를 호출한다. 낙관적 UI 없음. 4개 GET을 재호출하는 비용은 데모 규모에서 무시 가능.

작업(Task)별로 추가로 `/tasks/{id}/messages`, `/tasks/{id}/suggestions`를 가져오는 `useTask(id)` 훅을 별도 둠 — 선택된 작업에만 적용.

### 역할 상태

상단의 `RoleToggle`이 React state(`useState<Role>("drafter")`)로 관리. `lib/api.ts`의 fetch 래퍼가 현재 역할을 `X-Role` 헤더로 자동 부착. 새로고침 시 기본값 `drafter`(localStorage 저장은 v1 밖).

## TipTap 설정 세부

- 블록당 `<EditorContent>` 인스턴스 1개 (블록은 6개 고정).
- `StarterKit.configure({ heading: false, blockquote: false, code: false, codeBlock: false, strike: false, horizontalRule: false, history: { newGroupDelay: 250 } })`.
- 키바인딩으로 끼어들 수 있는 마크다운/하이라이트도 비활성.
- `onBlur` 핸들러에서 `editor.getHTML()` → `PUT /documents/{docId}/blocks/{blockId}` → `refresh()`. blur마다 저장(라이브 저장은 v1 밖).
- HTML 출력은 백엔드에서 다시 새니타이즈하므로 클라이언트 새니타이즈는 불필요. 그러나 TipTap 자체가 허용 태그만 내보내도록 위 설정으로 좁힌다.

## 에러/로딩 UX (최소)

- 페이지 로딩 중: 페이지 중앙 "Loading…" 텍스트.
- API 호출 실패: 액션 버튼 근처에 인라인 빨간색 메시지로 detail 노출.
- 403/409/422 모두 동일 표시 (사용자가 의미를 텍스트로 읽을 수 있게).
- 422(빈 reject 사유 등)는 폼 필드 옆에 표시.

## Out of scope (v1 후속에서 검토)

- 테스트(Playwright, Vitest, RTL)
- 접근성(ARIA, focus management, 키보드 단축키)
- 디자인 시스템(토큰, 다크모드, 컬러 팔레트)
- Dockerfile.frontend / docker-compose 서비스 / 배포 파이프라인
- 실시간 동기화(폴링/WebSocket)
- localStorage 영속(역할 기억, 미저장 변경 경고)
- 문서 목록(`/`에서 기존 문서 보기)
- 다중 디바이스/반응형 (데스크탑만)
- Anthropic 실제 연결 토글 UI (Mock만)

## 태스크 분할 (writing-plans에서 상세화)

대략 5 태스크 — 각각 한 PR 분량의 변경. 백엔드와 동일하게 task별로 TDD-ish(브라우저 수동 검증) + spec/품질 2단계 리뷰.

| ID | 범위 |
|----|------|
| F-T1 | 스캐폴드(`create-next-app`) + 백엔드 CORS + `lib/api.ts`/`lib/types.ts` 토대 + 랜딩 페이지(create → redirect) |
| F-T2 | `/documents/[id]` 골격: `useDocument` 훅 + read-only 렌더(머리말/블록/작업/이벤트) + `WorkflowTracker` + `RoleToggle` |
| F-T3 | `TipTap` 블록 에디터(`onBlur` PUT) + 머리말 PATCH + `WorkflowActions`(submit/approve/reject + reject 사유 입력 + 인라인 에러) |
| F-T4 | `TasksPanel` + 블록별 코멘트 입력 + 수동 resolve 버튼 |
| F-T5 | `ChatPanel`(메시지 송수신) + Suggestion 생성/수락/거절(diff 렌더) + `DocxButton`(approved 시) |

## 의사결정 근거 요약

| 결정 | 이유 |
|------|------|
| App Router | Next.js 15 표준 default; create-next-app 기본값 |
| Native fetch (no SWR/React Query) | Lean MVP — 추가 dep 없음. 모든 mutation 후 refresh-all로 단순화. |
| 한 페이지(`/documents/[id]`)에 전부 | 스펙 L36 "한 화면 안에서 끝까지 돌릴 수 있어야 한다" |
| 역할은 client state | 데모이므로 인증 없음. X-Role 헤더 부착으로 백엔드가 저장. |
| CORS는 backend에 미들웨어 추가 | Next rewrite보다 명시적이고 헤더 처리 간단 |
| 백엔드 새니타이즈에 의존 | TipTap 설정으로 좁혀도 백엔드가 boundary — 이중 새니타이즈 불필요 |
| 테스트는 v1 밖 | Lean MVP. 수동 브라우저 검증으로 종단 동작 확인. |
