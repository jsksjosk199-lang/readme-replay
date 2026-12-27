"""Check translation coverage on committed Markdown, with no package installs."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "examples" / "compare_readmes.py"
FENCE = chr(96) * 3


def block(text):
    return f"{FENCE}sh\n{text}\n{FENCE}\n"


class ReadmeComparisonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="compare readmes ")
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet")

    def git(self, *args):
        return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false",
                               "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                               *args], cwd=self.repo, text=True, capture_output=True, check=True).stdout.strip()

    def commit(self, left, right):
        for name, text in (("README.md", left), ("README.zh-CN.md", right)):
            (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", "--", "README.md", "README.zh-CN.md")
        self.git("commit", "-qm", "Test two documents")
        return self.git("rev-parse", "HEAD")

    def compare(self, code, *options, command="sampletool"):
        r = subprocess.run([sys.executable, "-I", "-B", str(CHECK), "--command", command, *options],
                           cwd=self.repo, capture_output=True, text=True, timeout=40)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def test_argument_change_and_pin(self):
        original = "gh skill install example/project name --agent codex --scope project"
        revised = original.replace("scope project", "scope user")
        old = self.commit(block(original), "# 安装\n\n" + block(revised))
        output = self.compare(1, command="gh")
        for line in ("Source only: L2", "Translation only: L4", "First differing token: 9"):
            self.assertIn(line, output)
        self.assertNotIn("example/project", output)
        self.commit(block(original), block(original))
        (self.repo / "README.md").write_text("uncommitted", encoding="utf-8")
        self.assertIn("MATCH.", self.compare(0, command="gh"))
        self.assertIn(old[:12], self.compare(1, "--ref", old, command="gh"))
        self.assertEqual((self.repo / "README.md").read_text(encoding="utf-8"), "uncommitted")

    def test_reordered_and_repeated_calls(self):
        a, b = "sampletool a", "sampletool b"
        self.commit(block(a + "\n" + b), block(b + "\nsampletool 'a'"))
        self.assertIn("MATCH.", self.compare(0))
        self.commit(block(a + "\n" + b + "\n" + a), block(b + "\n" + a))
        self.assertIn("Source only: L4", self.compare(1))

    def test_coverage_is_required_on_both_sides(self):
        self.commit(block("sampletool a"), block("other a"))
        self.assertIn("Translation has no supported", self.compare(2))
        self.assertIn("different files", self.compare(2, "--translation", "./README.md"))
        self.assertIn("INCOMPLETE", self.compare(2, "--translation", "missing.md"))
        self.assertIn("INCOMPLETE", self.compare(2, command="absent"))

    def test_partial_and_dynamic_input_never_appears_in_summary(self):
        for arg in ("$PRIVATE_MARKER", "arg | echo PRIVATE_MARKER", "arg && echo PRIVATE_MARKER"):
            with self.subTest(arg=arg):
                self.commit(block("sampletool a"), block("sampletool " + arg))
                output = self.compare(2)
                self.assertIn("INCOMPLETE", output)
                self.assertNotIn("PRIVATE_MARKER", output)

    def test_option_continuations_are_opt_in(self):
        self.commit(block("sampletool a \\\n  --size large"), block("sampletool a --size small"))
        self.compare(2)
        output = self.compare(1, "--join-options")
        self.assertIn("L2-3", output)
        self.assertIn("token: 4", output)

    def test_our_localized_install_examples(self):
        self.commit((ROOT / "README.md").read_text(encoding="utf-8"),
                    (ROOT / "README.zh-CN.md").read_text(encoding="utf-8"))
        for cli in ("gh", "npx"):
            with self.subTest(cli=cli):
                self.assertIn("MATCH.", self.compare(0, command=cli))


if __name__ == "__main__":
    unittest.main()
