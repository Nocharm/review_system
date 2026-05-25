"""결정론적 Mock LLM 프로바이더 — 키 없이 같은 입력→같은 출력."""

from app.llm.base import SuggestionDraft


class MockProvider:
    """원본 블록 HTML 끝에 요청 텍스트를 단락으로 덧붙인 결정론적 제안을 생성."""

    def generate_suggestion(self, *, original_html: str, task_context: str) -> SuggestionDraft:
        after_html = f"{original_html}<p>{task_context}</p>"
        reply = f"요청을 반영했습니다: {task_context}"
        return SuggestionDraft(after_html=after_html, assistant_reply=reply)
