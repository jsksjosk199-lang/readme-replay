"""Compare the Node summary preview with the CLI's byte-oriented parser."""

from io import BytesIO
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PARSE = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/replay.py"))["node_test_summary"]
PREVIEW = ROOT / "docs/node-test-summary/summary.js"


def footer(marker="ℹ", passed=3, failed=0, cancelled=0, skipped=0, todo=0, duration="159.8322"):
    total = passed + failed + cancelled + skipped + todo
    rows = (f"tests {total}", "suites 0", f"pass {passed}", f"fail {failed}",
            f"cancelled {cancelled}", f"skipped {skipped}", f"todo {todo}", f"duration_ms {duration}")
    return "".join(f"{marker} {row}\n" for row in rows)


@unittest.skipUnless(shutil.which("node"), "preview parity requires Node")
class NodePreviewTests(unittest.TestCase):
    def preview(self, cases):
        code = """
            const check = require(process.argv[1]);
            const cases = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
            process.stdout.write(JSON.stringify(cases.map(row => check(...row))));
        """
        return json.loads(subprocess.check_output(
            ["node", "-e", code, str(PREVIEW)],
            input=json.dumps(cases).encode("ascii"), timeout=35,
        ))

    def compare(self, cases):
        for (raw, minimum, nonzero), result in zip(cases, self.preview(cases), strict=True):
            with self.subTest(raw=raw[-180:], minimum=minimum, nonzero=nonzero):
                counts = PARSE(BytesIO(raw.encode()))
                self.assertEqual(result.get("counts"), counts)
                self.assertEqual(result["minimum"], int(minimum))
                if nonzero:
                    status = "nonzero_exit"
                elif counts is None:
                    status = "invalid_node_summary"
                elif counts["pass"] < int(minimum) or counts["fail"] or counts["cancelled"]:
                    status = "node_check_failed"
                else:
                    status = "pass"
                self.assertEqual(result["status"], status)

    def test_threshold_and_exit_are_independent(self):
        self.compare([(footer(marker, *values), str(minimum), nonzero)
                      for marker in ("ℹ", "#")
                      for values in [(0,), (3,), (47,), (48,), (1, 0, 0, 1, 1),
                                     (4, 1), (4, 0, 1), (999999999,)]
                      for minimum in (1, 3, 4, 47, 48, 999999999)
                      for nonzero in (True, False)])

    def test_file_and_named_test_can_have_the_same_footer_counts(self):
        # Node 24.24.0, default process isolation. Only the second ran ready.
        missed = "✔ app.test.cjs (10ms)\n" + footer(passed=1, duration="295.5686")
        hit = "ready-body-ok\n✔ ready (1ms)\n" + footer(passed=1, duration="294.4544")
        self.compare([(text, str(minimum), False)
                      for text in (missed, hit) for minimum in (1, 2)])
        self.assertEqual(PARSE(BytesIO(missed.encode())), PARSE(BytesIO(hit.encode())))

    def test_passing_count_with_omissions_still_needs_review(self):
        # Three passes can include a substitute for a required test.
        cases = [
            (footer("#", passed=3), "3", False),
            (footer("#", passed=3, skipped=1), "3", False),
            (footer(passed=3, todo=1), "3", False),
            (footer(passed=3, todo=1, skipped=1), "3", False),
            (footer(passed=3, skipped=1), "4", False),
            (footer(passed=3, skipped=1), "3", True),
            ("unrecognized output", "3", False),
        ]
        replies = self.preview(cases)
        self.assertEqual([item["reviewOmissions"] for item in replies],
                         [False, True, True, True, False, False, False])
        self.compare(cases)

    def test_field_order_spacing_and_end_of_output(self):
        text = footer("#")
        rows = [
            "", "tests 3", text.rstrip(), text + "\n\n", "npm test\n" + text,
            text + text, text + "exit 0\n", text + " ", text.replace("\n", "\r\n"),
            text.replace("tests 3", "tests 0"), text.replace("# todo 0", "ℹ todo 0"),
            text.replace("pass 3", "pass 03"), text.replace("fail 0", "fail  0"),
            text.replace("cancelled 0", "cancelled -1"), text.replace("3\n", "３\n"),
            text.replace("159.8322", "-1"), text.replace("159.8322", "1e3"),
            text.replace("159.8322", "12"), text.replace("159.8322", "0.004"),
            text.replace("# skipped 0\n", ""), text.split("# duration")[0],
            text.replace("\n", "\n\n"), "\x1b[31m" + text + "\x1b[0m",
            "文" * 22000 + "\n" + text, "a" * 65536 + text,
            text.replace("159.8322", "1" * 65536),
        ]
        self.compare([(raw, "1", nonzero) for raw in rows for nonzero in (False, True)])

    def test_ui_limits_and_no_echo(self):
        text = "not part of a footer\n" + footer()
        wrong = ["", "0", "00", "03", "3 ", " 1", "-2", "1.0", "3e4", "1000000000"]
        replies = self.preview([(text, n, False) for n in wrong] + [
            ("a" * 262144, "1", False), ("a" * 262145, "1", False),
            ("读" * 88000, "1", False), ("\udfff", "1", False), (text, "3", False),
        ])
        self.assertTrue(all(r.get("error") == "minimum" for r in replies[:-5]))
        self.assertEqual(replies[-5]["status"], "invalid_node_summary")
        self.assertEqual([r["error"] for r in replies[-4:-1]], ["size", "size", "unicode"])
        self.assertEqual(replies[-1]["status"], "pass")
        self.assertNotIn("not part of a footer", json.dumps(replies))


if __name__ == "__main__":
    unittest.main()
