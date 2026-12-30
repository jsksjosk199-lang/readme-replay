"""Check ordered command comparisons without evaluating shell input."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / "docs/inspect"
LEXER = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/audit.py"))
SCANNER = runpy.run_path(str(ROOT / "skills/readme-replay/scripts/replay.py"))
TICKS = chr(96) * 3


def fence(text, tag="sh", padding=0):
    return "\n" * padding + f"{TICKS}{tag}\n{text}\n{TICKS}\n"


def checks(pairs):
    script = """
        const picker = require(process.argv[1]);
        const {compare} = require(process.argv[2]);
        const pairs = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
        const results = pairs.map(([a,b]) => {
          const pair = picker.compare(b, a);
          return compare(pair.earlier?.[0], pair.blocks[0]);
        });
        process.stdout.write(JSON.stringify(results));
    """
    p = subprocess.run(["node", "-e", script, str(PREVIEW / "fences.js"), str(PREVIEW / "steps.js")],
                       input=json.dumps(pairs).encode("ascii"), capture_output=True, timeout=30)
    if p.returncode:
        raise AssertionError(p.stderr.decode("utf-8", "replace")[:750])
    return json.loads(p.stdout)


@unittest.skipUnless(shutil.which("node"), "preview tests require Node.js")
class OrderedSteps(unittest.TestCase):
    def test_three_steps_swapped_then_corrected_with_translated_comments(self):
        reference = fence("sample scan\nsample preview # read\nsample apply", "bash", 3)
        swapped = fence("sample scan\nsample apply\nsample preview # 预览", padding=1)
        corrected = fence("sample scan\nsample preview # 预览\nsample apply", padding=1)
        changed, same = checks([[reference, swapped], [reference, corrected]])
        self.assertEqual(changed, {"kind": "different", "step": 2, "token": 2,
                                   "earlierLine": 6, "currentLine": 4})
        self.assertEqual(same, {"kind": "same", "count": 3})

    def test_missing_step_on_either_side_has_no_invented_line(self):
        left = fence("tool run\n# note\n\ntool run")
        right = fence("tool run")
        first, last = checks([[left, right], [right, left]])
        self.assertEqual(first, {"kind": "different", "step": 2, "token": None,
                                 "earlierLine": 5, "currentLine": None})
        self.assertEqual(last, {"kind": "different", "step": 2, "token": None,
                                "earlierLine": None, "currentLine": 5})

    def test_literal_words_follow_the_python_inventory_reader(self):
        # Expected equality comes from the same lexer as compare_readmes.py.
        variants = ["demo", "demo ''", 'demo ""', "demo a", "demo 'a' # translated",
                    "demo 'x#y'", "demo x#y", "demo x #y", r"demo one\ two",
                    "demo 'one two'", 'demo "one two"', r'demo "\$x"', "demo '$x'",
                    "demo '☕ 茶'", "demo 'a|b'", 'demo "a|b"', r"demo x\#y",
                    r'demo "a\b"', "demo a b", "demo # comment", "demo a --next",
                    "demo a ''", "demo a\tb", "demo a' b'", "demo '\"'", "other a"]
        cases = []
        expected = []
        for left in variants:
            for right in variants:
                a, b = [LEXER["direct_argv"](s, {})[0] for s in (left, right)]
                cases.append([fence(left), fence(right)])
                token = next((i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), min(len(a), len(b)) + 1)
                expected.append({"kind": "same", "count": 1} if a == b else
                                {"kind": "different", "step": 1, "token": token,
                                 "earlierLine": 2, "currentLine": 2})
        self.assertEqual(checks(cases), expected)

    def test_reject_partial_input_even_if_an_earlier_line_differs(self):
        rejected = ["demo $VALUE", "demo | cat", "demo > tmp", "demo && true", "demo *",
                    "demo 'unclosed", "demo \\", "$ demo", "if true", "demo $(date)",
                    "demo `date`", "demo ~", "demo [a]", "demo a; demo b", "A=1 demo", "demo \x07"]
        data = checks([[fence("a\nb"), fence("z\n" + line)] for line in rejected])
        for outcome in data:
            self.assertEqual(outcome, {"kind": "incomplete", "side": "current", "line": 3})

    def test_unavailable_inputs_never_match(self):
        one = fence("tool test")
        cases = [fence("# comment only"), "inline", fence("tool test", "shell-session"),
                 fence("tool test", "pwsh"), fence("tool test", "python"),
                 fence("tool test", "bash {1}"), TICKS + "sh\ntool test"]
        for old in (True, False):
            results = checks([[bad, one] if old else [one, bad] for bad in cases])
            for data in results:
                self.assertEqual(data["kind"], "incomplete")
                self.assertEqual(data["side"], "earlier" if old else "current")

    def test_line_numbers_and_summary_contain_no_user_values(self):
        source = fence("tool PRIVATE_MARKER", "bash", padding=2).replace("\n", "\r\n")
        target = "\ufeff" + fence("tool 'PRIVATE_MARKER' extra", "shell", padding=4)
        result, = checks([[source, target]])
        self.assertNotIn("PRIVATE_MARKER", json.dumps(result))
        for key, doc in (("earlierLine", source), ("currentLine", target.removeprefix("\ufeff"))):
            expected, = list(SCANNER["scan_markdown"](doc))
            self.assertEqual(result[key], expected.first_line)
        self.assertEqual(result["token"], 3)

    def test_step_limit(self):
        largest = "tool ok\n" * 10000
        left = fence(largest)
        ok, too_many = checks([[left, left], [left, fence(largest + "tool more")]])
        self.assertEqual(ok, {"kind": "same", "count": 10000})
        self.assertEqual(too_many, {"kind": "incomplete", "side": "current", "line": 10002})


if __name__ == "__main__":
    unittest.main()
