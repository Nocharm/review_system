"""협업 라우터: 코멘트 생성(Anchor+Task 자동 파생), 작업/메시지."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.collaboration_schemas import (
    CommentCreate,
    CommentCreateResult,
    CommentRead,
    TaskRead,
)
from app.api.deps import get_document_or_404, get_role
from app.db import get_session
from app.models import Anchor, Block, Comment, Document, ResolveStatus, Role, Task
from app.models.base import utcnow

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


@router.get("/documents/{document_id}/comments", response_model=list[CommentRead])
def list_comments(
    document_id: int,
    session: Session = Depends(get_session),
    _doc: Document = Depends(get_document_or_404),
) -> list[CommentRead]:
    comments = session.scalars(
        select(Comment).where(Comment.document_id == document_id).order_by(Comment.id)
    ).all()
    return [CommentRead.model_validate(c, from_attributes=True) for c in comments]


@router.get("/documents/{document_id}/tasks", response_model=list[TaskRead])
def list_tasks(
    document_id: int,
    session: Session = Depends(get_session),
    _doc: Document = Depends(get_document_or_404),
) -> list[TaskRead]:
    tasks = session.scalars(
        select(Task).where(Task.document_id == document_id).order_by(Task.id)
    ).all()
    return [TaskRead.model_validate(t, from_attributes=True) for t in tasks]


@router.post("/tasks/{task_id}/resolve", response_model=TaskRead)
def resolve_task(
    task_id: int,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> TaskRead:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")

    # 이미 resolved여도 덮어쓴다(idempotent). 전이 가드/권한 정책은 Phase 4에서 추가.
    now = utcnow()
    task.status = ResolveStatus.resolved
    task.resolved_at = now
    task.resolved_by = role
    session.add(task)

    # 연결된 코멘트도 함께 resolve (Block 본문은 건드리지 않음).
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            comment.status = ResolveStatus.resolved
            comment.resolved_at = now
            session.add(comment)

    session.commit()
    session.refresh(task)
    return TaskRead.model_validate(task, from_attributes=True)
