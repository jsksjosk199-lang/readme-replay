"""Offline evidence for the opt-in published-wheel CI proposal.

All fixture source and wheel contents are made here. Nothing is downloaded,
and no external project's example, code or dependencies are executed.
"""

import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "skills/readme-replay/scripts/replay.py"
CHECK = ROOT / "examples/zephirum-78/check_published_readme.py"
MODULE = "rr_published_smoke_fixture"
DIST = "rr-published-smoke-fixture"
VERSION = "1.0.0"
EXAMPLE = (
    f"from {MODULE} import first, second\n"
    "print(first())  # ready 3\n"
    "print(second())  # finished\n"
)
EXPECTED = "ready 3\nfinished\n"


def digest(body):
    return hashlib.sha256(("python\n" + body).encode("utf-8")).hexdigest()


def command(*args, cwd=None, env=None, timeout=90):
    proc = subprocess.run(
        list(map(str, args)), cwd=cwd, env=env, timeout=timeout,
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    if proc.returncode:
        raise AssertionError(f"Fixture command failed ({proc.returncode}): {proc.stderr[-2500:]}")
    return proc.stdout.strip()


def make_wheel(directory):
    """Build a tiny, first-party, pure Python wheel without a build dependency."""
    stem = MODULE + "-" + VERSION
    info = stem + ".dist-info"
    files = {
        MODULE + ".py": b'def first():\n    return "ready 3"\n\ndef second():\n    return "finished"\n',
        info + "/METADATA": (
            f"Metadata-Version: 2.1\nName: {DIST}\nVersion: {VERSION}\n"
        ).encode("utf-8"),
        info + "/WHEEL": b"Wheel-Version: 1.0\nGenerator: readme-replay-test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = []
    for name, data in files.items():
        hashed = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        record.append(f"{name},sha256={hashed},{len(data)}\n")
    files[info + "/RECORD"] = ("".join(record) + f"{info}/RECORD,,\n").encode()
    wheel = directory / (stem + "-py3-none-any.whl")
    with ZipFile(wheel, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return wheel


class InstalledWheelExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory(prefix="published-smoke-fixture-")
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name)
        cls.repo = cls.root / "project"
        cls.repo.mkdir()
        cls.work = cls.root / "outside-checkout"
        cls.work.mkdir()
        cls.env = {
            key: value for key, value in os.environ.items()
            if not key.upper().startswith(("PYTHON", "PIP_", "GIT_")) and key != "__PYVENV_LAUNCHER__"
        }
        cls.env["PIP_CONFIG_FILE"] = os.devnull
        cls.git("init", "--quiet", "-b", "main")
        (cls.repo / "src").mkdir()
        # If the runner accidentally imports the checkout instead of the
        # installed wheel, a passing test is impossible.
        (cls.repo / "src" / (MODULE + ".py")).write_text(
            'raise RuntimeError("wrong repository import")\n', encoding="utf-8"
        )
        cls.original_commit = cls.commit_example(EXAMPLE)
        cls.review = cls.inspect(cls.original_commit, "original.json")
        cls.expected = cls.work / "expected.txt"
        cls.expected.write_bytes(EXPECTED.encode())
        cls.wheel = make_wheel(cls.work)
        cls.venv = cls.root / "venv"
        command(sys.executable, "-m", "venv", cls.venv, cwd=cls.work, env=cls.env, timeout=120)
        cls.python = cls.venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        cls.report = cls.work / "pip-report.json"
        command(cls.python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                "install", "--no-index", "--no-deps", "--no-cache-dir", "--only-binary=:all:",
                "--report", cls.report, cls.wheel, cwd=cls.work, env=cls.env, timeout=120)

    @classmethod
    def git(cls, *args):
        return command("git", "-C", cls.repo, *args, env=cls.env)

    @classmethod
    def commit_example(cls, body):
        (cls.repo / "README.md").write_bytes(
            ("# Project\n\n## Quickstart\n\n```python\n" + body + "```\n").encode()
        )
        cls.git("add", ".")
        cls.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Update example")
        return cls.git("rev-parse", "HEAD")

    @classmethod
    def inspect(cls, revision, filename):
        path = cls.work / filename
        command(sys.executable, RUNNER, "inspect", "--repo", cls.repo, "--ref", revision,
                "--python-example", "--heading", "Quickstart", "--block", "1",
                "--save-review", path, cwd=cls.work, env=cls.env)
        return path

    def check(self, revision, review, approved_digest, *, expected=None,
              review_only=False, local_fixture=True, cwd=None):
        args = [
            str(self.python), "-I", "-B", "-X", "utf8", str(CHECK),
            "--review", str(review), "--commit", revision, "--digest", approved_digest,
        ]
        if review_only:
            args += ["--review-only"]
        else:
            args += [
                "--repo", str(self.repo), "--distribution", DIST, "--module", MODULE,
                "--pip-report", str(self.report), "--expect-file", str(expected or self.expected),
            ]
            if local_fixture:
                args += ["--local-wheel-fixture"]
        proc = subprocess.run(
            args, cwd=cwd or self.work, env={**self.env, "PYTHONPATH": str(self.repo / "src")},
            timeout=60, capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(proc.stderr, "")
        return proc.returncode, json.loads(proc.stdout)

    def test_clean_install_and_exact_stdout(self):
        code, data = self.check(self.original_commit, self.review, digest(EXAMPLE))
        self.assertEqual(code, 0, data)
        self.assertEqual(data["status"], "pass")
        self.assertEqual(data["source_mode"], "local-wheel-fixture")
        self.assertEqual(data["version"], VERSION)
        self.assertEqual(data["wheel_sha256"], hashlib.sha256(self.wheel.read_bytes()).hexdigest())
        self.assertTrue(data["import_from_installed_distribution"])
        self.assertTrue(data["stdout_matched"])
        self.assertIsNone(data["first_different_stdout_line"])

    def test_changed_documented_output_fails_review_then_comparison(self):
        changed = EXAMPLE.replace("# finished", "# differently finished")
        commit = self.commit_example(changed)
        inspection = self.inspect(commit, "mutated.json")
        code, data = self.check(commit, inspection, digest(EXAMPLE), review_only=True)
        self.assertEqual(code, 2, data)
        self.assertIn("review again", data["error"])
        # Model a reviewer intentionally approving the changed fixture and
        # its new expected output: the exact real wheel result must still fail.
        wrong = self.work / "wrong-expected.txt"
        wrong.write_bytes(b"ready 3\ndifferently finished\n")
        code, data = self.check(commit, inspection, digest(changed), expected=wrong)
        self.assertEqual(code, 1, data)
        self.assertEqual(data["status"], "stdout_mismatch")
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["first_different_stdout_line"], 2)
        self.assertFalse(data["stdout_matched"])
        self.assertNotIn("differently finished", json.dumps(data))

    def test_local_install_never_counts_as_pypi(self):
        code, data = self.check(self.original_commit, self.review, digest(EXAMPLE), local_fixture=False)
        self.assertEqual(code, 2, data)
        self.assertIn("PyPI", data["error"])

    def test_checkout_working_directory_rejected(self):
        code, data = self.check(self.original_commit, self.review, digest(EXAMPLE), cwd=self.repo)
        self.assertEqual(code, 2, data)
        self.assertIn("outside the target checkout", data["error"])


if __name__ == "__main__":
    unittest.main()
