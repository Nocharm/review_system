"""HTML sanitizer tests."""

from app.html.sanitize import sanitize_html


def test_keeps_allowed_tags() -> None:
    html = "<p>Hello <strong>world</strong> and <em>more</em></p>"
    assert sanitize_html(html) == html


def test_keeps_lists() -> None:
    html = "<ul><li>a</li><li>b</li></ul>"
    assert sanitize_html(html) == html


def test_strips_script_and_content() -> None:
    result = sanitize_html("<p>ok</p><script>alert(1)</script>")
    assert "script" not in result
    assert "alert" not in result
    assert result.strip() == "<p>ok</p>"  # script 본문이 통째로 제거됨을 명시적으로 보장


def test_strips_disallowed_attributes() -> None:
    result = sanitize_html('<p style="color:red" onclick="x()">hi</p>')
    assert "style" not in result
    assert "onclick" not in result
    assert "hi" in result


def test_strips_disallowed_tag_but_keeps_text() -> None:
    result = sanitize_html("<div><span>text</span></div>")
    assert "div" not in result
    assert "span" not in result
    assert "text" in result
