"""build_diff_html 단어 단위 diff 테스트."""

from app.html.diff import build_diff_html


def test_diff_pure_insertion_from_empty() -> None:
    assert build_diff_html("", "<p>hello</p>") == "<ins><p>hello</p></ins>"


def test_diff_inserts_word_in_middle() -> None:
    out = build_diff_html("<p>hello world</p>", "<p>hello brave world</p>")
    assert out == "<p>hello <ins>brave </ins>world</p>"


def test_diff_marks_replacement() -> None:
    out = build_diff_html("<p>old</p>", "<p>new</p>")
    assert out == "<del><p>old</p></del><ins><p>new</p></ins>"


def test_diff_no_change_returns_original() -> None:
    assert build_diff_html("<p>same</p>", "<p>same</p>") == "<p>same</p>"
