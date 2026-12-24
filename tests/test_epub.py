"""Small synthetic books for the EPUB reader."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from yakubun.epub import read_epub

CONTAINER = """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="Book/content.opf"/></rootfiles></container>"""
ITEM = '<item id="a" href="a.xhtml" media-type="application/xhtml+xml"/>'
REF = '<itemref idref="a"/>'


def html(body):
    return f'<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>'


class EpubTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fixture.epub"

    def book(self, items=ITEM, refs=REF, page=None, container=CONTAINER, **extra):
        with ZipFile(self.path, "w") as archive:
            archive.writestr("mimetype", "application/epub+zip")
            archive.writestr("META-INF/container.xml", container)
            archive.writestr("Book/content.opf", f'''
                <package xmlns="http://www.idpf.org/2007/opf">
                <manifest>{items}</manifest><spine>{refs}</spine></package>''')
            archive.writestr("Book/a.xhtml", page or html("<p>A</p>"), ZIP_DEFLATED)
            for name, text in extra.items():
                archive.writestr(name, text)

    def test_spine_order_and_filtering(self):
        self.book(ITEM + '''
            <item id="b" href="../B%20part.xhtml" media-type="application/xhtml+xml"/>
            <item id="c" href="c.xhtml" media-type="application/xhtml+xml"/>
            <item id="n" href="n.xhtml" properties="scripted nav" media-type="application/xhtml+xml"/>
            <item id="e" href="e.xhtml" media-type="application/xhtml+xml"/>''',
            '<itemref idref="n"/><itemref idref="b"/><itemref idref="c" linear="no"/>'
            '<itemref idref="e"/>' + REF,
            **{"B part.xhtml": html("<h6>B</h6>"), "Book/c.xhtml": html("<p>C</p>"),
               "Book/n.xhtml": html("<p>Nav</p>"), "Book/e.xhtml": html("<img/>")})
        self.assertEqual(read_epub(str(self.path)), [[("heading", "B")], [("text", "A")]])

    def test_mixed_content_and_exact_code(self):
        self.book(page=html("""
            <nav><h1>Contents</h1></nav><section><h2>One <i>step</i></h2>
            <p>  Use <b>this </b> <code>f(1,  2)</code>.<br/>Готово!</p>
            <ul><li>Outer<ul><li>Inner</li></ul> Tail</li><li><p>Once</p></li></ul>
            <pre><code>\r\n\t<span>x</span> &lt; 5  \r\n\r\n</code></pre></section>"""))
        self.assertEqual(read_epub(self.path), [[
            ("heading", "One step"), ("text", "Use this `f(1,  2)`. Готово!"),
            ("text", "Outer"), ("text", "Inner"), ("text", "Tail"),
            ("text", "Once"), ("code", "\n\tx < 5  \n\n"),
        ]])

    def test_invalid_or_empty_input(self):
        self.path.write_bytes(b"not an archive")
        with self.assertRaises(ValueError):
            read_epub(self.path)
        for args in [
            {"page": "<html>"}, {"page": html("<div/>")}, {"refs": ""},
            {"refs": '<itemref idref="unknown"/>'}, {"items": ITEM + ITEM},
            {"refs": REF + REF}, {"container": "<container/>"},
            {"container": CONTAINER.replace("<rootfiles>", '<rootfiles><rootfile full-path="b.opf"/>')},
            {"page": '<!DOCTYPE html [<!ENTITY x "x">]><html><body><p>&x;</p></body></html>'},
            {"page": html("<div>" * 110 + "<p>Hello</p>" + "</div>" * 110)},
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.book(**args)
                read_epub(self.path)

    def test_missing_and_nonlocal_documents(self):
        for href in ("missing.xhtml", "https://example.org/a", "/a.xhtml", "../../a.xhtml"):
            with self.subTest(href=href), self.assertRaises(ValueError):
                self.book(items=ITEM.replace("a.xhtml", href))
                read_epub(self.path)

    def test_resource_limits(self):
        self.book()
        for limit in ("_MAX_ARCHIVE", "_MAX_FILES", "_MAX_XML", "_MAX_TOTAL_XML"):
            with self.subTest(limit=limit), patch("yakubun.epub." + limit, 1):
                with self.assertRaises(ValueError):
                    read_epub(self.path)
