"""협업 라우터: 코멘트 생성(Anchor+Task 자동 파생), 작업/메시지."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.api.collaboration_schemas import (
    CommentCreate,
    CommentCreateResult,
    CommentRead,
    TaskRead,
)
from app.api.deps import get_role
from app.db import get_session
from app.models import Anchor, Block, Comment, Role, Task

router = APIRouter(tags=["collaboration"])


@router.post(
    "/documents/{document_id}/comments",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentCreateResult,
)
def create_comment(
    document_id: int,
    payload: CommentCreate,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> CommentCreateResult:
    block = session.get(Block, payload.block_id)
    if block is None or block.document_id != document_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")

    # 코멘트 → Anchor + Task 자동 파생 (단일 트랜잭션, flush로 PK 확보).
    anchor = Anchor(document_id=document_id, block_id=block.id)
    session.add(anchor)
    session.flush()
    comment = Comment(
        document_id=document_id,
        block_id=block.id,
        anchor_id=anchor.id,
        author_role=role,
        body=payload.body,
    )
    session.add(comment)
    session.flush()
    task = Task(
        document_id=document_id,
        comment_id=comment.id,
        block_id=block.id,
        title=payload.body,
    )
    session.add(task)
    session.commit()
    session.refresh(comment)
    session.refresh(task)

    return CommentCreateResult(
        comment=CommentRead.model_validate(comment, from_attributes=True),
        task=TaskRead.model_validate(task, from_attributes=True),
    )
