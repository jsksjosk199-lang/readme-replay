#!/usr/bin/env python3
"""Create two commits for a tiny CLI and replay the same quickstart at both."""

import argparse
import json
import os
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
    # Always build fixtures in the temporary repository, even from a Git hook.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", "-c", "core.hooksPath=" + os.devnull, "-C", str(repo), *args],
        check=True, capture_output=True, text=True, env=env,
    ).stdout.strip()


def commit(repo, message):
    git(repo, "add", "README.md", "tally.py")
    git(repo, "-c", "user.name=Replay demo", "-c", "user.email=demo@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def exact_demo():
    """Use just Python and Git. Both example programs exit zero."""
    with tempfile.TemporaryDirectory(prefix="replay-exact-") as folder:
        repo = Path(folder)
        git(repo, "init", "--quiet", "-b", "main")
        example = "from tally import status\nprint(status())\n"
        fence = chr(96) * 3
        markdown = "## Quick start\n\n" + fence + "python\n" + example + fence + "\n"
        (repo / "README.md").write_text(markdown, encoding="utf-8")
        revisions = []
        for word in ("already", "ready"):
            (repo / "tally.py").write_text(f"def status():\n    return {word!r}\n", encoding="utf-8")
            revisions.append(commit(repo, f"Return {word}"))
        review = repo / "review.json"
        runner = [sys.executable, "-I", "-B", "-X", "utf8", str(RUNNER)]
        inspected = subprocess.run([
            *runner, "inspect", "--repo", str(repo), "--python-example", "--line", "4",
            "--save-review", str(review), "--base", revisions[0], "--ref", revisions[1],
        ], capture_output=True, text=True, encoding="utf-8")
        if inspected.returncode:
            sys.stderr.write(inspected.stderr)
            return inspected.returncode
        data = json.loads(review.read_text(encoding="utf-8"))
        for role, revision in zip(("base", "target"), revisions):
            value = data["runs"][role]
            if value["snippet"] != example or value["commit"] != revision or value["shell"] != "python":
                raise ValueError("Unexpected demo selection")
        paired = subprocess.run([
            *runner, "run", "--repo", str(repo), "--review", str(review), "--expect-line", "ready",
        ], capture_output=True, text=True, encoding="utf-8")
        if paired.returncode:
            sys.stderr.write(paired.stderr or paired.stdout)
            return paired.returncode
        report = json.loads(paired.stdout)
        before, after = report["runs"]["base"], report["runs"]["target"]
        if not (report["same_fence"] and before["exit_code"] == after["exit_code"] == 0
                and before["status"] == "missing_expected_stdout" and after["status"] == "pass"
                and after["matched_stdout_line"] == 1):
            sys.stderr.write("The exact-line demo did not produce its expected result.\n")
            return 1
        print("Expected a complete stdout line: ready")
        print("Before   already   exit 0   missing_expected_stdout")
        print("After    ready     exit 0   pass")
        print("Same README, same exit code. Only the second output has the exact line.")
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("tally", "exact"), default="tally",
                        help="exact uses only Python and Git, with both runs exiting 0")
    if parser.parse_args().case == "exact":
        return exact_demo()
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
        review = repo / "replay-review.json"
        subprocess.run([
            sys.executable, str(RUNNER), "inspect", *common, "--save-review", str(review),
        ], check=True, stdout=subprocess.DEVNULL)
        result = subprocess.run([
            sys.executable, str(RUNNER), "run", "--repo", str(repo), "--review", str(review), "--expect", "total=3",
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
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(f"Could not run the demo: {error}", file=sys.stderr)
        sys.exit(2)
