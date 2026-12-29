import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"


class PythonExampleTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="replay-python-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        self.git("init", "--quiet", "-b", "main")
        self.review = self.root / "review.json"

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE,
        ).strip()

    def commit(self, example, library="", *, language="python", extra=""):
        readme = "# Demo\n\n## Quick start\n\n" + extra
        readme += f"```{language}\n{example}\n```\n\n```bash\nprintf ready\n```\n"
        (self.repo / "README.md").write_text(readme, encoding="utf-8")
        package = self.repo / "src" / "replay_pilot_example"
        package.mkdir(parents=True, exist_ok=True)
        (package / "__init__.py").write_text(library, encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=Python example test", "-c", "user.email=python@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Update fixture")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(RUNNER), "--repo", str(self.repo), *args],
            capture_output=True, encoding="utf-8", timeout=45,
        )

    def checked_json(self, *args, code=0):
        result = self.cli(*args)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def test_same_example_imports_the_selected_commit_and_catches_a_regression(self):
        example = "from replay_pilot_example import total\nassert total() == 3"
        base = self.commit(example, "def total():\n    return 4\n")
        target = self.commit(example, "def total():\n    return 3\n",
                             extra="An introduction moved this example.\n\n")
        review = self.checked_json("inspect", "--python-example", "--line", "8",
                                   "--base", base, "--save-review", str(self.review))
        self.assertEqual(review["format"], "readme-replay/python-inspection-v1")
        self.assertEqual(review["runs"]["target"]["fence_mode"], "python")
        self.assertEqual(review["base_line"], 6)
        self.assertEqual(review["runs"]["target"]["commit"], target)
        self.assertTrue(review["same_fence"])
        live = self.commit(example, "raise RuntimeError('wrong live checkout')\n")
        self.assertNotEqual(live, target)
        report = self.checked_json("run", "--review", str(self.review), "--exit-only")
        self.assertEqual(report["check"], "exit-only")
        self.assertEqual(report["runs"]["base"]["status"], "nonzero_exit")
        self.assertEqual(report["runs"]["base"]["failure_line"], 7)
        self.assertEqual(report["runs"]["target"]["status"], "pass")
        self.assertEqual(report["runs"]["target"]["commit"], target)
        self.assertIsNone(report["runs"]["target"]["expected_stdout_matched"])
        self.assertEqual(report["runs"]["target"]["stdout_bytes"], 0)
        self.assertNotIn("expected_stdout_sha256", report)
        self.assertEqual(self.git("status", "--short"), "")

    def test_search_result_checks_one_field_without_using_github(self):
        doc = RUNNER.parents[3] / "docs" / "search-results.md"
        (self.repo / "guide.md").write_bytes(doc.read_bytes())
        self.git("add", "guide.md")
        self.commit("print('unrelated')")
        review = self.checked_json("inspect", "--doc", "guide.md", "--python-example",
                                   "--heading", "Offline check", "--save-review", str(self.review))
        snippet = review["runs"]["target"]["snippet"]
        self.assertEqual(snippet, 'import json\n\n'
                         'page = {"total_count": 0, "incomplete_results": True, "page_hit": False}\n'
                         'print(json.dumps(page))\n'
                         'print("page-hit=yes" if page["page_hit"] is True else "page-hit=no")\n')
        for marker, code in (("true", 0), ("page-hit=yes", 1), ("page-hit=no", 0)):
            with self.subTest(marker=marker):
                report = self.checked_json("run", "--review", str(self.review),
                                           "--expect", marker, code=code)
                target = report["runs"]["target"]
                self.assertEqual(target["exit_code"], 0)
                self.assertEqual(target["status"], "pass" if not code else "missing_expected_stdout")

    def test_legacy_ordinals_are_unchanged_and_python_requires_opt_in(self):
        commit = self.commit("print('python')", language="py")
        shell = self.checked_json("inspect")
        self.assertEqual(shell["format"], "readme-replay/inspection-v1")
        self.assertEqual(shell["runs"]["target"]["snippet"], "printf ready\n")
        self.assertEqual(self.cli("inspect", "--line", "6").returncode, 2)
        review = self.checked_json("inspect", "--python-example")
        selected = review["runs"]["target"]
        self.assertEqual(selected["snippet"], "print('python')\n")
        report = self.checked_json("run", "--ref", commit, "--python-example",
                                   "--digest", selected["digest"], "--expect", "python")
        self.assertEqual(report["runs"]["target"]["status"], "pass")
        self.assertTrue(report["runs"]["target"]["expected_stdout_matched"])
        self.assertEqual(self.cli("run", "--ref", commit, "--digest",
                                  shell["runs"]["target"]["digest"], "--exit-only").returncode, 2)
        self.assertEqual(self.cli("run", "--ref", commit, "--python-example",
                                  "--digest", selected["digest"]).returncode, 2)
        self.assertEqual(self.cli("run", "--ref", commit, "--python-example",
                                  "--digest", selected["digest"], "--expect", "python",
                                  "--exit-only").returncode, 2)

    def test_multiple_literals_in_one_python_run_do_not_hide_a_nonzero_exit(self):
        self.commit("print('ready plus finished')\nraise SystemExit(7)")
        self.checked_json("inspect", "--python-example", "--save-review", str(self.review))
        result = self.cli("run", "--review", str(self.review), "--expect-all", '["ready","finished"]')
        self.assertEqual(result.returncode, 1, result.stderr)
        target = json.loads(result.stdout)["runs"]["target"]
        self.assertEqual(target["status"], "nonzero_exit")
        self.assertTrue(target["expected_stdout_matched"])
        self.assertEqual(target["missing_expectation_indices"], [])

    def test_heading_review_and_explicit_exit_only_diagnostics(self):
        self.commit("value = (")
        self.checked_json("inspect", "--python-example", "--save-review", str(self.review))
        result = self.checked_json("run", "--review", str(self.review), "--exit-only", code=1)
        self.assertEqual(result["runs"]["target"]["status"], "nonzero_exit")
        self.assertEqual(result["runs"]["target"]["failure_line"], 6)
        markdown = self.cli("run", "--review", str(self.review), "--exit-only", "--format", "markdown")
        self.assertEqual(markdown.returncode, 1, markdown.stderr)
        self.assertIn("Not checked", markdown.stdout)
        self.assertNotIn("value = (", markdown.stdout)
        workflow = self.cli("workflow", "--review", str(self.review), "--expect", "ready", "--branch", "main")
        self.assertEqual(workflow.returncode, 2)
        self.assertIn("shell examples only", workflow.stderr)

    def test_tampered_review_does_not_run_and_timeout_is_not_success(self):
        marker = self.root / "ran.txt"
        self.commit(f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
                    "import time\ntime.sleep(30)")
        review = self.checked_json("inspect", "--python-example", "--save-review", str(self.review))
        self.assertFalse(marker.exists())
        bad = self.root / "changed.json"
        review["runs"]["target"]["snippet"] = "print('different')\n"
        bad.write_text(json.dumps(review), encoding="utf-8")
        self.assertEqual(self.cli("run", "--review", str(bad), "--exit-only").returncode, 2)
        self.assertFalse(marker.exists())
        result = self.checked_json("run", "--review", str(self.review), "--exit-only", "--timeout", "2", code=1)
        self.assertEqual(result["runs"]["target"]["status"], "timeout")
        self.assertIsNone(result["runs"]["target"]["exit_code"])

    def test_utf8_output_mismatch_fails_even_with_exit_zero(self):
        self.commit("print('结果正确')")
        self.checked_json("inspect", "--python-example", "--save-review", str(self.review))
        report = self.checked_json("run", "--review", str(self.review), "--expect", "结果正确")
        self.assertEqual(report["runs"]["target"]["status"], "pass")
        result = self.checked_json("run", "--review", str(self.review), "--expect", "different", code=1)
        self.assertEqual(result["runs"]["target"]["status"], "missing_expected_stdout")
        self.assertEqual(result["runs"]["target"]["exit_code"], 0)

    def test_doctest_compares_a_transcript_with_shared_state_at_two_pinned_commits(self):
        example = (
            ">>> from replay_pilot_example import word\n"
            ">>> for item in [word()]:\n"
            "...     print(item)\n"
            "শব্দ\n"
            ">>> len([word()])\n"
            "1"
        )
        base = self.commit(example, "def word():\n    return 'private-value'\n", language="py")
        head = self.commit(example, "def word():\n    return 'শব্দ'\n", language="py", extra="Intro\n")
        self.checked_json("inspect", "--python-example", "--base", base, "--line", "8",
                          "--save-review", str(self.review))
        self.commit(example, "raise RuntimeError('unreviewed checkout')\n")
        args = ("run", "--review", str(self.review), "--min-doctests", "3")
        report = self.checked_json(*args)
        self.assertEqual(report["check"], "doctest")
        self.assertEqual(report["min_doctests"], 3)
        before, after = report["runs"]["base"], report["runs"]["target"]
        self.assertEqual(before["status"], "doctest_failed")
        self.assertEqual(before["failure_line"], 7)
        self.assertEqual(before["doctests"], {"attempted": 3, "failed": 1, "skipped": 0})
        self.assertEqual(after["commit"], head)
        self.assertEqual(after["status"], "pass")
        self.assertEqual(after["doctests"], {"attempted": 3, "failed": 0, "skipped": 0})
        self.assertIsNone(after["expected_stdout_matched"])
        self.assertNotIn("private-value", json.dumps(report))
        table = self.cli(*args, "--format", "markdown", "--github-repo", "sample/demo")
        self.assertEqual(table.returncode, 0, table.stderr)
        self.assertIn("Doctest prompts", table.stdout)
        self.assertIn("3 run, 1 failed", table.stdout)
        self.assertIn("#L6-L11", table.stdout)
        self.assertNotIn("private-value", table.stdout)

    def test_doctest_catches_wrong_values_and_the_first_unexpected_exception(self):
        self.commit(">>> 2 + 2\n5\n>>> raise RuntimeError('unshared detail')\n")
        self.checked_json("inspect", "--python-example", "--save-review", str(self.review))
        args = ("run", "--review", str(self.review))
        failed = self.checked_json(*args, "--min-doctests", "1", code=1)["runs"]["target"]
        self.assertEqual(failed["failure_line"], 6)
        self.assertEqual(failed["doctests"]["failed"], 2)
        self.assertEqual(failed["status"], "doctest_failed")
        self.assertNotIn("unshared detail", json.dumps(failed))
        # Interactive mode must never be inferred from a saved script inspection.
        ordinary = self.checked_json(*args, "--exit-only", code=1)["runs"]["target"]
        self.assertEqual(ordinary["status"], "nonzero_exit")
        self.assertNotIn("doctests", ordinary)

    def test_doctest_rejects_partial_or_unverified_runs(self):
        for text, count, expected, line in [
            (">>> print(9)\n9", "2", "too_few_doctests", None),
            (">>> True\n1", "1", "doctest_failed", 6),
            (">>> 1\n1\n>>> 2  # doctest: +SKIP\n2", "1", "doctest_skip", 8),
            (">>> raise LookupError('secret')", "1", "doctest_failed", 6),
            (">>> import os; os._exit(0)", "1", "invalid_doctest_result", None),
            ("print(1)\n>>> 1\n1", "1", "invalid_doctest_result", None),
            (">>>1+1\n2", "1", "invalid_doctest_result", None),
        ]:
            with self.subTest(text=text):
                ref = self.commit(text)
                inspected = self.checked_json("inspect", "--python-example")
                digest = inspected["runs"]["target"]["digest"]
                target = self.checked_json("run", "--python-example", "--ref", ref, "--digest",
                                           digest, "--min-doctests", count, code=1)["runs"]["target"]
                self.assertEqual(target["status"], expected)
                self.assertEqual(target["failure_line"], line)

    def test_min_doctests_requires_reviewed_python_and_one_positive_count(self):
        self.commit(">>> 1 + 1\n2")
        self.checked_json("inspect", "--save-review", str(self.review))
        self.assertEqual(self.cli("run", "--review", str(self.review),
                                  "--min-doctests", "1").returncode, 2)
        review = self.root / "python.json"
        self.checked_json("inspect", "--python-example", "--save-review", str(review))
        for invalid in [
            ("inspect", "--python-example", "--min-doctests", "1"),
            ("workflow", "--review", str(review), "--min-doctests", "1"),
            ("run", "--review", str(review), "--min-doctests", "0"),
            ("run", "--review", str(review), "--min-doctests", "1", "--exit-only"),
            ("run", "--review", str(review), "--min-doctests", "1", "--min-doctests", "2"),
        ]:
            with self.subTest(args=invalid):
                self.assertEqual(self.cli(*invalid).returncode, 2)


if __name__ == "__main__":
    unittest.main()
