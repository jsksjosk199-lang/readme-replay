"""Node summary checks use local fixtures only. No npm install or network."""

from io import BytesIO
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/replay.py"
node_test_summary = runpy.run_path(str(RUNNER))["node_test_summary"]


def summary(passes, *, marker="ℹ", failed=0, cancelled=0, skipped=0, todo=0):
    total = passes + failed + cancelled + skipped + todo
    values = [f"tests {total}", "suites 0", f"pass {passes}", f"fail {failed}",
              f"cancelled {cancelled}", f"skipped {skipped}", f"todo {todo}", "duration_ms 123.45"]
    return "".join(f"{marker} {field}\n" for field in values).encode()


class NodeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node 24")
    def test_node_24_reporters_with_real_discovery(self):
        with tempfile.TemporaryDirectory(prefix="node-discovery-") as folder:
            def node(*args):
                return subprocess.check_output(["node", *args], cwd=folder, timeout=30)

            if not node("--version").startswith(b"v24."):
                self.skipTest("requires Node 24")
            self.assertEqual(node_test_summary(BytesIO(node("--test")))["pass"], 0)
            test = Path(folder) / "local.test.cjs"
            test.write_text("const {test} = require('node:test')\ntest('sample', () => {})\n", encoding="utf-8")
            for reporter in ("spec", "tap"):
                log = node("--test", "--test-reporter=" + reporter)
                self.assertEqual(node_test_summary(BytesIO(log))["pass"], 1)

    def test_spec_and_tap_accept_changing_counts_and_crlf(self):
        for marker in ("ℹ", "#"):
            for passes in (0, 1, 47, 48):
                raw = summary(passes, marker=marker, skipped=2, todo=1)
                log = b"npm test\n" + b"x" * 70000 + b"\n" + raw.replace(b"\n", b"\r\n")
                counts = node_test_summary(BytesIO(log))
                self.assertEqual(counts["pass"], passes)
                self.assertEqual(counts["tests"], passes + 3)

    def test_missing_inconsistent_and_multiple_summaries_are_rejected(self):
        raw = summary(47, marker="#")
        for bad in (b"", b"PASS: pass 47\nfail 0\n", raw + raw, raw + b"unrelated output\n",
                    raw.replace(b"tests 47", b"tests 0"), raw.replace(b"pass 47", b"pass -1"),
                    raw.replace(b"pass 47", b"pass 47 more"), raw.replace(b"# fail 0\n", b""),
                    raw.replace(b"# pass 47", b"# pass 0\n# pass 47"),
                    raw.replace(b"# pass 47", "ℹ pass 47".encode()),
                    raw.replace(b"pass 47", b"pass " + b"9" * 70000),
                    b"x" * 65536 + raw, raw.split(b"# duration")[0]):
            with self.subTest(stdout=bad[:60]):
                self.assertIsNone(node_test_summary(BytesIO(bad)))

    def test_bad_input_is_rejected_before_replay(self):
        for args in (["inspect", "--min-node-passes", "1"],
                     ["run", "--min-node-passes", "1", "--expect", "ok"],
                     ["run", "--min-node-passes", "1", "--exit-only"],
                     ["run", "--min-node-passes", "1", "--python-example"],
                     *[["run", "--min-node-passes", n] for n in ("0", "-1", "0.5", "abc", "1000000000")]):
            result = self.cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--min-node-passes", result.stderr)
            self.assertFalse(result.stdout)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(RUNNER), *args], capture_output=True,
                              encoding="utf-8", timeout=45)

    def test_reviewed_fence_check_at_two_commits_and_failure_reports(self):
        with tempfile.TemporaryDirectory(prefix="replay-node-") as root:
            repo = Path(root) / "project"
            repo.mkdir()
            folder = str(repo)
            review = Path(root) / "review.json"

            def git(*args):
                return subprocess.check_output(["git", "-C", folder, *args], text=True).strip()

            def commit(output, code=0):
                (repo / "out.txt").write_bytes(output)
                (repo / "status").write_bytes(f"{code}\n".encode())
                git("add", ".")
                git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
                return git("rev-parse", "HEAD")

            git("init", "-q", "-b", "main")
            (repo / "README.md").write_bytes(
                b"## Tests\n```sh\ncat out.txt\nexit \"$(cat status)\"\n```\n")
            base = commit(summary(0))
            commit(b"Private output\n" + summary(48, skipped=1))
            inspect = self.cli("inspect", "--repo", folder, "--heading", "Tests", "--base", base,
                               "--save-review", str(review))
            self.assertEqual(inspect.returncode, 0, inspect.stderr)
            digest = json.loads(inspect.stdout)["runs"]["target"]["digest"]
            args = ["run", "--repo", folder, "--review", str(review), "--min-node-passes", "1"]
            replay = self.cli(*args)
            self.assertEqual(replay.returncode, 0, replay.stderr or replay.stdout)
            data = json.loads(replay.stdout)
            self.assertEqual(data["min_node_passes"], 1)
            self.assertNotIn("expected_stdout_sha256", data)
            self.assertEqual(data["runs"]["base"]["status"], "node_check_failed")
            self.assertEqual(data["runs"]["base"]["exit_code"], 0)
            self.assertEqual(data["runs"]["target"]["node_tests"]["pass"], 48)
            self.assertTrue(data["runs"]["target"]["expected_stdout_matched"])
            markdown = self.cli(*args, "--format", "markdown")
            self.assertEqual(markdown.returncode, 0)
            self.assertIn("48 passed", markdown.stdout)
            self.assertNotIn("Private output", replay.stdout + markdown.stdout)
            for output, code, status in (
                (summary(47), 0, "node_check_failed"),
                (summary(48, failed=1), 0, "node_check_failed"),
                (summary(48, cancelled=1), 0, "node_check_failed"),
                (b"pass 48\nfail 0\n", 0, "invalid_node_summary"),
                (summary(48), 7, "nonzero_exit"),
            ):
                ref = commit(output, code)
                result = self.cli("run", "--repo", folder, "--heading", "Tests", "--ref", ref,
                                  "--digest", digest, "--min-node-passes", "48")
                self.assertEqual(result.returncode, 1, result.stderr or result.stdout)
                target = json.loads(result.stdout)["runs"]["target"]
                self.assertEqual(target["status"], status)
                self.assertEqual(target["exit_code"], code)


if __name__ == "__main__":
    unittest.main()
