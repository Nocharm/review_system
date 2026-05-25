"""협업 엔티티: Anchor, Comment, Task, ChatMessage."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import utcnow
from app.models.enums import ChatRole, ResolveStatus, Role, SuggestionStatus


class Anchor(SQLModel, table=True):
    """코멘트/작업이 가리키는 문서 내 기준점(v1은 블록 단위)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)


class Comment(SQLModel, table=True):
    """검토자가 블록에 다는 코멘트. 생성 시 Anchor+Task가 자동 파생된다."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    anchor_id: int = Field(foreign_key="anchor.id")
    author_role: Role
    body: str
    status: ResolveStatus = Field(default=ResolveStatus.open)
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: datetime | None = Field(default=None)


class Task(SQLModel, table=True):
    """작업 단위. 코멘트에서 자동 생성되며(comment_id), 향후 수동 생성도 허용(nullable)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    comment_id: int | None = Field(default=None, foreign_key="comment.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    title: str
    status: ResolveStatus = Field(default=ResolveStatus.open)
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: datetime | None = Field(default=None)
    resolved_by: Role | None = Field(default=None)


class ChatMessage(SQLModel, table=True):
    """작업별 챗 메시지. Phase 2는 user 메시지 저장/조회만(assistant는 Phase 3)."""

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id", index=True)
    role: ChatRole
    content: str
    created_at: datetime = Field(default_factory=utcnow)


class Suggestion(SQLModel, table=True):
    """AI가 만든 블록 수정 제안(전/후 HTML diff). 수락 시 본문 갱신 + 작업·코멘트 resolve."""

    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id", index=True)
    block_id: int = Field(foreign_key="block.id", index=True)
    before_html: str
    after_html: str
    diff_html: str
    status: SuggestionStatus = Field(default=SuggestionStatus.pending)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
