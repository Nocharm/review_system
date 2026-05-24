"""품의문서 핵심 엔티티: Document, HeaderField, Block."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from app.models.enums import DocStatus, Section, Stage


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(SQLModel, table=True):
    """품의문서 루트 엔티티 — stage/status 워크플로우 상태를 보유."""

    id: int | None = Field(default=None, primary_key=True)
    stage: Stage = Field(default=Stage.draft)
    status: DocStatus = Field(default=DocStatus.normal)
    reject_reason: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)  # 변경 시 호출 측이 직접 갱신


class HeaderField(SQLModel, table=True):
    """머리말 고정 필드(키-값). 스펙의 'Field' 엔티티."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    key: str
    label: str
    value: str = ""
    order: int = 0


class Block(SQLModel, table=True):
    """본문 섹션의 리치텍스트 블록(허용 태그 제한 HTML 저장)."""

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id", index=True)
    section: Section
    html: str = ""
    order: int = 0
