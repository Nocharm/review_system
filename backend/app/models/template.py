"""품의서 템플릿 1종: 머리말 7필드 + 본문 6섹션."""

from app.models.enums import Section

# (key, label) — 한국 품의서 관례 기준 7개.
DEFAULT_HEADER_FIELDS: list[tuple[str, str]] = [
    ("doc_number", "문서번호"),
    ("draft_date", "기안일"),
    ("drafter", "기안자"),
    ("department", "부서"),
    ("title", "제목"),
    ("effective_date", "시행일"),
    ("amount", "금액"),
]

# 본문 섹션 6개(순서 고정).
DEFAULT_SECTIONS: list[Section] = [
    Section.purpose,
    Section.reason,
    Section.details,
    Section.budget,
    Section.expected_effect,
    Section.attachment,
]

SECTION_LABELS: dict[Section, str] = {
    Section.purpose: "목적",
    Section.reason: "사유",
    Section.details: "세부내용",
    Section.budget: "예산",
    Section.expected_effect: "기대효과",
    Section.attachment: "첨부",
}
