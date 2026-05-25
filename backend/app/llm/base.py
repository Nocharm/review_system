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
