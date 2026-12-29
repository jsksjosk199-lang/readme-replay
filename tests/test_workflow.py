from io import BytesIO
import json
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "skills/readme-replay/scripts/replay.py"


class RecurringWorkflowTest(unittest.TestCase):
    runner = RUNNER

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="replay-workflow-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "--quiet", "-b", "main")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], text=True, stderr=subprocess.PIPE,
        ).strip()

    def commit(self, message, **files):
        for path, content in files.items():
            destination = self.repo / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8", newline="\n")
        self.git("add", ".")
        self.git("-c", "user.name=Workflow test", "-c", "user.email=workflow@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def cli(self, command, *args):
        return subprocess.run(
            [sys.executable, str(self.runner), command, "--repo", str(self.repo), *args],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=40,
        )

    def inspect(self, *args, name="review.json"):
        review = self.root / name
        result = self.cli("inspect", *args, "--save-review", str(review))
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        return review, json.loads(result.stdout)

    def workflow(self, review, *overrides, expect="ready", branch="main"):
        return self.cli("workflow", "--review", str(review), "--expect", expect,
                        "--branch", branch, *overrides)

    def action_inputs(self, yaml, check="expect"):
        # The generator deliberately emits JSON-quoted scalar values for all
        # user-controlled action inputs. Read those values back without adding
        # a YAML package dependency to the project's test suite.
        labels = {"digest", "doc", "heading", "block", check, "timeout"}
        values = {}
        for line in yaml.splitlines():
            if line.startswith("          ") and ": " in line:
                key, value = line.strip().split(": ", 1)
                if key in labels:
                    values[key] = json.loads(value)
        self.assertEqual(set(values), labels)
        return values

    def run_inputs(self, commit, inputs):
        args = ["run", "--ref", commit]
        for key, value in inputs.items():
            args += ["--" + key, value]
        return self.cli(*args)

    def test_duplicate_expect_is_rejected_before_running_or_generating(self):
        marker = self.root / "duplicate-expect-ran"
        command = f"printf marker > {shlex.quote(marker.as_posix())}; printf ready"
        self.commit("Example", **{"README.md": f"## Quick start\n```sh\n{command}\n```\n"})
        review, _ = self.inspect()
        for mode in ("run", "workflow"):
            args = ["--review", str(review)]
            if mode == "workflow":
                args += ["--branch", "main"]
            for flags in (
                ("--expect", "missing", "--expect", "ready"),
                ("--expect", "ready", "--expect", "missing"),
                ("--expect=missing", "--expect=ready"),
                ("--expect=", "--expect=ready"),
            ):
                with self.subTest(mode=mode, flags=flags):
                    result = self.cli(mode, *args, *flags)
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertIn("--expect may only be specified once", result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertFalse(marker.exists())
            self.assertEqual(self.cli(mode, *args, "--expect", "ready").returncode, 0)
            marker.unlink(missing_ok=True)

    def test_generated_node_check_uses_a_reviewed_digest_and_a_moving_count(self):
        self.check_node_workflow()

    def test_generated_multi_check_round_trips_and_checks_future_changes(self):
        marker = self.root / "workflow-ran"
        command = f"printf x >> {shlex.quote(marker.as_posix())}\ncat output.txt"
        doc = f"## Quick start\n~~~sh\n{command}\n~~~\n"
        literals = ['"ok": true', "résultat #1", "--done", r"a\b"]
        good = self.commit("Working", **{"README.md": doc, "output.txt": "\n".join(reversed(literals))})
        review, _ = self.inspect()
        args = ["workflow", "--review", str(review), "--branch", "main", "--expect-all"]
        for invalid in (r'["ok","\u0024{{ github.ref }}"]', r'["ok","line\nbreak"]'):
            rejected = self.cli(*args, invalid)
            self.assertEqual(rejected.returncode, 2)
            self.assertFalse(rejected.stdout)
        generated = self.cli(*args, json.dumps(literals))
        self.assertEqual(generated.returncode, 0, generated.stderr)
        self.assertIn("readme-replay@09bdf9a863784debd87510b4067bf8ef1bece609", generated.stdout)
        self.assertNotIn("          expect:", generated.stdout)
        self.assertFalse(marker.exists())
        inputs = self.action_inputs(generated.stdout, "expect-all")
        self.assertEqual(json.loads(inputs["expect-all"]), literals)
        self.assertEqual(self.run_inputs(good, inputs).returncode, 0)
        bad = self.commit("Regression", **{"output.txt": "\n".join(literals[1:])})
        replay = self.run_inputs(bad, inputs)
        self.assertEqual(replay.returncode, 1, replay.stderr)
        self.assertEqual(json.loads(replay.stdout)["runs"]["target"]["missing_expectation_indices"], [1])
        self.assertEqual(marker.read_bytes(), b"xx")

    def test_conflicting_minimum_never_runs_or_generates_a_weaker_check(self):
        marker = self.root / "minimum-ran"
        command = f"printf marker > {shlex.quote(marker.as_posix())}"
        self.commit("Example", **{"README.md": f"## Quick start\n~~~sh\n{command}\n~~~\n"})
        review, _ = self.inspect()
        for mode in ("run", "workflow"):
            args = ["--review", str(review)]
            if mode == "workflow":
                args += ["--branch", "main"]
            for first, last in ((2, 1), (1, 2), (1, 1)):
                with self.subTest(mode=mode, first=first, last=last):
                    result = self.cli(mode, *args, "--min-node-passes", str(first), f"--min-node-passes={last}")
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("--min-node-passes may only be specified once", result.stderr)
                    self.assertFalse(result.stdout)
                    self.assertFalse(marker.exists())

    def test_all_literals_share_one_run_and_report_only_missing_positions(self):
        marker = self.root / "invocations"
        command = f"printf x >> {shlex.quote(marker.as_posix())}\ncat output.txt"
        doc = f"## Quick start\n~~~sh\n{command}\n~~~\n"
        base = self.commit("Partial", **{"README.md": doc, "output.txt": "first\n"})
        self.commit("Complete", **{"output.txt": "first\n你好\nlast\n"})
        review, _ = self.inspect("--base", base)
        args = ["run", "--review", str(review), "--expect-all"]
        all_found = self.cli(*args, json.dumps(["last", "first", "你好"]))
        self.assertEqual(all_found.returncode, 0, all_found.stderr)
        self.assertEqual(marker.read_bytes(), b"xx")
        data = json.loads(all_found.stdout)
        self.assertEqual(data["check"], "expect-all")
        self.assertEqual(len(data["expected_stdout_sha256s"]), 3)
        self.assertNotIn("expected_stdout_sha256", data)
        self.assertEqual(data["runs"]["base"]["missing_expectation_indices"], [1, 3])
        self.assertFalse(data["runs"]["base"]["expected_stdout_matched"])
        self.assertEqual(data["runs"]["target"]["missing_expectation_indices"], [])
        self.assertTrue(data["runs"]["target"]["expected_stdout_matched"])
        summary = self.root / "summary.md"
        for items, missing in ((["private-value", "first"], 1), (["first", "private-value"], 2)):
            result = self.cli(*args, json.dumps(items), "--summary-file", str(summary))
            self.assertEqual(result.returncode, 1, result.stderr)
            target = json.loads(result.stdout)["runs"]["target"]
            self.assertEqual(target["status"], "missing_expected_stdout")
            self.assertEqual(target["exit_code"], 0)
            self.assertEqual(target["missing_expectation_indices"], [missing])
            markdown = summary.read_text(encoding="utf-8")
            self.assertIn(f"missing #{missing}", markdown)
            self.assertNotIn("private-value", result.stdout + markdown)
        self.assertEqual(marker.read_bytes(), b"xxxxxx")

    def test_multiple_utf8_matches_span_chunk_boundaries(self):
        scan = runpy.run_path(str(RUNNER))["missing_literals"]
        content = b"x" * 65535 + "✓ready".encode() + b"z" * 65527 + b"end"
        self.assertEqual(scan(BytesIO(content), ["ready", "✓ready", "zzen", "d", "never"]), [5])
        self.assertEqual(scan(BytesIO(b""), ["first", "second"]), [1, 2])

    def test_invalid_expect_all_fails_before_loading_a_review(self):
        valid = '["a","b"]'
        bad = ["bad", "{}", "[]", '["a"]', '["a","a"]', '["a",1]', '["a"," "]',
               '["a","\\ud800"]', json.dumps(list(map(str, range(33)))), json.dumps(["a", "x" * 16384])]
        cases = [["--expect-all", value] for value in bad]
        cases += [["--expect-all", valid, *flags] for flags in (
            ["--expect-all", valid], ["--expect", "a"], ["--min-node-passes", "1"], ["--exit-only"])]
        for flags in cases:
            with self.subTest(flags=str(flags)[:80]):
                result = self.cli("run", "--review", "absent.json", *flags)
                self.assertEqual(result.returncode, 2)
                self.assertIn("--expect-all", result.stderr)
                self.assertFalse(result.stdout)

    @unittest.skipUnless((ROOT / ".git").exists(), "Building the bundle needs a Git checkout")
    def test_single_file_node_workflow(self):
        self.runner = self.root / "readme-replay.pyz"
        subprocess.run(
            [sys.executable, str(ROOT / "examples/build-demo-bundle.py"), "HEAD", str(self.runner)],
            cwd=self.root, check=True, timeout=30, stdout=subprocess.PIPE,
        )
        with ZipFile(self.runner) as archive:
            self.assertEqual({entry.create_system for entry in archive.infolist()}, {3})
        self.check_node_workflow()

    def check_node_workflow(self):
        readme = "## Tests\n```sh\ncat result.txt\n```\n"

        def update(n):
            output = (f"ℹ tests {n}\nℹ suites 0\nℹ pass {n}\nℹ fail 0\n"
                      "ℹ cancelled 0\nℹ skipped 0\nℹ todo 0\nℹ duration_ms 1.23\n")
            return self.commit("Update count", **{"README.md": readme, "result.txt": output})

        original = update(47)
        review, data = self.inspect("--line", "3")
        args = ["workflow", "--review", str(review), "--branch", "main", "--min-node-passes"]
        generated = self.cli(*args, "1")
        self.assertEqual(generated.returncode, 0, generated.stderr)
        yaml = generated.stdout
        self.assertIn('node-version: "24"', yaml)
        self.assertIn("package-manager-cache: false", yaml)
        self.assertIn("jsksjosk199-lang/readme-replay@7f14c41b935c367214a11dfcf3aeaae3a51633a9", yaml)
        self.assertNotIn("expect:", yaml)
        self.assertNotIn("pull_request", yaml)
        self.assertNotIn("npm install", yaml)
        inputs = self.action_inputs(yaml, "min-node-passes")
        self.assertEqual(inputs["digest"], data["runs"]["target"]["digest"])
        self.assertEqual((inputs["heading"], inputs["min-node-passes"]), ("Tests", "1"))
        self.assertEqual(self.run_inputs(original, inputs).returncode, 0)
        self.assertEqual(self.run_inputs(update(48), inputs).returncode, 0)
        empty = self.run_inputs(update(0), inputs)
        self.assertEqual(empty.returncode, 1, empty.stdout)
        empty_target = json.loads(empty.stdout)["runs"]["target"]
        self.assertEqual(empty_target["exit_code"], 0)
        self.assertEqual(empty_target["status"], "node_check_failed")
        changed = self.commit("Change fence", **{"README.md": readme.replace("cat", "echo")})
        self.assertEqual(self.run_inputs(changed, inputs).returncode, 2)
        self.assertEqual(self.cli(*args, "0").returncode, 2)
        self.assertEqual(self.cli(*args, "1", "--expect", "fail 0").returncode, 2)

    def test_generated_check_detects_real_program_regression_and_refuses_changed_command(self):
        python = shlex.quote(Path(sys.executable).as_posix())
        command = f"{python} app.py"
        readme = ("# App\n\n## Setup\n\n```sh\nprintf setup\n```\n\n"
                  "## Quick start\n\n### Run the tool\n\n```bash\n" + command + "\n```\n")
        good = self.commit("Working program", **{"README.md": readme, "app.py": 'print("ready")\n'})
        line = readme.splitlines().index(command) + 1
        review, data = self.inspect("--line", str(line))
        generated = self.workflow(review)
        self.assertEqual(generated.returncode, 0, generated.stderr or generated.stdout)
        self.assertEqual(self.git("status", "--short"), "")
        self.assertIn("# Example reviewed at " + good, generated.stdout)
        self.assertIn('      - "main"', generated.stdout)
        self.assertIn("  contents: read", generated.stdout)
        self.assertIn("persist-credentials: false", generated.stdout)
        self.assertIn("ref: ${{ github.sha }}", generated.stdout)
        self.assertIn("jsksjosk199-lang/readme-replay@111227bdb82e4e386d86abdf18fc03c756b3526d", generated.stdout)
        self.assertNotIn("setup-node", generated.stdout)
        self.assertNotIn("pull_request:", generated.stdout)
        self.assertNotIn("pull_request_target:", generated.stdout)
        inputs = self.action_inputs(generated.stdout)
        self.assertEqual(inputs["digest"], data["runs"]["target"]["digest"])
        self.assertEqual(inputs["heading"], "Run the tool")
        self.assertEqual(inputs["block"], "1")
        first = self.run_inputs(good, inputs)
        self.assertEqual(first.returncode, 0, first.stderr or first.stdout)
        self.assertEqual(json.loads(first.stdout)["runs"]["target"]["status"], "pass")

        # The README is still exactly the same; changing only the program must
        # make the recurring check fail, rather than merely checking doc text.
        broken = self.commit("Break program output", **{"app.py": 'print("different output")\n'})
        second = self.run_inputs(broken, inputs)
        self.assertEqual(second.returncode, 1, second.stderr or second.stdout)
        report = json.loads(second.stdout)["runs"]["target"]
        self.assertEqual(report["status"], "missing_expected_stdout")
        self.assertEqual(report["exit_code"], 0)

        marker = self.root / "unexpected-execution"
        new_command = f"printf unexpected > {shlex.quote(marker.as_posix())}"
        changed = self.commit("Alter unapproved command", **{"README.md": readme.replace(command, new_command)})
        rejected = self.run_inputs(changed, inputs)
        self.assertEqual(rejected.returncode, 2, rejected.stdout)
        self.assertIn("digest does not match", rejected.stderr)
        self.assertFalse(marker.exists())

    def test_generation_is_read_only_and_rechecks_saved_preview(self):
        marker = self.root / "ran"
        command = f"printf marker > {shlex.quote(marker.as_posix())}\nprintf ready"
        self.commit("Example", **{"README.md": f"# Repo\n\n## Quick start\n\n```bash\n{command}\n```\n"})
        review, data = self.inspect()
        generated = self.workflow(review, expect='résultat: "ok"')
        self.assertEqual(generated.returncode, 0, generated.stderr)
        self.assertEqual(self.action_inputs(generated.stdout)["expect"], 'résultat: "ok"')
        self.assertFalse(marker.exists())
        self.assertEqual(self.git("status", "--short"), "")
        data["runs"]["target"]["snippet"] = "printf fake\n"
        edited = self.root / "edited.json"
        edited.write_text(json.dumps(data), encoding="utf-8")
        rejected = self.workflow(edited)
        self.assertEqual(rejected.returncode, 2, rejected.stdout)
        self.assertIn("preview does not match", rejected.stderr)
        self.assertFalse(marker.exists())

    def test_a_unique_ancestor_can_select_a_fence_under_repeated_headings(self):
        readme = "# Root\n\n## Example\n```sh\nprintf earlier\n```\n\n## Example\n```sh\nprintf ready\n```\n"
        self.commit("Repeated headings", **{"README.md": readme})
        review, _ = self.inspect("--line", str(readme.splitlines().index("printf ready") + 1))
        result = self.workflow(review)
        self.assertEqual(result.returncode, 0, result.stderr)
        inputs = self.action_inputs(result.stdout)
        self.assertEqual((inputs["heading"], inputs["block"]), ("Root", "2"))

    def test_missing_unique_heading_and_unsafe_settings_are_rejected(self):
        self.commit("Heading-free doc", **{"README.md": "```bash\nprintf ready\n```\n"})
        review, _ = self.inspect("--line", "2")
        no_heading = self.workflow(review)
        self.assertEqual(no_heading.returncode, 2)
        self.assertIn("unique heading", no_heading.stderr)
        base = self.commit("Add heading", **{"README.md": "## Quick start\n```bash\nprintf ready\n```\n"})
        review, _ = self.inspect(name="with-heading.json")
        for result in (self.workflow(review, branch="main*"), self.workflow(review, branch="../main"),
                       self.workflow(review, expect="${{ secrets.TEST }}"), self.workflow(review, expect="\n"),
                       self.workflow(review, "--timeout", "301"), self.cli("workflow", "--review", str(review))):
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertEqual(result.stdout, "")
        self.commit("Advance branch", **{"another.txt": "new code"})
        compared, _ = self.inspect("--base", base, name="compared.json")
        rejected = self.workflow(compared)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("single-target review", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
