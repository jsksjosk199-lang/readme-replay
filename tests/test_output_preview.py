"""Compare the optional browser text preview with the released CLI rules."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/replay.py"))
PREVIEW = ROOT / "docs/output-preview.js"


@unittest.skipUnless(shutil.which("node"), "the text preview tests use Node.js")
class OutputPreviewTests(unittest.TestCase):
    def preview(self, cases):
        script = """
            const check = require(process.argv[1]);
            const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
            process.stdout.write(JSON.stringify(cases.map(pair => check(...pair))));
        """
        output = subprocess.check_output(
            ["node", "-e", script, str(PREVIEW)],
            input=json.dumps(cases).encode("ascii"), timeout=15,
        )
        return json.loads(output)

    def test_matches_and_missing_positions_agree_with_runner(self):
        cases = [
            ("ready", "ready\ntotal=3"),
            ("total=3 ready", "ready\r\ntotal=3\r\n"),
            ("", "one\ntwo\nthree"),
            ("already!", "ready\nReady"),
            ("status=not ready\ntotal=30 items", "ready\ntotal=3"),
            ("status=not ready\ntotal=30 items", "status=ready\ntotal=3 items"),
            (" 一 二 \n🍎", " 一 \n 二 \n🍎\n"),
            ("ready\n中文", 'ready\n中文\n"\\quoted"'),
            ("<b>0</b>", "<b>\n0\n</b>"),
            ("x" * 65535 + "ready", "ready\nother"),
            ("x", "x\ny\nz"),
            ("x", "x\n" + "b" * (16384 - len('["x",""]'))),
            ("", "\n".join(f"check{i}" for i in range(32))),
        ]
        for (stdout, lines), result in zip(cases, self.preview(cases), strict=True):
            with self.subTest(lines=lines[:32]):
                items = RUNNER["parse_expect_all"](result["json"])
                self.assertEqual(items, lines.splitlines())
                self.assertEqual(result["total"], len(items))
                self.assertEqual(result["missing"],
                                 RUNNER["missing_literals"](BytesIO(stdout.encode()), items))

    def test_invalid_lists_are_rejected_by_both(self):
        bad = [["one"], ["a", "a"], ["a", "\u3000"], ["a", "\x1c"], ["x", ""],
               ["a", "中" * 5460], ["a", "\ud800"], [str(i) for i in range(33)]]
        cases = [("", "\n".join(lines) + "\n") for lines in bad]
        for items, result in zip(bad, self.preview(cases), strict=True):
            with self.subTest(items=len(items)):
                self.assertIn("error", result)
                self.assertNotIn("json", result)
                with self.assertRaises(argparse.ArgumentTypeError):
                    RUNNER["parse_expect_all"](json.dumps(items, ensure_ascii=False, separators=(",", ":")))

    def test_retry_example_keeps_whole_output_and_record_checks_separate(self):
        script = "process.stdout.write(JSON.stringify(require(process.argv[1]).attempts))"
        samples = json.loads(subprocess.check_output(
            ["node", "-e", script, str(PREVIEW)], timeout=15))
        self.assertEqual([s["key"] for s in samples], ["split", "first", "last", "runs"])
        self.assertEqual([s["hits"] for s in samples], [[], ["A"], ["B"], ["R1/B"]])
        self.assertEqual([s["target"] for s in samples], ["B", "B", "B", "R2/B"])
        self.assertEqual([s["target"] in s["hits"] for s in samples], [False, False, True, False])
        items = ["status=ready", "total=3 items"]
        cases = [(s["log"], "\n".join(items)) for s in samples]
        for sample, result in zip(samples, self.preview(cases), strict=True):
            self.assertEqual(result["missing"], [])
            self.assertEqual(RUNNER["missing_literals"](
                BytesIO(sample["log"].encode()), items), [])
            qualifying = [row.split()[0] for row in sample["log"].splitlines()
                          if row.partition(" ")[2] == "status=ready total=3 items"]
            self.assertEqual(qualifying, sample["hits"])
        reused = samples[-1]["log"]
        self.assertEqual(reused, "R1/B status=ready total=3 items\nR2/B status=failed total=3 items")
        self.assertEqual(RUNNER["missing_literals"](
            BytesIO(reused.encode()), ["R2/B", *items]), [])

    def test_large_output_is_rejected_without_truncation(self):
        response = self.preview([("a" * 262145, "a\nb")])
        self.assertEqual(response, [{"error": "sample"}])

    def test_link_report_needs_both_results_from_the_reviewed_fixture(self):
        script = "process.stdout.write(JSON.stringify(require(process.argv[1]).linkCases))"
        samples = json.loads(subprocess.check_output(
            ["node", "-e", script, str(PREVIEW)], timeout=15))
        self.assertEqual([s["key"] for s in samples], ["original", "restored", "broken", "both", "filename"])
        reports = self.preview([(s["stdout"], s["required"]) for s in samples])
        self.assertEqual([r["missing"] for r in reports], [[], [2], [1], [1, 2], []])
        for sample, result in zip(samples, reports, strict=True):
            parts = RUNNER["parse_expect_all"](result["json"])
            self.assertEqual(parts, ["New problems: 0.", "Possible retargets: 1."])
            self.assertEqual(result["missing"], RUNNER["missing_literals"](
                BytesIO(sample["stdout"].encode()), parts))
        self.assertIn("Possible retargets: 1.", samples[2]["stdout"])
        self.assertEqual(
            samples[3]["stdout"],
            "New problems: 1. No longer reported: 0. Possible retargets: 0.",
        )
        self.assertIn("missing docs/New problems: 0.md", samples[-1]["stdout"])
        self.assertEqual(samples[-1]["stdout"].splitlines()[-1], samples[2]["stdout"])
        final = self.preview([(s["stdout"], s["required"], True) for s in samples])
        self.assertEqual([r["missing"] for r in final], [[], [2], [1], [1, 2], [1]])

    def test_last_line_retains_a_blank_final_record_and_full_input_limit(self):
        cases = [
            ("a b\nnone", [1, 2]),
            ("a\nb\n", [1]),
            ("a b\r\n", []),
            ("a b\n\n", [1, 2]),
            ("a b\r\n\r\n", [1, 2]),
            ("", [1, 2]),
            ("b only", [1]),
            ("b a", []),
        ]
        result = self.preview([(text, "a\nb", True) for text, _ in cases])
        self.assertEqual([x["missing"] for x in result], [miss for _, miss in cases])
        self.assertEqual(self.preview([("x" * 262144 + "\na b", "a\nb", True)]),
                         [{"error": "sample"}])


if __name__ == "__main__":
    unittest.main()
