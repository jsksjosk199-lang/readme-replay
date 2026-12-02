import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"


class SavedReviewTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE,
        ).strip()

    def commit(self, commands):
        self.readme.write_text(f"# Test\n\n## Quick start\n\n```bash\n{commands}\n```\n", encoding="utf-8")
        self.git("add", "README.md")
        self.git("-c", "user.name=Review test", "-c", "user.email=review@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-m", commands.splitlines()[-1])
        return self.git("rev-parse", "HEAD")

    def cli(self, action, *args):
        return subprocess.run(
            [sys.executable, str(RUNNER), action, "--repo", str(self.repo), *args],
            capture_output=True, text=True, timeout=40,
        )

    def test_pinning_and_pre_execution_review_checks(self):
        with tempfile.TemporaryDirectory(prefix="review-test-") as directory:
            root = Path(directory)
            self.repo = root / "source"
            self.repo.mkdir()
            self.readme = self.repo / "README.md"
            marker = root / "baseline-ran"
            self.git("init", "--quiet", "-b", "main")
            base = self.commit(f"printf marker > {shlex.quote(marker.as_posix())}\nprintf older")
            target = self.commit("printf ready")
            original = root / "review.json"
            review = self.cli("inspect", "--base", base, "--ref", "main", "--save-review", str(original))
            self.assertEqual(review.returncode, 0, review.stderr)
            saved = json.loads(original.read_text(encoding="utf-8"))
            self.assertEqual(saved["runs"]["target"]["commit"], target)
            self.assertFalse(marker.exists())
            tip = self.commit("printf branch-advanced")
            self.git("replace", target, tip)
            self.readme.write_text("Uncommitted work\n", encoding="utf-8")
            original_status = self.git("status", "--short")

            edit = root / "changed.json"
            saved["runs"]["target"]["snippet"] = "printf changed\n"
            edit.write_text(json.dumps(saved), encoding="utf-8")
            rejected = self.cli("run", "--review", str(edit), "--expect", "ready")
            self.assertEqual(rejected.returncode, 2, rejected.stdout)
            self.assertIn("preview does not match", rejected.stderr)
            self.assertFalse(marker.exists())

            conflict = self.cli("run", "--review", str(original), "--expect", "ready", "--ref", "HEAD")
            self.assertEqual(conflict.returncode, 2, conflict.stdout)
            self.assertFalse(marker.exists())

            duplicate = root / "duplicate.json"
            duplicate.write_text('{"format":"first","format":"second"}', encoding="utf-8")
            invalid = self.cli("run", "--review", str(duplicate), "--expect", "ready")
            self.assertEqual(invalid.returncode, 2, invalid.stdout)
            self.assertIn("duplicate JSON field", invalid.stderr)
            self.assertFalse(marker.exists())

            result = self.cli("run", "--review", str(original), "--expect", "ready")
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            runs = json.loads(result.stdout)["runs"]
            self.assertEqual(runs["base"]["status"], "missing_expected_stdout")
            self.assertEqual(runs["target"]["status"], "pass")
            self.assertEqual(runs["target"]["commit"], target)
            self.assertTrue(marker.is_file())
            self.assertEqual(self.git("status", "--short"), original_status)
            self.assertEqual(self.readme.read_text(encoding="utf-8"), "Uncommitted work\n")


if __name__ == "__main__":
    unittest.main()
