# 스택 & 아키텍처 설계 — review_system

작성일: 2026-05-24

제품 요구·데이터 모델·워크플로우의 **단일 기준(SSOT)** 은 [`docs/spec.md`](../../spec.md). 이 문서는 그 요구를 **어떤 스택·구조로 구현할지**의 결정만 다룬다. 제품 사양을 재정의하지 않는다.

## 1. 확정 스택

| 영역 | 선택 | 근거 |
|---|---|---|
| 백엔드 | **FastAPI + Pydantic** | 역할×단계 권한 판정을 서버 단독으로 두는 신뢰 모델, 경계 검증 |
| 프론트 | **Next.js (App Router) + React + TypeScript** | 단일 화면 데모, 역할 토글·작업목록·편집·챗 |
| 리치텍스트 | **TipTap (ProseMirror 기반)** | 스키마로 허용 노드/마크만 정의 → 제한 HTML 자연 생성, `getHTML()` 저장 |
| HTML 새니타이즈 | **nh3** (Rust ammonia 바인딩) | 서버 저장 직전 allowlist 새니타이즈. bleach는 유지보수 중단 |
| DB | **SQLite** | "가벼운 임베디드/파일 기반 DB" 요구 부합 |
| ORM | **SQLModel** | FastAPI 저자 라이브러리, Pydantic 네이티브 → 보일러플레이트 최소 |
| .docx | **python-docx** | 머리말 표 + 본문(제한 HTML→워드 서식) + 결재란 |
| LLM | **`LlmProvider` Protocol + MockProvider / AnthropicProvider** | 키 없이 결정론적 Mock으로 시작, env 스왑. 실제 연결 시 `claude-haiku-4-5` |
| 구성/실행 | **monorepo (`backend/` + `frontend/`) + docker-compose** | "프론트·백 확실히 분리" + "한 번에 띄우기" |

허용 HTML 태그 집합(저장·diff·docx 공통 기준): `<p> <strong> <em> <ul> <ol> <li> <br>`. nh3 allowlist와 TipTap 스키마, docx 매핑이 **같은 집합**을 공유한다.

## 2. 토폴로지

```
backend/    FastAPI · SQLite · python-docx · LLM provider     (:8000)
frontend/   Next.js · TipTap                                   (:3000)
docker-compose.yml   두 서비스 동시 기동, frontend → backend API
```

프론트는 현재 역할을 매 요청 헤더 `X-Role`로 전달한다. 백엔드가 역할×단계 권한을 판정하며 **클라이언트는 권한 판정을 하지 않는다**(데모지만 검증 로직은 서버에 둬 추후 실제 인증으로 교체 시 재사용).

## 3. 백엔드 모듈 경계 (각 모듈 단일 책임)

- `models/` — SQLModel 엔티티: Document, Field, Block, Anchor, Comment, Task, ChatMessage, Suggestion, WorkflowEvent
- `html/` — HTML 파이프라인의 척추: `sanitize_html()` (nh3 allowlist), `build_diff_html(before, after)` (단어 단위 `<ins>`/`<del>`)
- `workflow/` — 상태머신: 역할×단계 전이 검증 + WorkflowEvent 기록
- `llm/` — `LlmProvider` Protocol + `MockProvider`(결정론적) + `AnthropicProvider`, env `LLM_PROVIDER`로 스왑
- `docx/` — 제한 HTML → python-docx 매핑 (머리말 표 + 본문 + 결재란)
- `api/` — FastAPI 라우터. 경계에서 Pydantic 검증, 내부는 신뢰

## 4. HTML 파이프라인 (제품의 척추 — 단일 기준)

```
TipTap getHTML() → POST → sanitize_html() (저장 직전) → Block.html 저장
Suggestion 생성: provider가 after_html 생성 → sanitize → build_diff_html(before, after) 저장
표시: 프론트는 diff_html을 읽기전용 렌더(재새니타이즈)
수락: Block.html ← after_html, 연결 Task·Comment resolve
.docx: Block.html → python-docx
```

**diff는 백엔드에서 계산**한다 — 결정론적이라 Python 단위테스트로 MockProvider와 같은 자리에서 검증 가능. 프론트는 표시만 담당.

## 5. 핵심 불변식 강제 지점

- **Comment 생성** 라우터에서 Anchor + Task를 원자적으로 동시 생성.
- **Suggestion 수락** 핸들러에서 Block 갱신 + 연결 Task·Comment resolve를 한 트랜잭션.
- **approved 단계**: 편집/코멘트/제안 라우터가 거부 (문서 편집 잠금).
- **`.docx` export**: `status == approved` 가드.
- 모든 단계 전이는 WorkflowEvent로 기록 → `.docx` 결재란에 반영 (타임라인 UI는 v1 제외, 데이터는 v1 포함).
- **stage(단계)와 status(상태) 분리**. reject = `stage:draft` + `status:rejected` + 반려 사유 필수.

## 6. 결정 사항 (이 설계에서 확정)

**6.1 diff 표시 — 인라인 단어 강조**
Suggestion에 `before_html` / `after_html` / `diff_html` 보유. `diff_html`은 백엔드가 단어 단위로 계산해 `<ins>`(삽입)·`<del>`(삭제) 마킹. 프론트는 읽기전용 렌더.

**6.2 동일 블록 다중 Suggestion — 정책 B**
한 블록에 여러 `pending` Suggestion 허용. 하나를 **수락**하면 같은 Block의 다른 `pending` Suggestion을 **`stale`로 표시**하고 "최신 본문 기준 재생성" 을 유도한다. stale 상태는 UI에 명확히 표시. (데이터 모델에 `stale`이 이미 존재 + spec 요구와 일관. 정책 A=블록당 pending 1개는 채택 안 함.)

**6.3 수동 완료 (작성자 escape hatch)**
기안자는 AI 제안 수락 없이도 **Task를 직접 resolve**할 수 있고, 이때 **연결된 Comment도 함께 resolve**된다. Suggestion 수락 경로와 동일한 resolve 처리지만 **Block HTML은 변경하지 않는다**. stale된 제안을 재생성하지 않고 그냥 작업을 닫고 싶을 때의 출구이기도 하다.

## 7. 프론트 구조

단일 화면: 워크플로우 트래커(작성→검토→승인) · 역할 토글 · 작업 목록 · 문서 편집(TipTap) · 작업별 AI 챗 패널. 서버가 상태의 소스, 프론트는 fetch·렌더 중심.

## 8. 테스트 전략

- **백엔드 (pytest)**: `html`(sanitize/diff), `workflow` 전이(역할×단계 거부 포함), Suggestion 수락 + 정책 B stale 전이, 수동 Task resolve, `.docx` 생성, `MockProvider` 결정론성 — 단위. + API 통합.
- **프론트**: 핵심 루프 컴포넌트/상호작용 (러너는 구현 단계에서 확정).
- 외부(Anthropic)만 목. 내부 로직은 실제 경로 테스트 (testing.md 규칙).

## 9. 환경 변수 (초안)

- `LLM_PROVIDER` (`mock` | `anthropic`), `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`(기본 `claude-haiku-4-5`), `ANTHROPIC_BASE_URL`
- `DATABASE_URL` (SQLite 파일 경로)
- 프론트: `NEXT_PUBLIC_API_BASE_URL`

## 10. v1 범위 밖

`docs/spec.md`의 "v1 범위 밖" 항목을 그대로 따른다 (실제 인증/멀티유저, 실시간 협업, 다중 템플릿, 결재선, 알림, 워크플로우 타임라인 UI). WorkflowEvent 데이터·결재란 반영은 v1 포함.
