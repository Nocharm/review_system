"""협업 라우터: 코멘트 생성(Anchor+Task 자동 파생), 작업/메시지."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.collaboration_schemas import (
    ChatMessageCreate,
    ChatMessageRead,
    CommentCreate,
    CommentCreateResult,
    CommentRead,
    TaskRead,
)
from app.api.deps import get_document_or_404, get_role
from app.db import get_session
from app.models import (
    Anchor,
    Block,
    ChatMessage,
    ChatRole,
    Comment,
    Document,
    ResolveStatus,
    Role,
    Task,
)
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


def _get_task_or_404(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")
    return task


def resolve_task_and_linked_comment(
    session: Session, task: Task, role: Role, now: datetime
) -> None:
    """작업을 resolved로 전환하고 연결된 코멘트도 함께 resolve(Block 본문은 불변).

    호출 측이 트랜잭션을 commit한다(이 헬퍼는 session에 add만 한다) — accept
    엔드포인트가 본문 갱신·stale 전이까지 한 트랜잭션으로 묶을 수 있게 하기 위함.
    comment_id가 있어도 코멘트가 없으면(삭제 등) 조용히 건너뛴다.
    """
    task.status = ResolveStatus.resolved
    task.resolved_at = now
    task.resolved_by = role
    session.add(task)
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            comment.status = ResolveStatus.resolved
            comment.resolved_at = now
            session.add(comment)


@router.post("/tasks/{task_id}/resolve", response_model=TaskRead)
def resolve_task(
    task_id: int,
    role: Role = Depends(get_role),
    session: Session = Depends(get_session),
) -> TaskRead:
    task = _get_task_or_404(session, task_id)
    resolve_task_and_linked_comment(session, task, role, utcnow())
    session.commit()
    session.refresh(task)
    return TaskRead.model_validate(task, from_attributes=True)


@router.post(
    "/tasks/{task_id}/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=ChatMessageRead,
)
def create_message(
    task_id: int,
    payload: ChatMessageCreate,
    session: Session = Depends(get_session),
) -> ChatMessageRead:
    _get_task_or_404(session, task_id)
    # Phase 2는 사용자 메시지만 저장한다(assistant 응답·Suggestion 생성은 Phase 3).
    message = ChatMessage(task_id=task_id, role=ChatRole.user, content=payload.content)
    session.add(message)
    session.commit()
    session.refresh(message)
    return ChatMessageRead.model_validate(message, from_attributes=True)


@router.get("/tasks/{task_id}/messages", response_model=list[ChatMessageRead])
def list_messages(
    task_id: int,
    session: Session = Depends(get_session),
) -> list[ChatMessageRead]:
    _get_task_or_404(session, task_id)
    messages = session.scalars(
        select(ChatMessage).where(ChatMessage.task_id == task_id).order_by(ChatMessage.id)
    ).all()
    return [ChatMessageRead.model_validate(m, from_attributes=True) for m in messages]
