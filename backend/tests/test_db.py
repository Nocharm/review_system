"""Database session smoke test."""

from sqlmodel import Session

from app.db import get_session


def test_get_session_yields_session() -> None:
    gen = get_session()
    session = next(gen)
    assert isinstance(session, Session)
    gen.close()
