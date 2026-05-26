"""환경 변수 기반 앱 설정."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/review_system.db"
    cors_origins: list[str] = ["http://localhost:3000"]
    llm_provider: str = "mock"  # mock | anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5"
    anthropic_base_url: str = ""


settings = Settings()
