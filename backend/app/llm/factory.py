"""설정의 LLM_PROVIDER 값에 따라 프로바이더 구현을 선택."""

from app.config import settings
from app.llm.base import LlmProvider
from app.llm.mock import MockProvider


def get_provider() -> LlmProvider:
    """현재 설정에 맞는 LLM 프로바이더를 반환. anthropic은 키 확보 후 별도 구현."""
    if settings.llm_provider == "mock":
        return MockProvider()
    raise NotImplementedError(f"LLM provider not implemented: {settings.llm_provider}")
