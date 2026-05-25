"""협업(코멘트/작업/메시지) 요청·응답 스키마."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ChatRole, ResolveStatus, Role


class CommentCreate(BaseModel):
    block_id: int
    body: str


class CommentRead(BaseModel):
    id: int
    block_id: int
    anchor_id: int
    author_role: Role
    body: str
    status: ResolveStatus
    created_at: datetime
    resolved_at: datetime | None


class TaskRead(BaseModel):
    id: int
    comment_id: int | None
    block_id: int
    title: str
    status: ResolveStatus
    created_at: datetime
    resolved_at: datetime | None
    resolved_by: Role | None


class CommentCreateResult(BaseModel):
    comment: CommentRead
    task: TaskRead


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1)


class ChatMessageRead(BaseModel):
    id: int
    role: ChatRole
    content: str
    created_at: datetime
