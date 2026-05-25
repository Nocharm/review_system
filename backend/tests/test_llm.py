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
