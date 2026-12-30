"""Check the generated Git fixture and stop on a changed snippet without starting pnpm."""
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
TRIAL = runpy.run_path(str(ROOT / "examples/pnpm_filter.py"))
CLI = ROOT / "skills/readme-replay/scripts/replay.py"


class PnpmFilterTrial(unittest.TestCase):
    def test_only_the_readme_changes_and_both_packages_exist(self):
        with tempfile.TemporaryDirectory(prefix="pnpm trial ") as directory:
            root = Path(directory)
            git = TRIAL["git"]
            ids = TRIAL["workspace"](root)
            self.assertEqual(len(set(ids.values())), 4)
            for name, command in TRIAL["CASES"]:
                md = git(root, "show", f"{ids[name]}:README.md")
                self.assertEqual(md.splitlines()[3], command)
                if name != "intended":
                    self.assertEqual(git(root, "diff", "--name-only", ids["intended"], ids[name]), "README.md")
            for package in ("seats", "clock"):
                base = root / "packages" / package
                info = json.loads((base / "package.json").read_text("utf-8"))
                self.assertEqual(info["name"], "@demo/" + package)
                self.assertEqual(info["scripts"], {"test": "node --test test.mjs"})
                self.assertEqual(TRIAL["MARKER"] in (base / "test.mjs").read_text("utf-8"), package == "seats")
                self.assertNotIn(TRIAL["MARKER"], json.dumps(info))

    def test_review_refuses_a_command_that_does_not_match_its_label(self):
        with tempfile.TemporaryDirectory(prefix="review trial ") as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            ids = TRIAL["workspace"](root)
            replay = TRIAL["replay"]
            calls = TRIAL["command"]
            with patch.dict(replay.__globals__, {"command": self.only_inspect(calls)}):
                with self.assertRaisesRegex(RuntimeError, "Unexpected command"):
                    replay(root, CLI, ("intended", ids["other"]), ("other", ids["intended"]), ["--expect", TRIAL["MARKER"]])

    def only_inspect(self, run):
        def invoke(root, *args):
            self.assertEqual(args[:3], (sys.executable, str(CLI), "inspect"))
            return run(root, *args)
        return invoke

    def test_workspace_ignores_parent_git_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            odd = root / "external-index"
            with patch.dict("os.environ", {"GIT_INDEX_FILE": str(odd), "GIT_WORK_TREE": str(root / "absent")}):
                TRIAL["workspace"](root)
            self.assertFalse(odd.exists())
            self.assertTrue((root / ".git/index").is_file())
