#!/usr/bin/env python3
"""Compare direct CLI argument lists in two Markdown files at one Git commit.

Exit 0 for matching inventories, 1 for differences, 2 for incomplete coverage.
No documented command, shell or parser adapter is invoked.
"""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys


AUDIT = Path(__file__).resolve().parents[1] / "skills/readme-replay/scripts/audit.py"


class Incomplete(ValueError):
    """A useful comparison needs two distinct, readable, nonempty inventories."""


def scan(args, paths):
    # Keep the scanner in this trusted copy, even when --repo points elsewhere.
    command = [
        sys.executable, "-I", "-B", "-X", "utf8", str(AUDIT),
        "--repo=" + args.repo, "--ref=" + args.ref, "--command=" + args.command,
        "--scan=" + paths[0], "--scan=" + paths[1], "--inventory-only",
    ]
    if args.join_options:
        command.append("--join-options")
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=180, text=True, encoding="utf-8", errors="replace")
    # Raw diagnostics can include arguments. Keep them out of the summary.
    if result.returncode not in (0, 2) or not result.stdout:
        raise Incomplete("Check the Git ref, tracked files, program name and audit.py location.")
    report = json.loads(result.stdout)
    if (report["schema"] != "readme-replay/command-inventory-v1"
            or report["validation"]["status"] != "not_run"
            or {item["path"] for item in report["documents"]} != set(paths)):
        raise Incomplete("Choose two tracked Markdown files, not directories.")
    for entry in report["diagnostics"]:
        if "line" in entry and entry.get("path") in paths:
            side = "Source" if entry["path"] == paths[0] else "Translation"
            raise Incomplete(f"{side} L{entry['line']} needs review. Check the inventory locally.")
    if result.returncode or not report["inventory_complete"] or report["diagnostics"]:
        raise Incomplete("No usable pair of inventories. Check the direct invocations locally.")
    rows = [[], []]
    for item in report["cases"]:
        index = paths.index(item["path"])
        if item["pipeline_tail_not_checked"] or item["substitutions"]:
            side = "Source" if index == 0 else "Translation"
            raise Incomplete(f"{side} L{item['line']} has a partial or substituted command.")
        rows[index].append(item)
    for side, items in zip(("Source", "Translation"), rows):
        if not items:
            raise Incomplete(f"{side} has no supported direct calls for this program.")
    return report["commit"], rows


def extras(items, other):
    """Cancel identical argv values by occurrence. Keep duplicates and source order."""
    available = Counter(tuple(row["argv"]) for row in other)
    remaining = []
    for row in items:
        key = tuple(row["argv"])
        if available[key]:
            available[key] -= 1
        else:
            remaining.append(row)
    return remaining


def lines(items):
    result = []
    for row in items[:8]:
        end = f"-{row['end_line']}" if "end_line" in row else ""
        result.append(f"L{row['line']}{end}")
    if len(items) > 8:
        result.append(f"and {len(items) - 8} more")
    return ", ".join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", default=".", help="local Git repository")
    parser.add_argument("--ref", default="HEAD", help="committed revision to check")
    parser.add_argument("--source", default="README.md", help="source file, relative to the Git root")
    parser.add_argument("--translation", default="README.zh-CN.md", help="other file, relative to the Git root")
    parser.add_argument("--command", required=True, help="program name, e.g. gh or npm")
    parser.add_argument("--join-options", action="store_true", help="allow supported indented option lines")
    args = parser.parse_args()
    paths = [PurePosixPath(name).as_posix() for name in (args.source, args.translation)]
    try:
        if paths[0] == paths[1]:
            raise Incomplete("Choose two different files.")
        commit, (source, translation) = scan(args, paths)
    except Incomplete as error:
        print(f"INCOMPLETE. {error}", file=sys.stderr)
        return 2
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        print("INCOMPLETE. Could not read the command inventory.", file=sys.stderr)
        return 2

    left, right = extras(source, translation), extras(translation, source)
    print(f"Commit {commit[:12]} | source {len(source)} | translation {len(translation)}")
    if not left and not right:
        print("MATCH. Same argument lists and counts. Order ignored. No commands ran.")
        return 0
    print("DIFFER. Review the unmatched calls. No commands ran.")
    for side, unmatched in (("Source", left), ("Translation", right)):
        if unmatched:
            print(f"{side} only: {lines(unmatched)}")
    if len(left) == len(right) == 1:
        a, b = left[0]["argv"], right[0]["argv"]
        first = next((i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), min(len(a), len(b)) + 1)
        print(f"First differing token: {first} (the program is token 1).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
