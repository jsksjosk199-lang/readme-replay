#!/usr/bin/env python3
"""Check a trusted Readme Replay skill on a temporary, two-commit example."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check(skill):
    runner = skill / "scripts" / "replay.py"
    for path in (skill / "SKILL.md", runner, runner.with_name("audit.py")):
        if not path.is_file():
            raise ValueError(f"Missing {path.name}. Use the folder containing the complete skill.")
    # Compare to the checkout the reader reviewed. Installers can change line endings.
    reference = Path(__file__).resolve().parents[1] / "skills" / "readme-replay" / "scripts"
    for script in (runner, runner.with_name("audit.py")):
        if script.read_text(encoding="utf-8") != (reference / script.name).read_text(encoding="utf-8"):
            raise ValueError(f"{script.name} differs from this checkout. Check the version first.")
    # Keep the example and the saved review separate from the caller's repository.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")

    def call(*args, rc=0):
        result = subprocess.run(args, cwd=repo, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                                timeout=45)
        if result.returncode != rc:
            raise ValueError(f"Expected exit {rc}, got {result.returncode}. {result.stderr.strip()}")
        return result.stdout.strip()

    def commit(message, prefix, response):
        (repo / "README.md").write_text(prefix + fence, encoding="utf-8")
        (repo / "result.txt").write_text(response + "\n", encoding="utf-8")
        call("git", "add", "README.md", "result.txt")
        call("git", "-c", "user.name=Install check", "-c", "user.email=check@example.invalid",
             "commit", "--quiet", "-m", message)
        return call("git", "rev-parse", "HEAD")

    if sys.platform == "win32" and shutil.which("pwsh"):
        fence = "```pwsh\nGet-Content -LiteralPath result.txt\n```\n"
    else:
        fence = "```sh\ncat result.txt\n```\n"
    with tempfile.TemporaryDirectory(prefix="readme-replay-check-") as name:
        repo = Path(name)
        call("git", "init", "--quiet")
        old = commit("Wrong total", "# Totals\n\n", "total=0")
        new = commit("Fix total and move example", "# Totals\n\n## Try it\n\n", "total=3")
        for label, base, target, line, code in (
            ("fix", old, new, 6, 0), ("regression", new, old, 4, 1)
        ):
            review = repo / f"{label}.json"
            call(sys.executable, runner, "inspect", "--repo", repo, "--base", base,
                 "--ref", target, "--line", str(line), "--save-review", review)
            report = json.loads(call(sys.executable, runner, "run", "--repo", repo,
                                     "--review", review, "--expect", "total=3", rc=code))
            if not report["same_fence"]:
                raise ValueError("The selected commands differ.")
            for role, commit_id in (("base", base), ("target", target)):
                item = report["runs"][role]
                expected = "pass" if commit_id == new else "missing_expected_stdout"
                number = 6 if commit_id == new else 4
                if (item["commit"] != commit_id or item["lines"] != [number, number]
                        or item["status"] != expected or item["exit_code"] != 0):
                    raise ValueError(f"Unexpected {role} result for {label}.")
            start = report["runs"]["base"]["lines"][0]
            print(f"{label}: line {start} -> {line}, command exits 0/0, Replay exits {code}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", type=Path,
                        help="Trusted directory containing SKILL.md and scripts/")
    try:
        check(parser.parse_args().skill.expanduser().resolve())
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        print(f"Install check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
