"""Keep the plugin manifests aligned and exercise the installed-copy check."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "readme-replay"
CHECK = ROOT / "examples" / "check_install.py"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class PluginInstallTests(unittest.TestCase):
    def test_manifest_identity_and_skill_layout(self):
        manifest = read_json("plugin.json")
        self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        for client in (".codex-plugin", ".claude-plugin"):
            other = read_json(f"{client}/plugin.json")
            for key in ("name", "version"):
                self.assertEqual(manifest[key], other[key])
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual(manifest["name"], SKILL.name)
        self.assertIn(f"name: {SKILL.name}", (SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines())
        for file in ["LICENSE", "scripts/replay.py", "scripts/audit.py"]:
            self.assertTrue((SKILL / file).is_file(), file)

    def test_cli_advertises_the_installed_plugin_version(self):
        version = read_json("plugin.json")["version"]
        result = subprocess.check_output(
            [sys.executable, "-I", "-B", str(SKILL / "scripts/replay.py"), "--version"],
            text=True, timeout=15)
        self.assertEqual(result.strip(), "Readme Replay " + version)

    def test_moved_example_checks_both_directions_from_a_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            installed = Path(temp) / "plugin copy" / "skills" / SKILL.name
            shutil.copytree(SKILL, installed)
            result = subprocess.run([sys.executable, str(CHECK), str(installed)], cwd=temp,
                                    text=True, capture_output=True, timeout=150)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [
                "fix: line 4 -> 6, command exits 0/0, Replay exits 0",
                "regression: line 6 -> 4, command exits 0/0, Replay exits 1",
            ])
            self.assertEqual([p.name for p in Path(temp).iterdir()], ["plugin copy"])

    def test_incomplete_or_different_copy_stops_before_running(self):
        with tempfile.TemporaryDirectory() as temp:
            installed = Path(temp) / SKILL.name
            shutil.copytree(SKILL, installed)
            audit = installed / "scripts" / "audit.py"
            audit.unlink()
            for message in ("Missing audit.py", "audit.py differs from this checkout"):
                r = subprocess.run([sys.executable, str(CHECK), str(installed)], cwd=temp,
                                   text=True, capture_output=True, timeout=15)
                self.assertEqual(r.returncode, 1)
                self.assertIn(message, r.stderr)
                self.assertNotIn("fix: line", r.stdout)
                if not audit.exists():
                    audit.write_text("# Different version\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
