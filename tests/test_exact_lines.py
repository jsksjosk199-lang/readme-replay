"""A full line is different from a substring, even when the process succeeds."""
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import subprocess
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"
TOOLS = runpy.run_path(str(RUNNER))
FENCE = chr(96) * 3


class OutputLineTest(unittest.TestCase):
    def test_whole_lines_are_matched_without_normalizing_content(self):
        match = TOOLS["matching_line"]
        for content, target, line in [
            (b"already\n", "ready", None),
            (b"token=30\n", "token=3", None),
            (b"ready \n ready\n", "ready", None),
            (b"ready \n ready\n", " ready", 2),
            (b"\nReady\nready\r\nready\n", "ready", 3),
            (b"\r\nready", "ready", 2),
            (b"ready\r", "ready", None),
            (b"ready\r\r\n", "ready", None),
            (b"ready\rthen\n", "ready", None),
            (b"old\x00ready\n", "ready", None),
            ("紫色\n猫 ✓\r\n".encode(), "猫 ✓", 2),
            (b"\xff\nOK\n", "OK", 2),
            (b"", "ready", None),
        ]:
            with self.subTest(content=content):
                self.assertEqual(match(BytesIO(content), target), line)

    def test_large_line_tail_cannot_pass_as_a_separate_line(self):
        match = TOOLS["matching_line"]

        class Limited(BytesIO):
            def readline(self, limit=-1):
                if not 1 <= limit <= 65536:
                    raise AssertionError("Do not buffer a whole log line")
                return super().readline(limit)

        for size in (65534, 65535, 65536, 65537, 131072, 2000001):
            with self.subTest(size=size):
                data = b"a" * size + b"done\r\n\nend\ndone"
                self.assertEqual(match(Limited(data), "done"), 4)
                self.assertIsNone(match(Limited(data), "one"))

    def test_one_nonblank_utf8_line(self):
        parse = TOOLS["parse_expect_line"]
        import argparse
        for bad in ("", " ", "\t", "a\nb", "a\r", "\x00", "\ud800", "漢" * 5462):
            with self.assertRaises(argparse.ArgumentTypeError):
                parse(bad)
        self.assertEqual(parse(" done "), " done ")
        self.assertEqual(len(parse("x" * 16384)), 16384)


class ContractTest(unittest.TestCase):
    def setUp(self):
        ctx = tempfile.TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        self.home = Path(ctx.name)
        self.repo = self.home / "sample"
        self.repo.mkdir()
        self.git("init", "--quiet", "-b", "main")
        self.review = self.home / "review.json"

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE).strip()

    def commit(self, contents):
        (self.repo / "README.md").write_text(contents, encoding="utf8", newline="\n")
        self.git("add", "README.md")
        self.git("-c", "user.name=Sample", "-c", "user.email=sample@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "Test case")
        return self.git("rev-parse", "HEAD")

    def cli(self, command, *args, code=0):
        r = subprocess.run(
            [sys.executable, "-I", "-B", str(RUNNER), command, "--repo", str(self.repo), *map(str, args)],
            cwd=self.home, encoding="utf8", capture_output=True, timeout=50)
        self.assertEqual(r.returncode, code, r.stderr[:500] + r.stdout[:200])
        return r

    def inspect(self, *flags):
        return json.loads(self.cli("inspect", *flags, "--save-review", self.review).stdout)

    def test_reviewed_shell_compares_two_commits_and_does_not_print_the_needle(self):
        def text(value):
            return f"## Quick start\n{FENCE}sh\necho banner\necho {value}\n{FENCE}\n"

        old = self.commit(text("already"))
        self.commit(text("ready"))
        self.inspect("--base", old)
        flags = ("--review", self.review, "--expect-line", "ready")
        result = self.cli("run", *flags)
        self.assertNotIn("ready", result.stdout)
        data = json.loads(result.stdout)
        self.assertEqual(data["check"], "expect-line")
        a, b = data["runs"].values()
        self.assertEqual([a["exit_code"], b["exit_code"]], [0, 0])
        self.assertEqual([a["status"], b["status"]], ["missing_expected_stdout", "pass"])
        self.assertEqual([a["matched_stdout_line"], b["matched_stdout_line"]], [None, 2])
        self.assertFalse(a["expected_stdout_matched"])
        self.assertTrue(b["expected_stdout_matched"])
        literal = self.cli("run", "--review", self.review, "--expect", "ready")
        self.assertEqual(json.loads(literal.stdout)["runs"]["base"]["status"], "pass")
        md = self.cli("run", *flags, "--format", "markdown").stdout
        self.assertIn("Exact stdout line", md)
        self.assertIn("line 2", md)
        self.assertNotIn("ready", md)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_exact_stdout_cannot_override_failure_or_match_stderr(self):
        self.commit(f"## Quick start\n{FENCE}sh\necho green\necho red >&2\nexit 7\n{FENCE}\n")
        self.inspect()
        for target, position in [("green", 1), ("red", None)]:
            r = self.cli("run", "--review", self.review, "--expect-line", target, code=1)
            item = json.loads(r.stdout)["runs"]["target"]
            self.assertEqual(item["status"], "nonzero_exit")
            self.assertEqual(item["matched_stdout_line"], position)

    def test_python_script_preserves_full_line_and_spaces(self):
        self.commit(f"## Quick start\n{FENCE}py\nprint(' count=3 ')\n{FENCE}\n")
        self.inspect("--python-example")
        for target, code in [("count=3", 1), (" count=3 ", 0), ("count=30", 1)]:
            result = self.cli("run", "--review", self.review, "--expect-line", target, code=code)
            self.assertEqual(json.loads(result.stdout)["runs"]["target"]["expected_stdout_matched"], code == 0)

    def test_invalid_output_flags_rejected_before_loading_repository(self):
        for flags in [("--expect-line", "  "), ("--expect-line", "a\nb"),
                      ("--expect-line", "a", "--expect", "a"),
                      ("--expect-line", "b", "--expect-line", "a"),
                      ("--expect-line", "b", "--exit-only"),
                      ("--expect-line", "b", "--min-node-passes", "1")]:
            with self.subTest(flags=flags):
                err = self.cli("run", "--review", "missing.json", *flags, code=2)
                self.assertIn("--expect-line", err.stderr)
                self.assertNotIn("No such file", err.stderr)
                self.assertFalse(err.stdout)
        self.assertFalse(self.cli("inspect", "--expect-line", "a", code=2).stdout)

    def test_transcript_is_a_separate_opt_in_and_requires_review_and_doctest(self):
        md = (f"## Quick start\n{FENCE}pycon\n>>> x = 2\n>>> x * 2\n4\n{FENCE}\n"
              f"{FENCE}python\nprint('regular')\n{FENCE}\n{FENCE}sh\necho shell\n{FENCE}\n")
        commit = self.commit(md)
        plain = json.loads(self.cli("inspect", "--python-example").stdout)
        self.assertEqual(plain["runs"]["target"]["lines"], [8, 8])
        self.assertEqual(json.loads(self.cli("inspect").stdout)["runs"]["target"]["lines"], [11, 11])
        self.cli("inspect", "--line", 4, "--python-example", code=2)
        self.cli("inspect", "--python-example", "--python-transcript", code=2)
        viewed = self.inspect("--python-transcript")
        item = viewed["runs"]["target"]
        self.assertEqual(item["fence_mode"], "python-transcript")
        self.assertEqual(item["shell"], "python")
        self.cli("run", "--ref", commit, "--digest", item["digest"], "--python-transcript",
                 "--min-doctests", "2", code=2)
        for flags in [("--exit-only",), ("--expect", "4"), ("--expect-line", "4"),
                      ("--min-node-passes", "1"), ("--min-doctests", "2", "--python-transcript")]:
            self.cli("run", "--review", self.review, *flags, code=2)
        self.cli("workflow", "--review", self.review, "--branch", "main", "--expect", "4", code=2)
        run = self.cli("run", "--review", self.review, "--min-doctests", 2)
        self.assertEqual(json.loads(run.stdout)["runs"]["target"]["doctests"],
                         {"attempted": 2, "failed": 0, "skipped": 0})
        self.assertNotIn("x * 2", run.stdout)

    def test_moved_python_console_matches_pycon_but_never_a_python_script(self):
        value = ">>> 2 + 2\n5\n"
        old = self.commit(f"{FENCE}python\n{value}{FENCE}\n{FENCE}PyCon\n{value}{FENCE}\n")
        self.commit(f"New guide\n\n~~~python-console\n{value}~~~\n")
        review = self.inspect("--python-transcript", "--line", 4, "--base", old)
        self.assertTrue(review["same_fence"])
        self.assertEqual(review["base_line"], 6)
        result = self.cli("run", "--review", self.review, "--min-doctests", 1, code=1)
        target = json.loads(result.stdout)["runs"]["target"]
        self.assertEqual(target["failure_line"], 4)
        self.assertEqual(target["status"], "doctest_failed")

    def test_generated_workflow_uses_the_pinned_exact_line_action(self):
        self.commit(f"## Quick start\n{FENCE}sh\necho 'ready: yes'\n{FENCE}\n")
        self.inspect("--line", "3")
        flags = ("--review", self.review, "--branch", "main", "--expect-line")
        doc = self.cli("workflow", *flags, "ready: yes").stdout
        self.assertIn("jsksjosk199-lang/readme-replay@f76524ddde608648fc975eff4c1a0419afb10cdb", doc)
        self.assertIn('expect-line: "ready: yes"', doc)
        self.assertIn("contents: read", doc)
        self.assertIn("persist-credentials: false", doc)
        self.assertNotIn("pull_request", doc)
        self.assertNotIn("setup-node", doc)
        for bad in ("$" + "{{ github.sha }}", "first\nsecond", "  "):
            self.assertFalse(self.cli("workflow", *flags, bad, code=2).stdout)

    def test_shell_digest_cannot_reinterpret_a_saved_transcript(self):
        self.commit("~~~pycon\n>>> 7\n7\n~~~\n")
        view = self.inspect("--line", "2", "--python-transcript")
        view["format"] = TOOLS["PYTHON_REVIEW_FORMAT"]
        self.review.write_text(json.dumps(view), encoding="utf8")
        failed = self.cli("run", "--review", self.review, "--min-doctests", 1, code=2)
        self.assertFalse(failed.stdout)

    def test_quick_demo_runs_in_a_temporary_repository(self):
        import os
        dummy = self.repo / "user-data"
        dummy.write_text("untouched", encoding="utf8")
        start = self.git("status", "--porcelain")
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(RUNNER.parents[3] / "examples" / "demo.py"), "--case", "exact"],
            cwd=self.repo, capture_output=True, text=True, timeout=60,
            env={**os.environ, "GIT_DIR": str(self.repo / ".git"), "GIT_WORK_TREE": str(self.repo)})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("missing_expected_stdout", proc.stdout)
        self.assertIn("pass", proc.stdout)
        self.assertEqual(proc.stdout.count("exit 0"), 2)
        self.assertEqual(self.git("status", "--porcelain"), start)
        self.assertEqual(dummy.read_text(encoding="utf8"), "untouched")
        self.assertFalse(self.git("branch", "--list"))

    def test_malformed_transcript_and_skip_rejected(self):
        self.commit(f"~~~pycon\nprint('example')\n~~~\n")
        self.cli("inspect", "--line", 2, "--python-transcript", code=2)
        self.commit("~~~python-console\n>>> 3  # doctest: +SKIP\n3\n~~~\n")
        self.inspect("--line", 2, "--python-transcript")
        r = self.cli("run", "--review", self.review, "--min-doctests", 1, code=1)
        self.assertEqual(json.loads(r.stdout)["runs"]["target"]["status"], "doctest_skip")


if __name__ == "__main__":
    unittest.main()
