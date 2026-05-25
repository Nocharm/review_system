"""모델 공용 유틸 — UTC 타임스탬프 생성."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
