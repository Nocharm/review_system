"""문서 API 요청/응답 스키마."""

from pydantic import BaseModel

from app.models.enums import DocStatus, Section, Stage


class HeaderFieldRead(BaseModel):
    id: int
    key: str
    label: str
    value: str
    order: int


class BlockRead(BaseModel):
    id: int
    section: Section
    html: str
    order: int


class DocumentRead(BaseModel):
    id: int
    stage: Stage
    status: DocStatus
    reject_reason: str | None
    fields: list[HeaderFieldRead]
    blocks: list[BlockRead]


class FieldUpdate(BaseModel):
    value: str


class BlockUpdate(BaseModel):
    html: str
