"""AI diff 라우터: 제안 생성(LLM 호출)·목록. 수락/거절은 후속 태스크에서 추가."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.collaboration import _get_task_or_404
from app.api.suggestion_schemas import SuggestionRead
from app.db import get_session
from app.html.diff import build_diff_html
from app.html.sanitize import sanitize_html
from app.llm.factory import get_provider
from app.models import Block, ChatMessage, ChatRole, Comment, Suggestion

router = APIRouter(tags=["suggestions"])


@router.post(
    "/tasks/{task_id}/suggestions",
    status_code=status.HTTP_201_CREATED,
    response_model=SuggestionRead,
)
def create_suggestion(
    task_id: int,
    session: Session = Depends(get_session),
) -> SuggestionRead:
    task = _get_task_or_404(session, task_id)
    block = session.get(Block, task.block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="block not found")

    # 컨텍스트: 원본 코멘트 + 작업별 user 챗 메시지(생성 시점 DB 상태에서 결정론적으로 구성).
    context_parts: list[str] = []
    if task.comment_id is not None:
        comment = session.get(Comment, task.comment_id)
        if comment is not None:
            context_parts.append(comment.body)
    user_messages = session.scalars(
        select(ChatMessage)
        .where(ChatMessage.task_id == task_id, ChatMessage.role == ChatRole.user)
        .order_by(ChatMessage.id)
    ).all()
    context_parts.extend(m.content for m in user_messages)
    task_context = "\n".join(context_parts)

    draft = get_provider().generate_suggestion(original_html=block.html, task_context=task_context)
    after_html = sanitize_html(draft.after_html)  # 저장 전 새니타이즈(보안 경계)
    diff_html = build_diff_html(block.html, after_html)

    suggestion = Suggestion(
        task_id=task_id,
        block_id=block.id,
        before_html=block.html,
        after_html=after_html,
        diff_html=diff_html,
    )
    session.add(suggestion)
    # assistant 응답을 챗 로그에 함께 저장(Phase 3에서 assistant 메시지 도입).
    session.add(
        ChatMessage(task_id=task_id, role=ChatRole.assistant, content=draft.assistant_reply)
    )
    session.commit()
    session.refresh(suggestion)
    return SuggestionRead.model_validate(suggestion, from_attributes=True)


@router.get("/tasks/{task_id}/suggestions", response_model=list[SuggestionRead])
def list_suggestions(
    task_id: int,
    session: Session = Depends(get_session),
) -> list[SuggestionRead]:
    _get_task_or_404(session, task_id)
    suggestions = session.scalars(
        select(Suggestion).where(Suggestion.task_id == task_id).order_by(Suggestion.id)
    ).all()
    return [SuggestionRead.model_validate(s, from_attributes=True) for s in suggestions]
