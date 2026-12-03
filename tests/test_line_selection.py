import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"


class LineSelectionTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="replay-line-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "--quiet", "-b", "main")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE,
        ).strip()

    def commit(self, *commands):
        fences = "\n".join(f"```bash\n{command}\n```\n" for command in commands)
        (self.repo / "README.md").write_text(f"# Example\n\n## Quick start\n\n{fences}", encoding="utf-8")
        self.git("add", "README.md")
        self.git("-c", "user.name=Line test", "-c", "user.email=line@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Update sample README")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(RUNNER), "--repo", str(self.repo), *args],
            capture_output=True, text=True, timeout=40,
        )

    def checked_json(self, *args):
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def test_inserted_fence_does_not_change_which_sample_is_compared(self):
        base = self.commit("printf ready")
        self.commit("printf install", "printf ready")
        data = self.checked_json("inspect", "--base", base, "--line", "10")
        self.assertEqual(data["format"], "readme-replay/inspection-v2")
        self.assertTrue(data["same_fence"])
        self.assertEqual(data["line"], 10)
        self.assertEqual(data["base_line"], 6)
        self.assertEqual(data["runs"]["base"]["lines"], [6, 6])
        self.assertEqual(data["runs"]["target"]["lines"], [10, 10])
        self.assertEqual(data["runs"]["target"]["snippet"], "printf ready\n")

    def test_coordinates_include_opening_and_closing_fence(self):
        self.commit("printf ready")
        for line in (5, 6, 7):
            with self.subTest(line=line):
                data = self.checked_json("inspect", "--line", str(line))
                self.assertEqual(data["runs"]["target"]["lines"], [6, 6])
        for options in (("--line", "4"), ("--line", "0"), ("--line", "6", "--heading", "Quick start"),
                        ("--line", "6", "--block", "1")):
            with self.subTest(options=options):
                self.assertEqual(self.cli("inspect", *options).returncode, 2)

    def test_identical_baseline_fences_require_explicit_line(self):
        base = self.commit("printf ready", "printf ready")
        self.commit("printf setup", "printf ready")
        result = self.cli("inspect", "--base", base, "--line", "10")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("--base-line", result.stderr)

        data = self.checked_json("inspect", "--base", base, "--line", "10", "--base-line", "9")
        self.assertEqual(data["base_line"], 9)
        self.assertEqual(data["runs"]["base"]["lines"], [10, 10])

    def test_changed_fence_requires_explicit_baseline_and_replays_both(self):
        base = self.commit("printf older")
        self.commit("printf ready")
        result = self.cli("inspect", "--base", base, "--line", "6")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("--base-line", result.stderr)

        review = self.root / "review.json"
        data = self.checked_json("inspect", "--base", base, "--line", "6", "--base-line", "6",
                                 "--save-review", str(review))
        self.assertFalse(data["same_fence"])
        summary = self.root / "job summary.md"
        summary.write_text("Earlier summary.\n", encoding="utf-8")
        result = self.checked_json("run", "--review", str(review), "--expect", "ready",
                                   "--summary-file", str(summary), "--github-repo", "owner/example")
        self.assertEqual(result["runs"]["base"]["status"], "missing_expected_stdout")
        self.assertEqual(result["runs"]["target"]["status"], "pass")
        written = summary.read_text(encoding="utf-8")
        self.assertTrue(written.startswith("Earlier summary.\n"))
        self.assertIn(f"/blob/{base}/README.md#L6", written)
        self.assertIn("Expected output missing | 0 | No", written)
        self.assertIn("Pass | 0 | Yes", written)

        markdown_args = ("run", "--review", str(review), "--format", "markdown")
        markdown = self.cli(*markdown_args, "--github-repo", "owner/example", "--expect", "ready")
        self.assertEqual(markdown.returncode, 0, markdown.stderr)
        self.assertIn(f"/blob/{base}/README.md#L6", markdown.stdout)
        self.assertIn("Expected output missing | 0 | No", markdown.stdout)
        self.assertIn("Pass | 0 | Yes", markdown.stdout)
        self.assertNotIn("ready", markdown.stdout)
        failed = self.cli(*markdown_args, "--expect", "wrong")
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertEqual(failed.stdout.count("Expected output missing"), 2)
        self.assertEqual(self.cli("inspect", "--format", "markdown").returncode, 2)
        invalid = self.cli(*markdown_args, "--github-repo", "owner/..", "--expect", "ready")
        self.assertEqual(invalid.returncode, 2)

    def test_saved_line_prevents_relocation_and_pins_target_when_branch_advances(self):
        marker = self.root / "baseline-ran"
        base = self.commit(f"printf old > {shlex.quote(marker.as_posix())}")
        target = self.commit("printf ready", "printf ready")
        review = self.root / "review.json"
        saved = self.checked_json("inspect", "--base", base, "--ref", "main", "--base-line", "6",
                                  "--line", "10", "--save-review", str(review))
        self.assertFalse(marker.exists())
        self.commit("printf branch-advanced")

        changed = self.root / "relocated.json"
        saved["line"] = 6
        changed.write_text(json.dumps(saved), encoding="utf-8")
        rejected = self.cli("run", "--review", str(changed), "--expect", "ready")
        self.assertEqual(rejected.returncode, 2, rejected.stdout)
        self.assertFalse(marker.exists())

        result = self.checked_json("run", "--review", str(review), "--expect", "ready")
        self.assertEqual(result["runs"]["target"]["commit"], target)
        self.assertEqual(result["runs"]["target"]["lines"], [10, 10])
        self.assertTrue(marker.is_file())


if __name__ == "__main__":
    unittest.main()
