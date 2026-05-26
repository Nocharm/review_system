"""제한 HTML(p/strong/em/ul/ol/li/br)을 python-docx 문서에 매핑."""

from html.parser import HTMLParser

from docx.document import Document as DocxDocument


class _HtmlToDocxParser(HTMLParser):
    """HTML 토큰을 받아 paragraph/run을 docx에 누적한다 — 허용 외 태그는 무시(이미 새니타이즈됨 전제)."""

    def __init__(self, doc: DocxDocument) -> None:
        super().__init__(convert_charrefs=True)
        self._doc = doc
        self._paragraph = None
        self._bold = 0  # 중첩 허용을 위한 카운터
        self._italic = 0
        self._list_style: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "p":
            self._paragraph = self._doc.add_paragraph()
        elif tag == "strong":
            self._bold += 1
        elif tag == "em":
            self._italic += 1
        elif tag == "br":
            if self._paragraph is None:
                self._paragraph = self._doc.add_paragraph()
            self._paragraph.add_run().add_break()
        elif tag == "ul":
            self._list_style = "List Bullet"
        elif tag == "ol":
            self._list_style = "List Number"
        elif tag == "li":
            self._paragraph = self._doc.add_paragraph(style=self._list_style or "List Bullet")

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self._paragraph = None
        elif tag == "strong":
            self._bold = max(0, self._bold - 1)
        elif tag == "em":
            self._italic = max(0, self._italic - 1)
        elif tag in ("ul", "ol"):
            self._list_style = None
        elif tag == "li":
            self._paragraph = None

    def handle_data(self, data: str) -> None:
        if not data:
            return
        if self._paragraph is None:
            # 새니타이즈 후 정상 입력엔 없지만 방어적으로 단락을 생성한다.
            self._paragraph = self._doc.add_paragraph()
        run = self._paragraph.add_run(data)
        if self._bold > 0:
            run.bold = True
        if self._italic > 0:
            run.italic = True


def apply_html(doc: DocxDocument, html: str) -> None:
    """HTML을 파싱해 doc 끝에 paragraph/run을 추가한다."""
    parser = _HtmlToDocxParser(doc)
    parser.feed(html)
