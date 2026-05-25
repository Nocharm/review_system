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
