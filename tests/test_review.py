"""Contract checks for the full book, model response and review surface."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from zipfile import ZipFile

from yakubun.__main__ import main
from yakubun.review import compare, load_candidate, prepare, read_epub

DATA = Path(__file__).resolve().parents[1] / "examples"
EPUB = DATA / "tuesday.epub"
RU = DATA / "tuesday.ru.json"


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.source = read_epub(EPUB)
        self.candidate = self.work / "draft.json"
        self.report = self.work / "reader.html"

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([str(a) for a in args])

    def test_demo(self):
        self.assertEqual(self.run_cli("review", EPUB, RU, "-o", self.report), 0)
        page = self.report.read_text(encoding="utf-8")
        self.assertIn("Two green ticks", page)
        self.assertIn("Две зелёные галочки", page)
        self.assertEqual(page.count("<pre"), 3)
        self.assertEqual(page.count("<section "), 37)
        self.assertEqual(page.count("Заметка редактора"), 4)
        self.assertIn("default-src 'none'", page)

    def test_prepare_and_partial_result(self):
        self.assertEqual(self.run_cli("prepare", EPUB, "-o", self.candidate), 0)
        packet = json.loads(self.candidate.read_text(encoding="utf-8"))
        self.assertEqual(len(packet["translations"]), 34)
        self.assertNotIn("2.6", packet["translations"])
        self.assertIn("except TimeoutError", packet["source"]["2.6"]["text"])
        self.assertEqual(self.run_cli("review", EPUB, self.candidate, "-o", self.report), 1)
        self.assertIn("missing translation", self.report.read_text(encoding="utf-8"))

    def test_malformed_responses(self):
        packet = prepare(self.source, "ru")
        for diff in ({"source_id":"wrong"}, {"translations":{"2.6":"changed"}},
                     {"translations":{"1.1":None}}, {"notes":{"15.0":"unknown"}}):
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                self.candidate.write_text(json.dumps({**packet, **diff}))
                load_candidate(self.source, self.candidate)
        self.candidate.write_text('{"x":true, "x":false}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            load_candidate(self.source, self.candidate)

    def test_listing_changed_in_epub(self):
        changed = self.work / "changed.epub"
        with ZipFile(EPUB) as original, ZipFile(changed, "w") as other:
            for name in original.namelist():
                data = original.read(name).replace(b"found job 42", b"found job 99")
                other.writestr(name, data)
        target, _, _ = load_candidate(self.source, changed)
        flags = {key:f for key, _, _, _, f in compare(self.source, target)}
        self.assertEqual(flags["4.4"], ["listing changed"])

    def test_escaped_content_and_no_overwrite(self):
        packet = json.loads(RU.read_text(encoding="utf-8"))
        packet["translations"]["1.1"] = "<script>sample</script>"
        packet["notes"]["2.1"] = "<img src=x>"
        self.candidate.write_text(json.dumps(packet))
        args = ("review", EPUB, self.candidate, "-o", self.report)
        self.assertEqual(self.run_cli(*args), 0)
        page = self.report.read_text(encoding="utf-8")
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;img src=x&gt;", page)
        self.assertEqual(self.run_cli(*args), 2)
        self.assertEqual(self.report.read_text(encoding="utf-8"), page)

    def test_alignment_and_warnings(self):
        for target in [self.source[:-1], [self.source[0][1:]] + self.source[1:]]:
            with self.assertRaises(ValueError):
                list(compare(self.source, target))
        en = [[("text", "Use `start` 2 times")]]
        ru = [[("text", "Вызовите `start()` 3 раза")]]
        self.assertEqual(next(compare(en, ru))[-1], ["inline code changed", "check numbers"])
