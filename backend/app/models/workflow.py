"""문서 단계 전이 이력 엔티티 — .docx 결재란·추후 타임라인 UI 데이터원."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import utcnow
from app.models.enums import Role, Stage, WorkflowEventType


class WorkflowEvent(SQLModel, table=True):
    """submit/approve/reject 단계 전이 기록 — actor·전후 단계·사유."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    event_type: WorkflowEventType
    actor_role: Role
    from_stage: Stage
    to_stage: Stage
    reason: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
