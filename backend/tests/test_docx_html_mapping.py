"""제한 HTML을 docx 단락/run/목록으로 매핑하는 단위 테스트."""

import docx

from app.docx.html_to_docx import apply_html


def _new_docx() -> docx.document.Document:
    return docx.Document()


def test_plain_paragraph() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>hello</p>")
    texts = [p.text for p in doc.paragraphs if p.text]
    assert texts == ["hello"]


def test_strong_run_is_bold() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>plain <strong>bold</strong></p>")
    p = next(p for p in doc.paragraphs if p.text)
    assert [r.text for r in p.runs] == ["plain ", "bold"]
    assert [bool(r.bold) for r in p.runs] == [False, True]


def test_em_run_is_italic() -> None:
    doc = _new_docx()
    apply_html(doc, "<p><em>x</em></p>")
    p = next(p for p in doc.paragraphs if p.text)
    assert p.runs[0].italic is True


def test_br_inserts_line_break() -> None:
    doc = _new_docx()
    apply_html(doc, "<p>line1<br>line2</p>")
    p = next(p for p in doc.paragraphs if "line1" in p.text and "line2" in p.text)
    # python-docx에는 line break 헬퍼 API가 없으므로 XML에서 <w:br/>을 직접 찾는다.
    breaks = p._p.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}br")
    assert len(breaks) == 1


def test_ul_li_becomes_bullet_paragraphs() -> None:
    doc = _new_docx()
    apply_html(doc, "<ul><li>a</li><li>b</li></ul>")
    bullets = [p for p in doc.paragraphs if p.style.name == "List Bullet"]
    assert [p.text for p in bullets] == ["a", "b"]


def test_ol_li_becomes_number_paragraphs() -> None:
    doc = _new_docx()
    apply_html(doc, "<ol><li>x</li></ol>")
    numbers = [p for p in doc.paragraphs if p.style.name == "List Number"]
    assert [p.text for p in numbers] == ["x"]


def test_empty_html_adds_nothing() -> None:
    doc = _new_docx()
    before = len(doc.paragraphs)
    apply_html(doc, "")
    assert len(doc.paragraphs) == before


def test_whitespace_between_block_tags_ignored() -> None:
    """<ul>...\\n  <li>...의 인터블록 공백/개행은 스퓨리어스 단락을 만들지 않는다."""
    doc = _new_docx()
    apply_html(doc, "<ul>\n  <li>a</li>\n  <li>b</li>\n</ul>")
    paragraphs = [p for p in doc.paragraphs if p.text]
    assert [p.text for p in paragraphs] == ["a", "b"]


def test_inline_space_between_strong_and_em_preserved() -> None:
    """<strong>x</strong> <em>y</em> 사이의 단일 공백은 별도 run으로 보존된다."""
    doc = _new_docx()
    apply_html(doc, "<p><strong>x</strong> <em>y</em></p>")
    p = next(p for p in doc.paragraphs if p.text)
    assert [r.text for r in p.runs] == ["x", " ", "y"]
    assert p.runs[0].bold is True
    assert p.runs[2].italic is True
