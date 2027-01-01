"""Check the zero-install comparison against the runner without executing examples."""
import io
import json
from pathlib import Path
import random
import runpy
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/replay.py"))
SCRIPT = ROOT / "docs/try/check.js"


@unittest.skipUnless(shutil.which("node"), "Node is required for browser checks")
class LinePreview(unittest.TestCase):
    def compare(self, examples):
        code = """
        const check = require(process.argv[1]);
        const list = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
        process.stdout.write(JSON.stringify(list.map(values=>check(...values))));
        """
        return json.loads(subprocess.check_output(
            ["node", "-e", code, str(SCRIPT)], input=json.dumps(examples).encode(), timeout=30))

    def test_text_preview_and_python_choose_the_same_status(self):
        samples = [
            ["already", "ready", False], ["count=30\n", "count=3", False],
            ["ok\r\ncherry\r\n", "cherry", False], ["ready", "ready", True],
            ["a" * 65536 + "done\ndone\n", "done", False],
            ["a" * 65535 + "\n猫\n", "猫", False], ["one\rtwo\n", "two", False],
            ["✓\n checked \r\n", " checked ", False], ["ready\r", "ready", False],
            ["", "abc", False], ["\x1b[33myellow\x1b[0m", "yellow", False],
        ]
        rng = random.Random(194)
        for _ in range(350):
            text = rng.choice(["1", "OK", "α", "🏃", "a b", "猫", " ready "])
            variants = [text, " " + text, text + "!", text + "\r", " ", "xx", text.upper(), ""]
            sample = "".join(rng.choice(variants) + rng.choice(["\r\n", "\n"]) for _ in range(rng.randrange(8)))
            samples.append([sample + rng.choice(variants), text, rng.randrange(4) == 0])
        results = self.compare(samples)
        self.assertEqual(len(results), len(samples))
        for (output, text, nonzero), result in zip(samples, results):
            stream = io.BytesIO(output.encode())
            position = RUNNER["matching_line"](stream, text)
            stream.seek(0)
            contains = not RUNNER["missing_literals"](stream, [text])
            def status(matches):
                if nonzero:
                    return "nonzero_exit"
                return "pass" if matches else "missing_expected_stdout"
            self.assertEqual(result, {"contains": status(contains), "exact": status(position is not None),
                                      "line": position})

    def test_preview_rejects_over_limit_or_invalid_samples(self):
        invalid = [["x", ""], ["abc", "  "], ["a", "a\r"], ["a", "a\nb"], ["s", "\x00"],
                   ["valid", "\ud800"], ["\ud800", "x"], ["猫" * 90000, "x"], ["", "x" * 16385]]
        self.assertEqual([r["error"] for r in self.compare(invalid)],
                         ["line"] * 5 + ["encoding", "encoding", "size", "length"])
        result, = self.compare([["a" * 262144, "a" * 16384]])
        self.assertEqual(result["exact"], "missing_expected_stdout")
        self.assertEqual(result["contains"], "pass")


if __name__ == "__main__":
    unittest.main()
