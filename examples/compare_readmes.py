#!/usr/bin/env python3
"""Compare direct CLI argument lists in two Markdown files at one Git commit.

Exit 0 for matching inventories or steps, 1 for differences, 2 for incomplete coverage.
No documented command, shell or parser adapter is invoked.
"""
import argparse
from collections import Counter
from itertools import zip_longest
import json
from pathlib import Path, PurePosixPath
import re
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


def steps(args, paths):
    """Compare the first supported shell fence under each named heading."""
    # Import the selector and lexer only from this trusted copy of the project.
    # The target checkout contributes Git blobs, never code on the import path.
    sys.path.insert(0, str(AUDIT.parent))
    try:
        import audit
        import replay
    finally:
        sys.path.pop(0)

    try:
        repo = Path(args.repo).resolve()
        commit = audit.git(repo, "rev-parse", "--verify", "--end-of-options",
                           args.ref + "^{commit}").decode("ascii").strip()
        if not audit.OBJECT_ID.fullmatch(commit):
            raise Incomplete("Check the Git ref.")
        scopes = [audit.scan_root(path) for path in paths]
        docs = {name: text for name, _, text in audit.documents_at(repo, commit, scopes)}
        if set(docs) != set(paths):
            raise Incomplete("Choose two tracked Markdown files.")
    except audit.AuditError:
        raise Incomplete("Check the Git ref and tracked Markdown paths.") from None

    rows, ranges = [], []
    for side, path, heading in zip(("Source", "Translation"), paths, args.steps):
        try:
            fence = replay.select_fence(docs[path], heading, 1)
        except replay.ReplayError:
            raise Incomplete(f"{side} needs a unique heading and a closed shell block.") from None
        if fence.mode != "bash":
            raise Incomplete(f"{side} needs a sh, bash or shell block.")
        calls = []
        for number, line in enumerate(fence.body.split("\n"), fence.first_line):
            text = line.lstrip(" \t")
            if not text or text.startswith("#"):
                continue
            try:
                argv, _, pipeline, _ = audit.direct_argv(text, {})
            except audit.AuditError:
                raise Incomplete(f"{side} L{number} needs a single literal command.") from None
            # Only compare simple one-line invocations. A partial or skipped step
            # could otherwise make two different tutorials look the same.
            if (pipeline or not argv or not re.match(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:[ \t]|$)", text)
                    or argv[0] in {"if", "then", "elif", "else", "fi", "for", "in", "while",
                                   "until", "do", "done", "case", "esac", "select", "function",
                                   "time", "coproc"}):
                raise Incomplete(f"{side} L{number} needs a single direct command.")
            if len(calls) >= audit.MAX_CASES:
                raise Incomplete(f"{side} exceeds the step limit.")
            calls.append({"line": number, "argv": argv})
        if not calls:
            raise Incomplete(f"{side} has no steps to compare.")
        rows.append(calls)
        end = f"-{fence.last_line}" if fence.last_line != fence.first_line else ""
        ranges.append(f"{side} L{fence.first_line}{end}")
    print("First supported shell blocks | " + " | ".join(ranges))
    return commit, rows


def first_token(a, b):
    first = next((i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), min(len(a), len(b)) + 1)
    print(f"First differing token: {first} (the program is token 1).")


def compare_steps(source, translation):
    for i, (left, right) in enumerate(zip_longest(source, translation), 1):
        if left and right and left["argv"] == right["argv"]:
            continue
        a = f"Source L{left['line']}" if left else "Source ended"
        b = f"Translation L{right['line']}" if right else "Translation ended"
        print(f"DIFFER. First differing step: {i} ({a}, {b}). No commands ran.")
        if left and right:
            first_token(left["argv"], right["argv"])
        return 1
    print("MATCH. Same steps and arguments in the same order. No commands ran.")
    return 0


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
    check = parser.add_mutually_exclusive_group(required=True)
    check.add_argument("--command", help="compare a program's calls across both files, ignoring order")
    check.add_argument("--steps", nargs=2, metavar=("SOURCE_HEADING", "TRANSLATION_HEADING"),
                       help="compare ordered commands in the first supported shell block under each heading")
    parser.add_argument("--join-options", action="store_true", help="allow supported indented option lines")
    args = parser.parse_args()
    if args.steps and args.join_options:
        parser.error("--join-options is available only with --command")
    paths = [PurePosixPath(name).as_posix() for name in (args.source, args.translation)]
    try:
        if paths[0] == paths[1]:
            raise Incomplete("Choose two different files.")
        commit, (source, translation) = steps(args, paths) if args.steps else scan(args, paths)
    except Incomplete as error:
        print(f"INCOMPLETE. {error}", file=sys.stderr)
        return 2
    except (OSError, ImportError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        print("INCOMPLETE. Could not read the command inventory.", file=sys.stderr)
        return 2

    print(f"Commit {commit[:12]} | source {len(source)} | translation {len(translation)}")
    if args.steps:
        return compare_steps(source, translation)
    left, right = extras(source, translation), extras(translation, source)
    if not left and not right:
        print("MATCH. Same argument lists and counts. Order ignored. No commands ran.")
        return 0
    print("DIFFER. Review the unmatched calls. No commands ran.")
    for side, unmatched in (("Source", left), ("Translation", right)):
        if unmatched:
            print(f"{side} only: {lines(unmatched)}")
    if len(left) == len(right) == 1:
        first_token(left[0]["argv"], right[0]["argv"])
    return 1


if __name__ == "__main__":
    sys.exit(main())
