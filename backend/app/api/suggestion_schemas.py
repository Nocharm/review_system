"""AI diff(Suggestion) 응답 스키마."""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import SuggestionStatus


class SuggestionRead(BaseModel):
    id: int
    task_id: int
    block_id: int
    before_html: str
    after_html: str
    diff_html: str
    status: SuggestionStatus
    created_at: datetime
    updated_at: datetime
