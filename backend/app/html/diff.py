"""블록 전/후 HTML을 단어 단위로 비교해 <ins>/<del> 마킹된 diff HTML을 생성."""

import difflib
import re

# 공백 런 또는 비공백 토큰(태그·단어) 단위로 분할 — diff를 단어 경계에서 끊기 위함.
_TOKEN = re.compile(r"\s+|[^\s]+")


def _tokenize(html: str) -> list[str]:
    return _TOKEN.findall(html)


def build_diff_html(before_html: str, after_html: str) -> str:
    """before→after 의 단어 단위 diff를 <ins>(삽입)/<del>(삭제)로 표시한 HTML을 반환.

    백엔드가 결정론적으로 계산한다(같은 입력→같은 출력). 표시 전용이라
    저장되지 않으며, before/after는 이미 새니타이즈된 HTML을 전제로 한다.
    """
    before_tokens = _tokenize(before_html)
    after_tokens = _tokenize(after_html)
    matcher = difflib.SequenceMatcher(a=before_tokens, b=after_tokens, autojunk=False)
    parts: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            parts.append("".join(before_tokens[i1:i2]))
        elif tag == "delete":
            parts.append(f"<del>{''.join(before_tokens[i1:i2])}</del>")
        elif tag == "insert":
            parts.append(f"<ins>{''.join(after_tokens[j1:j2])}</ins>")
        elif tag == "replace":
            parts.append(f"<del>{''.join(before_tokens[i1:i2])}</del>")
            parts.append(f"<ins>{''.join(after_tokens[j1:j2])}</ins>")
    return "".join(parts)
