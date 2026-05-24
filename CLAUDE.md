# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

**review_system** — 사내 **품의문서(결재 요청 문서)** 를 AI 도움으로 작성·검토·승인하고 `.docx`로 출력하는 1인 데모용 협업 웹앱.

전체 제품 명세(데이터 모델, 워크플로우 상태머신, UI, v1 범위)는 `docs/spec.md` 가 **single source of truth**. 기능 작업 전 반드시 읽는다 — 아래는 작업 중 절대 깨면 안 되는 핵심만 추린 것이다.

### Current status

애플리케이션 코드 없음. **스택 미선택**(빌더가 근거와 함께 선택) — `package.json`/`requirements.txt`/빌드·테스트·실행 인프라가 아직 없다. 스택을 정하면 빌드·린트·테스트·단일 테스트 실행 명령을 이 섹션에 채운다. (셋업 답변 기준 풀스택 웹앱: Python + TypeScript 둘 다, 백엔드/배포 전제.)

### Core loop (제품의 본질 — 이게 끝까지 도는 게 성공 기준)

```
기안자 작성 → 검토자 코멘트(=작업 자동 생성) → 기안자가 작업별 AI 챗으로 수정
→ AI가 전/후 HTML diff(Suggestion) 제안 → 수락(본문 갱신 + 작업·코멘트 자동 resolve)
→ 제출 → 승인 → .docx 출력
```

### Invariants (구현이 반드시 지킬 불변식)

- **Comment 생성 → Anchor + Task 자동 파생.** 코멘트는 단독으로 존재하지 않는다.
- **Suggestion 수락 → 해당 Block HTML 갱신 + 연결된 Task·Comment 자동 resolve.**
- 본문 Block은 **허용 태그 제한 HTML**로 저장하며 저장·diff·docx 출력 **3곳 모두 같은 HTML 기준**. 저장 전 새니타이즈.
- **stage(단계)와 status(상태)를 분리.** reject = `stage:draft` + `status:rejected` + 반려 사유 필수.
- 전이는 **역할 × 단계로 서버에서 강제**. 데모라 서버는 클라이언트가 보낸 역할을 신뢰하되 **권한 판정 로직은 서버에만** 둔다(클라이언트는 판정 안 함).
- **approved 단계 = 문서 편집 잠금.** `.docx` 다운로드는 approved 에서만.
- **WorkflowEvent**: 타임라인 UI는 v1 제외지만 **데이터 모델 + .docx 결재란 반영은 v1 필수.**
- LLM은 **추상화 계층 + 결정론적 Mock 프로바이더**로 시작(키 없이 동작, 같은 입력→같은 출력). 환경변수로 교체, 실제 연결 시 `claude-haiku-4-5`.
- **동일 블록 다중 Suggestion 충돌 정책**은 계획 단계에서 결정·명시 (`docs/spec.md` 참조). 수락 후 stale/충돌 상태가 사용자에게 보여야 한다.

### Build approach

스택 선택 근거 → 단계별 계획(데이터모델 → 문서 편집 → 협업 → AI diff → 워크플로우/출력) 제시 후, **각 단계 끝마다 멈춰 합의를 구하고** TDD/검증 결과를 보고하며 진행한다.

### Repo conventions

- 행동·도메인 규칙은 `rules/` 에 모듈화되어 아래 `@import` 로 모인다. **규칙 수정은 `rules/` 파일에서** 하고 이 파일은 집계자로 둔다.
- 슬래시 커맨드(`.claude/commands/`): `/setup-from-template`(템플릿 후처리), `/sync`(변경분 동기화), `/sync-all`(전수 동기화).

---

## Working Style — 최우선 (모든 룰보다 먼저)

**모든 작업의 행동 기반.** 아래 도메인 룰과 충돌해도 이 가이드의 원칙이 우선한다.

@rules/guidelines.md

---

## Rules — 범용 (유지)

@rules/common/comments.md
@rules/common/naming.md
@rules/common/git.md
@rules/common/security.md
@rules/common/error-handling.md
@rules/common/dependencies.md
@rules/common/documentation.md
@rules/common/testing.md

## Rules — 백엔드/Docker (아니면 이 블록 삭제)

배포/컨테이너 전제 규칙. 라이브러리·CLI·프론트 단독 프로젝트면 이 블록을 통째로 삭제한다.

@rules/backend/config.md
@rules/backend/docker.md
@rules/backend/sync-checklist.md

## Language-Specific Rules

프로젝트에서 사용하는 언어만 남기고 나머지 줄은 삭제한다.

@rules/languages/python.md
@rules/languages/typescript.md
