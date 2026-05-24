"""저장·diff·docx가 공유하는 허용 태그 기준으로 블록 HTML을 새니타이즈."""

import nh3

# 편집기·새니타이즈·docx 매핑이 공유하는 단일 허용 태그 집합.
ALLOWED_TAGS: set[str] = {"p", "strong", "em", "ul", "ol", "li", "br"}


def sanitize_html(html: str) -> str:
    """허용 태그만 남기고 속성/스크립트를 제거한 HTML을 반환."""
    return nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes={},  # 어떤 태그에도 속성 미허용
        clean_content_tags={"script", "style"},  # 콘텐츠까지 완전 제거 (XSS 방어 명시)
    )
