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

    def compare_steps(self, code, *options):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(CHECK), "--steps", "Quick start", "快速入门", *options],
            cwd=self.repo, capture_output=True, text=True, timeout=40,
        )
        text = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, text)
        self.assertNotIn("PRIVATE_MARKER", text)
        return text

    def test_steps_follow_headings_and_preserve_quoted_hashes(self):
        left = "# Quick start\n" + block("a start  # preview\nb 'x#y'") + block("other unrelated")
        right = "# 快速入门\n" + block("# 注释\na start\nb x#y # 说明")
        self.commit(left, right)
        output = self.compare_steps(0)
        self.assertIn("MATCH.", output)
        self.assertIn("source 2 | translation 2", output)
        self.assertIn("L3-4", output)
        self.assertIn("L3-5", output)
        self.commit(left, right.replace("x#y", "x#z"))
        self.assertIn("First differing token: 2", self.compare_steps(1))

    def test_steps_catch_reordering_even_when_the_inventory_matches(self):
        a, b = "sampletool preview", "sampletool apply --yes"
        self.commit("## Quick start\n" + block(a + "\n" + b), "## 快速入门\n\n" + block(b + "\n" + a))
        self.assertIn("MATCH.", self.compare(0))
        output = self.compare_steps(1)
        self.assertIn("First differing step: 1", output)
        self.assertIn("Source L3", output)
        self.assertIn("Translation L4", output)

    def test_steps_catch_missing_repeated_steps_and_extra_arguments(self):
        first = "npm install sampletool\nsampletool run"
        left = "# Quick start\n" + block(first + "\nsampletool run PRIVATE_MARKER")
        self.commit(left, "# 快速入门\n" + block(first))
        self.assertIn("First differing step: 3", self.compare_steps(1))
        self.commit(left, "# 快速入门\n" + block(first + "\nsampletool run"))
        self.assertIn("First differing token: 3", self.compare_steps(1))

    def test_steps_incomplete_without_a_unique_usable_block(self):
        left = "# Quick start\n" + block("tool ok")
        right = "# 快速入门\n" + block("tool ok")
        for text in [right * 2, block("tool ok"), right.replace("sh\n", "pwsh\n"),
                     right.replace("sh\n", "console\n"), right.removesuffix(FENCE + "\n"),
                     "# 快速入门\n" + block("# just a note")]:
            with self.subTest(text=text):
                self.commit(left, text)
                self.assertIn("INCOMPLETE.", self.compare_steps(2))

    def test_steps_reject_unsupported_lines_without_leaking_them(self):
        for text in ["tool $PRIVATE_MARKER", "a | b PRIVATE_MARKER", "a && b", "x=secret a",
                     "$ tool arg", "a \\\n  --arg b", "if true", "tool 'unclosed"]:
            with self.subTest(text=text):
                self.commit("# Quick start\n" + block("tool ok"), "# 快速入门\n" + block("tool ok\n" + text))
                self.assertIn("Translation L4", self.compare_steps(2))

    def test_steps_read_one_commit_and_do_not_run_its_commands(self):
        cmd = """python -c 'open("PRIVATE_MARKER","w").close()'"""
        old = self.commit("# Quick start\n" + block(cmd), "# 快速入门\n" + block(cmd))
        self.commit("# Quick start\n" + block(cmd), "# 快速入门\n" + block("other"))
        self.assertIn(old[:12], self.compare_steps(0, "--ref", old))
        self.assertFalse((self.repo / "PRIVATE_MARKER").exists())
        self.compare_steps(1)
        self.compare_steps(2, "--join-options")
        self.compare_steps(2, "--command", "tool")
        self.compare_steps(2, "--translation", "./README.md")
        self.compare_steps(2, "--source", "missing.md")

    def test_steps_select_the_first_supported_block_and_show_its_line(self):
        left = "# Quick start\n" + block("tool unrelated").replace("sh\n", "text\n") + block("tool ok")
        right = "# 快速入门\n" + block("tool ok") + block("different")
        self.commit(left, right)
        report = self.compare_steps(0)
        self.assertIn("Source L6 | Translation L3", report)

    def test_our_localized_install_examples(self):
        self.commit((ROOT / "README.md").read_text(encoding="utf-8"),
                    (ROOT / "README.zh-CN.md").read_text(encoding="utf-8"))
        for cli in ("gh", "npx"):
            with self.subTest(cli=cli):
                self.assertIn("MATCH.", self.compare(0, command=cli))


if __name__ == "__main__":
    unittest.main()
