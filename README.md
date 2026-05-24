# review_system

사내 **품의문서(결재 요청 문서)** 를 AI 도움으로 작성하고, 검토자 코멘트를 받아 기안자가 AI로 수정한 뒤 **제출 → 승인 → `.docx` 출력**까지 잇는 **1인 데모용 협업 웹앱**.

로그인 없이 상단 **역할 토글**(기안자 / 검토자 / 승인자)로 한 사람이 전체 흐름을 끝까지 돌려볼 수 있는 데모를 목표로 한다.

## 핵심 루프

```
기안자 작성 → 검토자 코멘트(= 작업 자동 생성) → 기안자가 작업별 AI 챗으로 수정
→ AI가 전/후 HTML diff 제안 → 수락(본문 갱신 + 작업·코멘트 자동 resolve)
→ 제출 → 승인 → .docx 출력
```

이 루프가 매끄럽게 도는 것이 v1 성공 기준이다.

## 상태

**스캐폴드 단계 — 애플리케이션 코드 없음.** 스택은 아직 선택하지 않았다(빌더가 근거와 함께 선택). 결정되면 아래 Setup / Commands 와 `CLAUDE.md` 의 Current status 를 채운다.

## 명세

전체 제품 명세(데이터 모델, 워크플로우 상태머신, UI/UX, v1 범위)는 [`docs/spec.md`](docs/spec.md) 가 **단일 기준(SSOT)** 이다. 기능 작업 전 반드시 참조.

## 구조

```
CLAUDE.md          # Claude Code 작업 가이드 — 프로젝트 개요·불변식 + rules @import 집계
docs/spec.md       # 제품 명세 (SSOT)
rules/             # 모듈식 규칙 (CLAUDE.md 가 @import)
  guidelines.md    #   행동 가이드 (최우선)
  common/          #   언어 공통 규칙
  backend/         #   백엔드/Docker 규칙
  languages/       #   Python / TypeScript 규칙
.claude/commands/  # 슬래시 커맨드 (/setup-from-template, /sync, /sync-all)
PROGRESS.md        # 진행 현황 로그 (커밋 직전 갱신)
```

## Setup / Commands

스택 미선택 — 빌드·실행·테스트 명령은 스택 결정 후 채운다.
