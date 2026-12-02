#!/usr/bin/env python3
"""Create two commits for a tiny CLI and replay the same quickstart at both."""

import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile


RUNNER = Path(__file__).resolve().parents[1] / "skills" / "readme-replay" / "scripts" / "replay.py"
README = """# Tally

## Quick start

```{fence}
{python} tally.py --format compact{transcript}
```
"""
PROGRAM = """import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--format", choices={formats}, default="text")
args = parser.parse_args()
print("total=3" if args.format == "compact" else "Total: 3")
"""


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
    ).stdout.strip()


def commit(repo, message):
    git(repo, "add", "README.md", "tally.py")
    git(repo, "-c", "user.name=Replay demo", "-c", "user.email=demo@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def main():
    # Quote the interpreter's full path so the demo uses the very Python that started it.
    if sys.platform == "win32" and shutil.which("pwsh"):
        executable = sys.executable.replace("'", "''")
        command = {"fence": "pwsh", "python": f"& '{executable}'", "transcript": ""}
    else:
        command = {
            "fence": "console",
            "python": "$ " + shlex.quote(Path(sys.executable).as_posix()),
            "transcript": "\ntotal=3",
        }
    with tempfile.TemporaryDirectory(prefix="replay-demo-") as folder:
        repo = Path(folder)
        git(repo, "init", "--quiet")
        (repo / "README.md").write_text(README.format(**command), encoding="utf-8")
        program = repo / "tally.py"
        program.write_text(PROGRAM.format(formats='["text"]'), encoding="utf-8")
        base = commit(repo, "Tally prints text")
        program.write_text(PROGRAM.format(formats='["text", "compact"]'), encoding="utf-8")
        target = commit(repo, "Accept compact output")
        common = ["--repo", str(repo), "--base", base, "--ref", target]
        inspection = subprocess.check_output([sys.executable, str(RUNNER), "inspect", *common], text=True)
        reviewed = json.loads(inspection)["runs"]
        result = subprocess.run([
            sys.executable, str(RUNNER), "run", *common,
            "--base-digest", reviewed["base"]["digest"], "--digest", reviewed["target"]["digest"],
            "--expect", "total=3",
        ], capture_output=True, text=True)
        if result.returncode:
            sys.stderr.write(result.stderr or result.stdout)
            return result.returncode
        sys.stdout.write(result.stdout)
        evidence = json.loads(result.stdout)
        base_run, target_run = evidence["runs"]["base"], evidence["runs"]["target"]
        ok = (
            evidence["same_fence"] and base_run["exit_code"] == 2 and base_run["failure_line"] == 6
            and not base_run["expected_stdout_matched"]
            and target_run["status"] == "pass" and target_run["expected_stdout_matched"]
        )
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
