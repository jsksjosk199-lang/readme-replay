#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Readme Replay; see the repository LICENSE for the full license notice.
"""Inventory documented CLI arguments and optionally check them with a trusted parser adapter.

This module never runs documented commands or evaluates shell expansions. It
can be used on its own, or through `replay.py audit` (Python 3.10+, Git).
"""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile


MANIFEST_SCHEMA = "readme-replay/command-inventory-v1"
RESULT_SCHEMA = "readme-replay/parser-results-v1"
POSIX_LABELS = {"bash", "sh", "shell", "zsh", "console", "shell-session"}
OTHER_SHELL_LABELS = {"powershell", "pwsh", "ps1", "fish", "cmd", "batch", "bat"}
CONSOLE_LABELS = {"console", "shell-session"}
MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdx"}
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
OBJECT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
MAX_FILES = 500
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_CASES = 10000


class AuditError(Exception):
    """A scan or adapter could not establish its claimed scope."""


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    result = subprocess.run(["git", "-C", str(repo), *args], check=False,
                            capture_output=True, env=env, timeout=90)
    if result.returncode:
        raise AuditError(f"Git {args[0]} could not read the requested committed files.")
    return result.stdout


def scan_root(value):
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or ":" in value or "\\" in value:
        raise AuditError("--scan must be a repository-relative file or directory, not a glob or outside path.")
    if any(c in value for c in "*?[]"):
        raise AuditError("--scan accepts literal paths, not globs.")
    return path.as_posix()


def documents_at(repo, commit, scopes):
    entries = {}
    raw = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit)
    for entry in raw.rstrip(b"\0").split(b"\0") if raw else []:
        header, name = entry.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split(" ")
        name = name.decode("utf-8")
        entries[name] = (mode, kind, oid)
    selected = set()
    for scope in scopes:
        matches = [name for name in entries if scope == "." or name == scope or name.startswith(scope + "/")]
        markdown = [name for name in matches if PurePosixPath(name).suffix.lower() in MARKDOWN_SUFFIXES]
        if not markdown:
            raise AuditError(f"No tracked Markdown documents match {scope!r}.")
        selected.update(markdown)
    if len(selected) > MAX_FILES:
        raise AuditError(f"Select at most {MAX_FILES} Markdown documents per audit.")
    total = 0
    for name in sorted(selected):
        mode, kind, oid = entries[name]
        if kind != "blob" or mode not in {"100644", "100755"} or not OBJECT_ID.fullmatch(oid):
            raise AuditError(f"{name}: only ordinary tracked Markdown files are supported (no symlinks).")
        size = int(git(repo, "cat-file", "-s", oid))
        total += size
        if size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            raise AuditError("Markdown scan exceeds the per-file or total byte limit; narrow --scan.")
        yield name, oid, git(repo, "cat-file", "blob", oid).decode("utf-8-sig")


def fenced_blocks(markdown):
    """Yield shell-labelled fences, including whether a closing fence was seen."""
    active = None
    for number, raw in enumerate(markdown.split("\n"), 1):
        line = raw.removesuffix("\r")
        if active is not None:
            marker, label, opener, body = active
            if re.fullmatch(r" {0,3}" + re.escape(marker[0]) + r"{" + str(len(marker)) + r",}[ \t]*", line):
                if label in POSIX_LABELS | OTHER_SHELL_LABELS:
                    yield label, opener, body, True
                active = None
            elif label in POSIX_LABELS | OTHER_SHELL_LABELS:
                body.append((number, line))
            continue
        match = FENCE.match(line)
        if match:
            _, marker, info = match.groups()
            if marker[0] == "`" and "`" in info:
                continue
            label = info.strip().split(maxsplit=1)[0].lower() if info.strip() else ""
            active = (marker, label, number, [])
    if active is not None and active[1] in POSIX_LABELS | OTHER_SHELL_LABELS:
        _, label, opener, body = active
        yield label, opener, body, False


def direct_invocation(line, label, program):
    candidate = line.lstrip()
    if label in CONSOLE_LABELS and not candidate.startswith("$ "):
        return None
    if candidate.startswith("$ "):
        candidate = candidate[2:].lstrip()
    if re.match(re.escape(program) + r"(?:$|[ \t|&;<>])", candidate):
        return candidate
    return None


def direct_argv(source, replacements, *, option_lines=None):
    """Conservatively lex one direct POSIX command, never a shell program.

    Stop at a single unquoted pipeline, and label that suffix as unvalidated.
    Unsupported syntax fails closed. Exact dynamic-token substitutions are
    representative literal arguments for the parser, never evaluated values.
    """
    def check_line(line):
        if any(ord(c) < 32 and c != "\t" for c in line):
            raise AuditError("control characters in a command are unsupported")

    check_line(source)
    words, applied = [], []
    end_line = None
    start, quote, dynamic = None, None, False
    value = []
    pipeline = False
    i = 0

    def begin(index):
        nonlocal start
        if start is None:
            start = index

    def finish(end):
        nonlocal start, dynamic, value
        if start is None:
            return
        raw = source[start:end]
        if dynamic:
            if raw not in replacements:
                raise AuditError(f"dynamic shell token {raw!r}; supply an explicit --replace-token representative or revise the example")
            words.append(replacements[raw])
            applied.append({"token": raw, "literal": replacements[raw]})
        else:
            words.append("".join(value))
        start, dynamic, value = None, False, []

    while i < len(source):
        char = source[i]
        if quote == "'":
            if char == "'":
                quote = None
            else:
                value.append(char)
            i += 1
            continue
        if quote == '"':
            if char == '"':
                quote = None
            elif char == "\\":
                if i + 1 == len(source):
                    raise AuditError("multiline shell continuation is unsupported; use a complete command on one line")
                following = source[i + 1]
                if following not in '$`"\\':
                    value.append("\\")
                value.append(following)
                i += 1
            else:
                if char in "$`":
                    dynamic = True
                value.append(char)
            i += 1
            continue
        if char in " \t":
            finish(i)
        elif char == "#" and start is None:
            break
        elif char == "|":
            if not source[i + 1:].strip() or source[i + 1:].lstrip().startswith(("|", "&")):
                raise AuditError("unsupported shell chaining or incomplete pipeline")
            finish(i)
            pipeline = True
            break
        elif char in "&;<>()":
            if (char == "&" and not source.startswith("&&", i)
                    and "".join(value).startswith(("http://", "https://"))):
                raise AuditError("unquoted & splits the shell command; quote the full URL including the query string")
            raise AuditError("shell chaining, redirections, unquoted substitutions and control constructs are unsupported")
        elif char in "'\"":
            begin(i)
            quote = char
        elif char == "\\":
            if i + 1 == len(source):
                # Accept only a standalone backslash between complete words.
                # Consume from this fence only, never from another code block.
                if option_lines is None or start is not None or not words:
                    raise AuditError("unsupported multiline shell continuation; use one line or --join-options for indented flags")
                end_line, source = next(option_lines, (None, ""))
                if not re.match(r"^[ \t]+--?[A-Za-z0-9]", source):
                    raise AuditError("expected an indented option after the continuation backslash")
                check_line(source)
                i = 0
                continue
            if option_lines is not None and not source[i + 1:].strip(" \t"):
                raise AuditError("trailing whitespace after a backslash does not continue a command")
            begin(i)
            value.append(source[i + 1])
            i += 1
        else:
            begin(i)
            if char in "$`*?[]{}" or (char == "~" and start == i):
                dynamic = True
            value.append(char)
        i += 1
    if quote is not None:
        raise AuditError("unclosed or multiline shell quote; use a complete command on one line")
    finish(i)
    return words, applied, pipeline, end_line


def collect(repo, commit, scopes, program, replacements, *, join_options=False):
    result = {"schema": MANIFEST_SCHEMA, "commit": commit, "program": program,
              "documents": [], "cases": [], "diagnostics": [],
              "scope": "direct named POSIX commands at the beginning of fenced lines; pipeline tails and runtime behavior are not checked"}
    used = set()
    for path, blob, markdown in documents_at(repo, commit, scopes):
        result["documents"].append({"path": path, "blob": blob})
        for label, opener, body, closed in fenced_blocks(markdown):
            if not closed:
                result["diagnostics"].append({"path": path, "line": opener, "reason": "unclosed shell fence"})
                continue
            lines = iter(body)
            for number, line in lines:
                candidate = direct_invocation(line, label, program)
                if candidate is None:
                    continue
                try:
                    if label not in POSIX_LABELS:
                        raise AuditError(f"{label} shell syntax is not supported by the POSIX scanner")
                    join = join_options and label not in CONSOLE_LABELS and not line.lstrip().startswith("$ ")
                    argv, applied, pipeline, end_line = direct_argv(
                        candidate, replacements, option_lines=lines if join else None)
                    if not argv or argv[0] != program:
                        raise AuditError("not an unambiguous direct command")
                    used.update(item["token"] for item in applied)
                    if len(result["cases"]) >= MAX_CASES:
                        raise AuditError(f"More than {MAX_CASES} commands; narrow --scan.")
                    result["cases"].append({"id": len(result["cases"]) + 1,
                                            "path": path, "line": number, "argv": argv,
                                            "substitutions": applied, "pipeline_tail_not_checked": pipeline})
                    if end_line is not None:
                        result["cases"][-1]["end_line"] = end_line
                except AuditError as error:
                    result["diagnostics"].append({"path": path, "line": number, "reason": str(error)})
    for raw in sorted(set(replacements) - used):
        result["diagnostics"].append({"reason": f"unused --replace-token {raw!r}; remove or review the substitution"})
    if not result["cases"]:
        result["diagnostics"].append({"reason": f"no supported direct {program!r} commands found; refusing an empty check"})
    result["inventory_complete"] = not result["diagnostics"]
    return result


def unique_json_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise AuditError("duplicate JSON field in parser adapter response")
        result[key] = value
    return result


def validate(manifest, executable, arguments, timeout):
    """Send structured argv as data only to the explicitly chosen adapter."""
    resolved = shutil.which(executable)
    if not resolved:
        raise AuditError("trusted parser adapter executable was not found")
    # Following a venv symlink here would launch the base Python after changing cwd.
    resolved = str(Path(resolved).absolute())
    keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG", "LC_ALL", "TZ"}
    with tempfile.TemporaryDirectory(prefix="readme-replay-parser-") as folder:
        env = {k: v for k, v in os.environ.items() if k.upper() in keep}
        env.update(HOME=folder, USERPROFILE=folder, TMPDIR=folder, TMP=folder, TEMP=folder, PYTHONUTF8="1")
        result = subprocess.run([resolved, *arguments], input=json.dumps(manifest).encode("utf-8"),
                                capture_output=True, check=False, timeout=timeout, cwd=folder, env=env)
    if result.returncode:
        raise AuditError(f"parser adapter failed (exit {result.returncode}); no parser acceptance established")
    if len(result.stdout) > MAX_TOTAL_BYTES:
        raise AuditError("parser adapter response exceeds the size limit")
    try:
        response = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=unique_json_fields)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise AuditError("parser adapter did not return valid response JSON") from error
    if not isinstance(response, dict) or response.get("schema") != RESULT_SCHEMA or not isinstance(response.get("results"), list):
        raise AuditError(f"parser adapter must return the {RESULT_SCHEMA} protocol")
    expected = {case["id"] for case in manifest["cases"]}
    outcomes = {}
    for item in response["results"]:
        if (not isinstance(item, dict) or type(item.get("id")) is not int or item["id"] in outcomes
                or item["id"] not in expected or type(item.get("accepted")) is not bool
                or ("message" in item and not isinstance(item["message"], str))):
            raise AuditError("parser adapter must return exactly one valid outcome per case ID")
        outcomes[item["id"]] = {"id": item["id"], "accepted": item["accepted"],
                                 "message": item.get("message", "")[:2000]}
    if set(outcomes) != expected:
        raise AuditError("parser adapter omitted one or more case IDs")
    failures = [outcomes[i] for i in sorted(outcomes) if not outcomes[i]["accepted"]]
    return {"status": "failed" if failures else "passed", "accepted": len(expected) - len(failures),
            "rejected": len(failures), "results": [outcomes[i] for i in sorted(outcomes)]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="local Git repository")
    parser.add_argument("--ref", default="HEAD", help="committed revision to scan")
    parser.add_argument("--scan", action="append", help="tracked Markdown file or directory (repeatable; default README.md)")
    parser.add_argument("--command", required=True, help="literal CLI executable name shown at the start of a line")
    parser.add_argument("--join-options", action="store_true",
                        help="include indented option lines after a standalone trailing backslash in unprompted POSIX examples")
    parser.add_argument("--replace-token", action="append", nargs=2, default=[], metavar=("RAW_TOKEN", "LITERAL_ARG"),
                        help="explicit representative argument for one exact dynamic shell token; never evaluated")
    method = parser.add_mutually_exclusive_group(required=True)
    method.add_argument("--inventory-only", action="store_true", help="extract argv; do not claim parser validation")
    method.add_argument("--validator", help="explicit trusted parser adapter executable; receives JSON over stdin, not a shell command")
    parser.add_argument("--validator-arg", action="append", default=[], help="literal argument for trusted adapter (repeatable)")
    parser.add_argument("--validator-timeout", type=int, default=60, help="adapter timeout in seconds (1-300)")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.command):
        parser.error("--command must be a literal executable basename")
    if args.validator_arg and not args.validator:
        parser.error("--validator-arg requires --validator")
    if not 1 <= args.validator_timeout <= 300:
        parser.error("--validator-timeout must be 1-300 seconds")
    replacements = {}
    for raw, literal in args.replace_token:
        if not raw or raw in replacements or any(c in "\r\n\0" for c in raw + literal):
            parser.error("replacement tokens must be unique, nonempty, single-line tokens with literal arguments")
        replacements[raw] = literal
    try:
        scopes = [scan_root(item) for item in (args.scan or ["README.md"])]
        root = Path(args.repo).resolve()
        commit = git(root, "rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}").decode("ascii").strip()
        if not OBJECT_ID.fullmatch(commit):
            raise AuditError("Git returned an unexpected commit ID")
        manifest = collect(root, commit, scopes, args.command, replacements, join_options=args.join_options)
        manifest["validation"] = {"status": "not_run"}
        code = 2 if not manifest["inventory_complete"] else 0
        if args.validator and not code:
            try:
                manifest["validation"] = validate(manifest, args.validator, args.validator_arg, args.validator_timeout)
                code = 1 if manifest["validation"]["status"] == "failed" else 0
            except (AuditError, OSError, subprocess.TimeoutExpired) as error:
                manifest["validation"] = {"status": "error", "reason": str(error)}
                code = 2
        elif args.validator and code:
            manifest["validation"] = {"status": "blocked", "reason": "inventory diagnostics must be resolved first"}
        print(json.dumps(manifest, ensure_ascii=True, indent=2))
        return code
    except (AuditError, OSError, UnicodeError, subprocess.TimeoutExpired, ValueError) as error:
        print(f"readme-replay audit: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
