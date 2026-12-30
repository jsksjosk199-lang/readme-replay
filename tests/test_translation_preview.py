"""Run the published Stashpad command lists through the same local parser as the page."""
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import unittest

DOCS = Path(__file__).resolve().parents[1] / "docs"


class Excerpts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.record = ""
        self.pairs = {"before": [], "after": []}
        self.released = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "template" and attributes.get("id") == "pair-released":
            self.released = True
        if tag == "textarea" and attributes.get("id") in {"pair-source", "pair-translation"}:
            self.record = "before"
        if tag == "a" and self.released:
            self.record = "after"
        if self.record:
            self.pairs[self.record].append("")

    def handle_data(self, data):
        if self.record:
            self.pairs[self.record][-1] += data

    def handle_endtag(self, tag):
        if tag == "template":
            self.released = False
        if tag in {"a", "textarea"}:
            self.record = ""


class TranslationPreview(unittest.TestCase):
    def setUp(self):
        parser = Excerpts()
        parser.feed((DOCS / "index.html").read_text(encoding="utf-8"))
        parser.close()
        self.pairs = parser.pairs

    def test_both_languages_have_three_commands_in_each_revision(self):
        for pair in self.pairs.values():
            self.assertEqual([len(text.splitlines()) for text in pair], [3, 3])
        before, after = self.pairs["before"], self.pairs["after"]
        self.assertEqual(before[0], after[0])
        self.assertEqual(before[1].splitlines()[1], "stashpad setup")
        self.assertEqual(after[1].splitlines()[1], "stashpad connect")
        self.assertEqual(after[0], after[1])

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_step_two_differs_only_before_the_fix(self):
        script = """
            const { compare } = require(process.argv[1]);
            const pairs = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
            const block = body => ({ body, line: 1, mode: "bash", why: "ready" });
            const results = pairs.map(pair => compare(...pair.map(block)));
            process.stdout.write(JSON.stringify(results));
        """
        process = subprocess.run(
            ["node", "-e", script, str(DOCS / "inspect/steps.js")], timeout=15, check=True,
            input=json.dumps([self.pairs["before"], self.pairs["after"]]), capture_output=True, text=True,
        )
        before, after = json.loads(process.stdout)
        self.assertEqual(before, {"kind": "different", "step": 2, "token": 2,
                                  "earlierLine": 2, "currentLine": 2})
        self.assertEqual(after, {"kind": "same", "count": 3})
