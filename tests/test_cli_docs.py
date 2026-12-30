"""Exercise a trusted parser against committed Markdown in a separate checkout."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "examples/check_cli_docs.py"
GUIDES = ("docs/field-test.md", "docs/github-actions.md", "docs/python-prompts.md")
RUNNER = "skills/readme-replay/scripts/replay.py"


def block(command):
    return f"```sh\n{command}\n```\n"


class CheckCliDocsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="parser example ")
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet", "-b", "main")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false",
                                        "-c", "user.name=Example", "-c", "user.email=example@example.invalid",
                                        *args], cwd=self.repo, text=True, stderr=subprocess.PIPE).strip()

    def commit(self, files):
        for path, text in files.items():
            dest = self.repo / path
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_text(text, encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Update examples")
        return self.git("rev-parse", "HEAD")

    def check(self, *options, code=0):
        result = subprocess.run([sys.executable, "-I", str(CHECK), "--repo", str(self.repo), *options],
                                cwd=self.repo, capture_output=True, encoding="utf-8", timeout=45)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.assertNotIn("Traceback", output)
        return output

    def test_three_real_guides_parse_with_the_current_cli(self):
        head = self.commit({name: (ROOT / name).read_text("utf-8") for name in GUIDES})
        output = self.check()
        self.assertIn(head[:12], output)
        for path in GUIDES:
            self.assertIn(path, output)

    def test_stale_flag_reports_line_without_running_the_target_or_printing_arguments(self):
        example = block("python readme-replay.pyz run --repo . --review local.json --expect sample-value")
        good = self.commit({"README.md": example, RUNNER: "raise RuntimeError('wrong parser')\n",
                            "readme-replay.pyz": "from pathlib import Path\nPath('executed').touch()\n"})
        self.commit({"README.md": example.replace("--review", "--review-file")})
        (self.repo / "README.md").write_text(example, encoding="utf-8")
        output = self.check("--scan", "README.md", code=1)
        self.assertIn("README.md:2", output)
        self.assertNotIn("sample-value", output)
        self.assertIn("1/1 accepted", self.check("--ref", good, "--scan", "README.md"))
        self.assertFalse((self.repo / "executed").exists())

    def test_no_silent_pass_for_an_empty_guide_or_an_incomplete_inventory(self):
        self.commit({"good.md": block("python readme-replay.pyz inspect --line 3"),
                     "empty.md": "# No commands here\n",
                     "bad.md": block('python readme-replay.pyz inspect --doc "$FILE"')})
        self.assertIn("empty.md", self.check("--scan", "good.md", "--scan", "empty.md", code=2))
        self.assertIn("bad.md:2", self.check("--scan", "bad.md", code=2))

    def test_other_scripts_help_and_malformed_arguments_are_not_parser_passes(self):
        lines = ["python other.py inspect --line 3", "python readme-replay.pyz run --help",
                 "python readme-replay.pyz inspect --line nope", "python readme-replay.pyz demo"]
        self.commit({"test.md": block("\n".join(lines))})
        output = self.check("--scan", "test.md", code=1)
        for line in range(2, 6):
            self.assertIn(f"test.md:{line}", output)
        self.assertIn("0/4 accepted", output)
