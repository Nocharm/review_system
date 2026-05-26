"""협업 모델 영속화 테스트."""

from sqlmodel import Session, select

from app.models import (
    Anchor,
    Block,
    ChatMessage,
    ChatRole,
    Comment,
    Document,
    Role,
    Section,
    Task,
)


def test_collaboration_entities_persist_and_link(session: Session) -> None:
    doc = Document()
    session.add(doc)
    session.flush()
    block = Block(document_id=doc.id, section=Section.reason, html="<p>사유</p>", order=0)
    session.add(block)
    session.flush()

    anchor = Anchor(document_id=doc.id, block_id=block.id)
    session.add(anchor)
    session.flush()
    comment = Comment(
        document_id=doc.id,
        block_id=block.id,
        anchor_id=anchor.id,
        author_role=Role.reviewer,
        body="예산 근거 보강 필요",
    )
    session.add(comment)
    session.flush()
    task = Task(
        document_id=doc.id, comment_id=comment.id, block_id=block.id, title="예산 근거 보강"
    )
    session.add(task)
    session.flush()
    session.add(ChatMessage(task_id=task.id, role=ChatRole.user, content="반영해줘"))
    session.commit()

    loaded_comment = session.get(Comment, comment.id)
    assert loaded_comment.author_role == Role.reviewer
    assert loaded_comment.status.value == "open"
    assert loaded_comment.resolved_at is None

    tasks = session.scalars(select(Task).where(Task.document_id == doc.id)).all()
    assert len(tasks) == 1
    assert tasks[0].comment_id == comment.id
    assert tasks[0].resolved_by is None

    messages = session.scalars(select(ChatMessage).where(ChatMessage.task_id == task.id)).all()
    assert [m.content for m in messages] == ["반영해줘"]
    assert messages[0].role.value == "user"


def test_suggestion_persists(session: Session) -> None:
    from app.models import (
        Block,
        Document,
        Section,
        Suggestion,
        SuggestionStatus,
        Task,
    )

    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)
    block = Block(document_id=doc.id, section=Section.purpose, html="<p>old</p>")
    session.add(block)
    session.commit()
    session.refresh(block)
    task = Task(document_id=doc.id, block_id=block.id, title="보강 필요")
    session.add(task)
    session.commit()
    session.refresh(task)

    suggestion = Suggestion(
        task_id=task.id,
        block_id=block.id,
        before_html="<p>old</p>",
        after_html="<p>new</p>",
        diff_html="<del><p>old</p></del><ins><p>new</p></ins>",
    )
    session.add(suggestion)
    session.commit()
    session.refresh(suggestion)

    assert suggestion.id is not None
    assert suggestion.status == SuggestionStatus.pending
    assert suggestion.created_at is not None


def test_workflow_event_persists(session: Session) -> None:
    from app.models import (
        Document,
        Role,
        Stage,
        WorkflowEvent,
        WorkflowEventType,
    )

    doc = Document()
    session.add(doc)
    session.commit()
    session.refresh(doc)

    event = WorkflowEvent(
        document_id=doc.id,
        event_type=WorkflowEventType.submit,
        actor_role=Role.drafter,
        from_stage=Stage.draft,
        to_stage=Stage.review,
    )
    session.add(event)
    session.commit()
    session.refresh(event)

    assert event.id is not None
    assert event.reason is None
    assert event.created_at is not None
