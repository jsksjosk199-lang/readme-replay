#!/usr/bin/env python3
"""Run a small, local pnpm workspace against an existing Readme Replay CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


FENCE = chr(96) * 3
MARKER = "reservation total confirmed"
STRICT = "pnpm --filter @demo/{} --fail-if-no-match test"
CASES = (
    ("intended", STRICT.format("seats")),
    ("missing", "pnpm --filter @demo/seat test"),
    ("strict", STRICT.format("seat")),
    ("other", STRICT.format("clock")),
)


def outcome(code, status):
    return {"exit": code, "status": status}


PASS = outcome(0, "pass")
MISSING = outcome(0, "missing_expected_stdout")
EXPECTED = {
    "output": {"base": MISSING, "target": PASS},
    "count": {"base": PASS, "target": PASS},
    "no-match": {"base": MISSING, "target": outcome(1, "nonzero_exit")},
    "regression": {"base": PASS, "target": MISSING},
}


def command(repo, *args):
    # A caller running under a Git hook may have GIT_DIR or GIT_INDEX_FILE set.
    environment = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(args, cwd=repo, text=True, env=environment, capture_output=True, timeout=80,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)


def git(repo, *args):
    result = command(repo, "git", "-c", "user.name=Workspace example", "-c", "user.email=example@example.invalid",
                     "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + ("NUL" if sys.platform == "win32" else "/dev/null"),
                     "-c", "commit.gpgsign=false", *args)
    result.check_returncode()
    return result.stdout.strip()


def workspace(root):
    git(root, "init", "--quiet", "-b", "main")
    (root / "package.json").write_text('{"name":"workspace-example","private":true}\n', encoding="utf-8")
    (root / "pnpm-workspace.yaml").write_text("packages:\n  - 'packages/*'\n", encoding="utf-8")
    cases = [
        ("seats", "reserves the last seat", 'const free = new Set(["B2"]);\n  free.delete("B2");\n  assert.equal(free.size, 0);', MARKER),
        ("clock", "formats a time", 'assert.equal(new Date(0).toISOString().slice(11, 16), "00:00");', "time format confirmed"),
    ]
    for package, title, check, marker in cases:
        path = root / "packages" / package
        path.mkdir(parents=True)
        data = {"name": "@demo/" + package, "version": "1.0.0", "private": True,
                "scripts": {"test": "node --test test.mjs"}}
        (path / "package.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        script = ('import test from "node:test";\nimport assert from "node:assert/strict";\n\n'
                  f'test({json.dumps(title)}, () => {{\n  {check}\n  console.log({json.dumps(marker)});\n}});\n')
        (path / "test.mjs").write_text(script, encoding="utf-8")
    commits = {}
    for label, line in CASES:
        (root / "README.md").write_text(f"# Test the seat allocation\n\n{FENCE}sh\n{line}\n{FENCE}\n", encoding="utf-8")
        git(root, "add", "README.md", "pnpm-workspace.yaml", "package.json", "packages")
        git(root, "commit", "--quiet", "-m", f"Document the {label} selection")
        commits[label] = git(root, "rev-parse", "HEAD")
    return commits


def replay(root, cli, before, after, mode):
    path = root.parent / "review.json"
    path.unlink(missing_ok=True)
    target, base = after[1], before[1]
    args = (sys.executable, str(cli))
    inspect = command(root, *args, "inspect", "--repo", ".", "--base", base, "--ref", target,
                      "--base-line", "4", "--line", "4", "--save-review", str(path))
    inspect.check_returncode()
    pair = json.loads(path.read_text(encoding="utf-8"))["runs"]
    for key, (label, commit) in (("base", before), ("target", after)):
        row = pair[key]
        if row["commit"] != commit or row["shell"] != "bash" or row["snippet"] != dict(CASES)[label] + "\n":
            raise RuntimeError("Unexpected command in the generated example. Nothing was run.")
    result = command(root, *args, "run", "--repo", ".", "--review", str(path), *mode)
    if result.returncode not in (0, 1) or not result.stdout:
        raise RuntimeError("The runner could not finish. Check Python, Git, Bash, Node and pnpm.")
    doc = json.loads(result.stdout)["runs"]
    return {role: outcome(doc[role]["exit_code"], doc[role]["status"]) for role in ("base", "target")}


def experiment(cli):
    with tempfile.TemporaryDirectory(prefix="pnpm docs ") as temp:
        root = Path(temp) / "demo"
        root.mkdir()
        ids = workspace(root)

        def pair(key):
            return key, ids[key]

        rows = {}
        for name, args in (("output", ["--expect", MARKER]), ("count", ["--min-node-passes", "1"])):
            rows[name] = replay(root, cli, pair("other"), pair("intended"), args)
        rows["no-match"] = replay(root, cli, pair("missing"), pair("strict"), ["--expect", MARKER])
        rows["regression"] = replay(root, cli, pair("intended"), pair("other"), ["--expect", MARKER])
        return rows


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass a reviewed path to readme-replay.pyz or replay.py.")
    path = Path(sys.argv[1]).resolve(strict=True)
    results = experiment(path)
    print(json.dumps(results, indent=2))
    if results != EXPECTED:
        raise SystemExit("The results differ from the recorded runs. Check the CLI and tool versions.")
