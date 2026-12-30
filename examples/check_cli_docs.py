#!/usr/bin/env python3
"""Check committed examples with Readme Replay's own argparse parser. No commands run."""

import argparse
from collections import Counter
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
RUNNER = "skills/readme-replay/scripts/replay.py"
GUIDES = ("docs/field-test.md", "docs/github-actions.md", "docs/python-prompts.md")


def accepts(parser, argv):
    # These spellings all reach parser_for_cli(). Never load code named in a document.
    if len(argv) < 3 or argv[0] != "python" or argv[1] not in {RUNNER, "readme-replay.pyz", "../readme-replay.pyz"}:
        return False
    if argv[2] not in {"inspect", "run", "workflow"} or any(x in {"-h", "--help"} for x in argv[3:]):
        return False
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        try:
            parser.parse_args(argv[2:])
        except SystemExit:
            return False
    return True


def adapter():
    # Only the reviewed parser in this checkout runs, even when --repo points elsewhere.
    parser = runpy.run_path(str(ROOT / RUNNER))["parser_for_cli"]()
    inventory = json.load(sys.stdin)
    if inventory.get("schema") != "readme-replay/command-inventory-v1" or inventory["program"] != "python":
        raise ValueError("Expected a Python command inventory")
    rows = [{"id": item["id"], "accepted": accepts(parser, item["argv"])} for item in inventory["cases"]]
    print(json.dumps({"schema": "readme-replay/parser-results-v1", "results": rows}))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=ROOT, help="Git checkout containing the guides")
    ap.add_argument("--ref", default="HEAD", help="committed guide revision")
    ap.add_argument("--scan", action="append", help="Markdown path to check instead of the three guides (repeatable)")
    args = ap.parse_args()
    cmd = [sys.executable, "-I", str(ROOT / RUNNER), "audit", "--repo", str(args.repo),
           "--ref", args.ref, "--command", "python", "--validator", sys.executable,
           "--validator-arg=-I", "--validator-arg", str(Path(__file__).resolve()), "--validator-arg=--adapter"]
    for path in args.scan or GUIDES:
        cmd.extend(["--scan", path])
    result = subprocess.run(cmd, capture_output=True, timeout=120, check=False)
    if not result.stdout:
        print("Could not read the selected Git revision and paths.", file=sys.stderr)
        return 2
    report = json.loads(result.stdout)
    for item in report["diagnostics"]:
        if "path" in item and "line" in item:
            print(f"{item['path']}:{item['line']}  incomplete inventory", file=sys.stderr)
    status = report["validation"]
    if result.returncode not in (0, 1) or status["status"] not in ("passed", "failed"):
        print("Parser check incomplete. Check the selected files and adapter.", file=sys.stderr)
        return 2

    rows = {item["id"]: item["accepted"] for item in status["results"]}
    total, accepted = Counter(), Counter()
    for item in report["cases"]:
        path = item["path"]
        total[path] += 1
        if rows[item["id"]]:
            accepted[path] += 1
        else:
            print(f"{path}:{item['line']}  rejected arguments or unsupported entry point")
    missing = False
    for doc in report["documents"]:
        path = doc["path"]
        if total[path] == 0:
            print(f"{path}  no matching Python commands", file=sys.stderr)
            missing = True
        else:
            print(f"{path}  {accepted[path]}/{total[path]} accepted")
    print(f"{report['commit'][:12]}  {status['accepted']}/{sum(total.values())} accepted. No examples executed.")
    return 2 if missing else result.returncode


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--adapter"]:
        adapter()
    else:
        sys.exit(main())
