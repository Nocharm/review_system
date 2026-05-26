"""문서 워크플로우/구조 enum."""

import enum


class Stage(str, enum.Enum):
    draft = "draft"
    review = "review"
    approved = "approved"


class DocStatus(str, enum.Enum):
    normal = "normal"
    rejected = "rejected"


class Section(str, enum.Enum):
    purpose = "purpose"  # 목적
    reason = "reason"  # 사유
    details = "details"  # 세부내용
    budget = "budget"  # 예산
    expected_effect = "expected_effect"  # 기대효과
    attachment = "attachment"  # 첨부


class ResolveStatus(str, enum.Enum):
    open = "open"
    resolved = "resolved"


class Role(str, enum.Enum):
    drafter = "drafter"
    reviewer = "reviewer"
    approver = "approver"


class ChatRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class SuggestionStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    stale = "stale"


class WorkflowEventType(str, enum.Enum):
    submit = "submit"
    approve = "approve"
    reject = "reject"
