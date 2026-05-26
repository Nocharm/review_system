"""워크플로우 전이 요청·응답 스키마."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import DocStatus, Role, Stage, WorkflowEventType


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1)


class DocumentStateRead(BaseModel):
    id: int
    stage: Stage
    status: DocStatus
    reject_reason: str | None
    updated_at: datetime


class WorkflowEventRead(BaseModel):
    id: int
    event_type: WorkflowEventType
    actor_role: Role
    from_stage: Stage
    to_stage: Stage
    reason: str | None
    created_at: datetime
