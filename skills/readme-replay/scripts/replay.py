#!/usr/bin/env python3
"""Replay one reviewed Markdown example at one or two local Git revisions."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from functools import cache
from urllib.parse import quote


VERSION = "0.13.0-preview.1"
FENCE_MODES = {
    "bash": "bash", "sh": "bash", "shell": "bash",
    "powershell": "pwsh", "pwsh": "pwsh",
    "console": "console", "shell-session": "console",
}
PYTHON_FENCE_MODES = {"python": "python", "py": "python"}
TRANSCRIPT_FENCE_MODES = {"pycon": "python-transcript", "python-console": "python-transcript"}
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
GITHUB_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9_.-]+")
# Keep literal checks on v0.8.0. The Node option needs a newer Action commit.
CHECKOUT_ACTION = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
SETUP_PYTHON_ACTION = "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"
REPLAY_ACTION = "jsksjosk199-lang/readme-replay@111227bdb82e4e386d86abdf18fc03c756b3526d"
SETUP_NODE_ACTION = "actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce"
NODE_REPLAY_ACTION = "jsksjosk199-lang/readme-replay@7f14c41b935c367214a11dfcf3aeaae3a51633a9"
ALL_REPLAY_ACTION = "jsksjosk199-lang/readme-replay@09bdf9a863784debd87510b4067bf8ef1bece609"
EXACT_REPLAY_ACTION = "jsksjosk199-lang/readme-replay@f76524ddde608648fc975eff4c1a0419afb10cdb"
BASH_WRAPPER = """
snippet_path=$1
failure_path=$2
shift 2
trap 'status=$?; printf "%s" "$LINENO" > "$failure_path"; exit "$status"' ERR
source "$snippet_path"
"""
PWSH_PREAMBLE = """#Requires -Version 7.4
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
trap {
    if ($_.InvocationInfo.ScriptName -eq $PSCommandPath -and $_.InvocationInfo.ScriptLineNumber -gt 0) {
        [IO.File]::WriteAllText($env:README_REPLAY_FAILURE, [string]$_.InvocationInfo.ScriptLineNumber)
    }
    [Console]::Error.WriteLine($_.ToString())
    if ($_ -is [System.Management.Automation.ErrorRecord] -and $_.Exception -is [System.Management.Automation.NativeCommandExitException]) {
        exit $_.Exception.ExitCode
    }
    exit 1
}
"""
# A standalone Python file is executed by the interpreter running this tool.
# -I ignores user-site packages and PYTHONPATH; put the selected checkout's
# src/ and root on the import path instead of installing the project.
PYTHON_WRAPPER = """
import pathlib
import runpy
import sys

source, failure = sys.argv[1:3]
root = pathlib.Path.cwd()
sys.path[:0] = [str(root / "src"), str(root)]
sys.argv = [source]
try:
    runpy.run_path(source, run_name="__main__")
except SystemExit:
    raise
except BaseException as error:
    line = None
    if isinstance(error, SyntaxError) and error.filename == source:
        line = error.lineno
    else:
        tb = error.__traceback__
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == source:
                line = tb.tb_lineno
            tb = tb.tb_next
    if line is not None:
        pathlib.Path(failure).write_text(str(line), encoding="utf-8")
    raise
"""


# Keep doctest in the same isolated child as script mode. The parent receives
# counts and a line number, never an expected/actual diff from the example.
DOCTEST_WRAPPER = """
import doctest
import pathlib
import sys

source, failure, summary = map(pathlib.Path, sys.argv[1:4])
root = pathlib.Path.cwd()
sys.path[:0] = [str(root / "src"), str(root)]
sys.argv = [str(source)]


def mark(example):
    if not failure.exists():
        failure.write_text(str(example.lineno + 1), encoding="ascii")


class Runner(doctest.DocTestRunner):
    def report_failure(self, out, test, example, got):
        mark(example)

    def report_unexpected_exception(self, out, test, example, exc_info):
        mark(example)


parser = doctest.DocTestParser()
text = source.read_text(encoding="utf-8")
parts = parser.parse(text)
if any(isinstance(part, str) and part.strip() for part in parts):
    raise ValueError("Expected only doctest prompts and their output")
examples = [part for part in parts if isinstance(part, doctest.Example)]
skips = [example for example in examples if example.options.get(doctest.SKIP)]
if skips:
    mark(skips[0])
    summary.write_text(f"0 0 {len(skips)}", encoding="ascii")
    raise SystemExit(1)

test = doctest.DocTest(examples, {"__name__": "__main__"}, "README", str(source), 0, text)
result = Runner(verbose=False, optionflags=doctest.DONT_ACCEPT_TRUE_FOR_1).run(test)
summary.write_text(f"{result.attempted} {result.failed} 0", encoding="ascii")
raise SystemExit(int(result.failed != 0))
"""


class ReplayError(Exception):
    pass


REVIEW_FORMAT = "readme-replay/inspection-v1"
LINE_REVIEW_FORMAT = "readme-replay/inspection-v2"
PYTHON_REVIEW_FORMAT = "readme-replay/python-inspection-v1"
TRANSCRIPT_REVIEW_FORMAT = "readme-replay/python-transcript-v1"
REVIEW_OPTIONS = ("doc", "heading", "block", "line", "base_line", "ref", "base", "digest", "base_digest",
                  "python_example", "python_transcript")


@dataclass(frozen=True)
class Heading:
    level: int
    title: str


@dataclass(frozen=True)
class ShellFence:
    mode: str
    first_line: int
    last_line: int
    body: str
    closed: bool


@dataclass(frozen=True)
class Snippet:
    commit: str
    mode: str
    first_line: int
    last_line: int
    body: str

    @property
    def shell(self):
        if self.mode == "python-transcript":
            return "python"
        return "bash" if self.mode == "console" else self.mode

    @property
    def commands(self):
        return {
            self.first_line + offset: line[2:]
            for offset, line in enumerate(self.body.split("\n"))
            if line.startswith("$ ")
        }

    @property
    def script(self):
        if self.mode != "console":
            return self.body
        commands = self.commands
        return "".join(f"{commands.get(line, '')}\n" for line in range(self.first_line, self.last_line + 1))

    @property
    def digest(self):
        canonical = self.mode + "\n" + self.body
        if self.mode == "console":
            canonical += "\n" + self.script
        return hashlib.sha256(canonical.encode()).hexdigest()

    def evidence(self):
        result = {
            "commit": self.commit,
            "shell": self.shell,
            "lines": [self.first_line, self.last_line],
            "digest": self.digest,
        }
        if self.mode in ("console", "python", "python-transcript"):
            result["fence_mode"] = self.mode
        return result

    def inspection(self):
        inspected = {**self.evidence(), "snippet": self.body}
        if self.mode == "console":
            inspected["commands"] = {str(line): command for line, command in self.commands.items()}
        return inspected


def git(repo, *args, env=None):
    if env is None:
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env = {
        **env, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1",
    }
    result = subprocess.run(
        ["git", "-C", str(repo), *args], check=False, capture_output=True, env=env, timeout=90,
    )
    if result.returncode:
        raise ReplayError(f"Git {args[0]} failed (exit {result.returncode}). Check the repository, ref and document path.")
    return result.stdout


def scan_markdown(markdown, *, python_example=False, python_transcript=False):
    # Keep ordinal selection stable for existing script and shell reviews.
    if python_transcript:
        modes = TRANSCRIPT_FENCE_MODES
    else:
        modes = PYTHON_FENCE_MODES if python_example else FENCE_MODES
    open_fence = None
    for line_number, raw_line in enumerate(markdown.split("\n"), 1):
        line = raw_line.removesuffix("\r")
        if open_fence:
            marker, indentation, mode, opener, body = open_fence
            if re.fullmatch(r" {0,3}" + re.escape(marker[0]) + r"{" + str(len(marker)) + r",}[ \t]*", line):
                if mode:
                    yield ShellFence(mode, opener + 1, line_number - 1, "\n".join(body) + "\n", True)
                open_fence = None
            elif mode:
                leading_spaces = len(line) - len(line.lstrip(" "))
                body.append(line[min(indentation, leading_spaces):])
            continue

        fence = FENCE.match(line)
        if fence:
            padding, marker, label = fence.groups()
            if marker[0] == "`" and "`" in label:
                continue
            mode = modes.get(label.strip().lower())
            open_fence = (marker, len(padding), mode, line_number, [])
            continue

        heading = HEADING.match(line)
        if heading:
            level, title = heading.groups()
            yield Heading(len(level), re.sub(r"[ \t]+#+$", "", title))
    if open_fence and open_fence[2]:
        _, _, mode, opener, body = open_fence
        yield ShellFence(mode, opener + 1, line_number, "\n".join(body) + "\n", False)


def select_fence(markdown, heading_name, block_number, *, python_example=False, python_transcript=False):
    selected_level = None
    headings_found = 0
    blocks = []
    for entry in scan_markdown(markdown, python_example=python_example, python_transcript=python_transcript):
        if isinstance(entry, Heading):
            if selected_level is not None and entry.level <= selected_level:
                selected_level = None
            if entry.title == heading_name:
                headings_found += 1
                selected_level = entry.level
        elif selected_level is not None:
            blocks.append(entry)

    if headings_found != 1:
        raise ReplayError(f"Expected one ATX heading named {heading_name!r}, found {headings_found}.")
    kind = "Python transcript" if python_transcript else "Python" if python_example else "shell"
    if blocks and not blocks[-1].closed:
        raise ReplayError(f"The selected section contains an unclosed {kind} fence.")
    if block_number > len(blocks):
        raise ReplayError(f"Found {len(blocks)} supported {kind} fences under that heading. Check --block.")
    return blocks[block_number - 1]


def select_fence_at_line(markdown, line, *, python_example=False, python_transcript=False):
    kind = "Python transcript" if python_transcript else "Python" if python_example else "shell"
    for entry in scan_markdown(markdown, python_example=python_example, python_transcript=python_transcript):
        if not isinstance(entry, ShellFence):
            continue
        last = entry.last_line + int(entry.closed)
        if entry.first_line - 1 <= line <= last:
            if not entry.closed:
                raise ReplayError(f"The {kind} fence at document line {line} is unclosed.")
            return entry
    if not python_transcript:
        for entry in scan_markdown(markdown, python_transcript=True):
            if (isinstance(entry, ShellFence) and entry.closed
                    and entry.first_line - 1 <= line <= entry.last_line + 1):
                raise ReplayError(f"Python transcript at document line {line}. "
                                  "Inspect with --python-transcript instead, then use --min-doctests.")
    raise ReplayError(f"No supported {kind} fence at document line {line}. Use a line inside the fenced example.")


def find_matching_baseline(markdown, target):
    matches = [
        entry for entry in scan_markdown(markdown, python_example=target.mode == "python",
                                         python_transcript=target.mode == "python-transcript")
        if isinstance(entry, ShellFence) and entry.closed and (entry.mode, entry.body) == (target.mode, target.body)
    ]
    if len(matches) == 1:
        return matches[0]
    if matches:
        lines = ", ".join(str(entry.first_line) for entry in matches)
        raise ReplayError(f"Multiple identical baseline fences at document lines {lines}. Pass --base-line to choose one.")
    raise ReplayError("No identical baseline fence. Pass --base-line for a changed example.")


def load_snippet(repo, ref, doc, heading, block, *, line=None, same_as=None, python_example=False,
                 python_transcript=False):
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ReplayError("Git returned an unexpected commit ID.")
    markdown = git(repo, "show", f"{commit}:{doc}").decode("utf-8-sig")
    if same_as is not None:
        fence = find_matching_baseline(markdown, same_as)
    elif line is not None:
        fence = select_fence_at_line(markdown, line, python_example=python_example,
                                     python_transcript=python_transcript)
    else:
        fence = select_fence(markdown, heading, block, python_example=python_example,
                             python_transcript=python_transcript)
    if not fence.body.strip():
        raise ReplayError("The selected fence is empty.")
    if fence.mode == "python-transcript" and not fence.body.lstrip().startswith(">>> "):
        raise ReplayError("A Python transcript must start with a '>>> ' prompt. Review the fence before running.")
    snippet = Snippet(commit, fence.mode, fence.first_line, fence.last_line, fence.body)
    if snippet.mode == "console":
        if not snippet.commands:
            raise ReplayError("The selected console fence contains no lines starting with a '$ ' prompt.")
        if any(line == ">" or line.startswith("> ") for line in snippet.body.split("\n")):
            raise ReplayError("Console continuation prompts are unsupported. Select a Bash code fence for multiline commands.")
        if any(not command.strip() or command.rstrip().endswith("\\") for command in snippet.commands.values()):
            raise ReplayError("Each '$ ' prompt must contain one complete Bash command line.")
    return snippet


def clean_env(folder):
    keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG", "LC_ALL", "TZ"}
    return {
        **{key: value for key, value in os.environ.items() if key.upper() in keep},
        "HOME": str(folder), "USERPROFILE": str(folder),
        "TMP": str(folder), "TEMP": str(folder), "TMPDIR": str(folder),
        "TERM": "dumb", "PYTHONUTF8": "1",
    }


def resolve_shell(shell, override):
    if shell == "python":
        if not sys.executable:
            raise ReplayError("The Python interpreter running Readme Replay is unavailable.")
        # Do not resolve symlinks here: a virtual environment's executable
        # may link to a base interpreter with a different dependency set.
        return os.path.abspath(sys.executable)
    if shell == "bash":
        if override:
            executable = shutil.which(override)
        elif os.name == "nt":
            git_executable = shutil.which("git")
            executable = None
            if git_executable:
                git_root = Path(git_executable).parent.parent
                if git_root.name.lower() in {"mingw32", "mingw64", "ucrt64", "clangarm64", "usr"}:
                    git_root = git_root.parent
                candidate = git_root / "bin" / "bash.exe"
                if candidate.is_file():
                    executable = str(candidate)
        else:
            executable = shutil.which("bash")
        if executable:
            return str(Path(executable).resolve())
        raise ReplayError("Bash is unavailable. On Windows pass --bash with the path to Git Bash.")
    executable = shutil.which("pwsh")
    if not executable:
        raise ReplayError("The selected fence requires PowerShell 7.4 or newer (pwsh).")
    executable = str(Path(executable).resolve())
    version = subprocess.run(
        [executable, "-NoProfile", "-NonInteractive", "-Command", "$PSVersionTable.PSVersion.ToString()"],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=15, check=False,
    )
    match = re.match(rb"^\s*(\d+)\.(\d+)", version.stdout)
    if version.returncode or not match or tuple(int(part) for part in match.groups()) < (7, 4):
        raise ReplayError("The selected fence requires PowerShell 7.4 or newer (pwsh).")
    return executable


def kill_process_tree(process):
    if os.name == "nt":
        taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
        subprocess.run([str(taskkill), "/PID", str(process.pid), "/T", "/F"], capture_output=True, timeout=10)
        if process.poll() is None:
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def check_console_commands(repo, snippet, executable):
    if snippet.mode != "console":
        return
    with tempfile.TemporaryDirectory(prefix="readme-replay-syntax-") as home:
        for line, command in snippet.commands.items():
            result = subprocess.run(
                [executable, "--noprofile", "--norc", "-n", "-c", command],
                cwd=repo, env=clean_env(home), stdin=subprocess.DEVNULL, capture_output=True,
                timeout=10, check=False,
            )
            if result.returncode or result.stderr:
                raise ReplayError(f"Console command on document line {line} must be syntactically complete on that line.")


def node_test_summary(stdout):
    """Read a single final, uncolored Node spec or TAP summary in bounded space."""
    fields = ("tests", "suites", "pass", "fail", "cancelled", "skipped", "todo")
    markers = ("ℹ ".encode(), b"# ")
    prefix = None
    counts = {}
    complete = False
    while line := stdout.readline(65536):
        # Skip long log lines as a unit, never treating a suffix as a new line.
        if len(line) == 65536 and not line.endswith(b"\n"):
            if prefix is not None:
                return None
            while len(line) == 65536 and not line.endswith(b"\n"):
                line = stdout.readline(65536)
            continue
        line = line.removesuffix(b"\n").removesuffix(b"\r")
        if not line:
            continue
        if prefix is None:
            prefix = next((p for p in markers if line.startswith(p + b"tests ")), None)
            if prefix is None:
                continue
        if complete or not line.startswith(prefix):
            return None
        field, _, number = line[len(prefix):].partition(b" ")
        if len(counts) == len(fields):
            if field != b"duration_ms" or not re.fullmatch(rb"[0-9]+(?:\.[0-9]+)?", number):
                return None
            complete = True
        else:
            name = fields[len(counts)]
            if field != name.encode() or not re.fullmatch(rb"0|[1-9][0-9]{0,8}", number):
                return None
            counts[name] = int(number)
    if not complete or counts["tests"] != sum(counts[k] for k in fields[2:]):
        return None
    return counts


def parse_expect_all(value):
    """Use the same JSON array in a terminal and in a composite Action."""
    try:
        if len(value.encode("utf-8")) > 16384:
            raise argparse.ArgumentTypeError("--expect-all JSON must fit in 16 KiB")
        items = json.loads(value)
        if (isinstance(items, list) and 2 <= len(items) <= 32
                and all(isinstance(item, str) and item.strip() for item in items)
                and len(set(items)) == len(items)):
            for item in items:
                item.encode("utf-8")
            return items
    except (ValueError, RecursionError):
        pass
    raise argparse.ArgumentTypeError("expected a JSON array of 2 to 32 distinct, nonblank UTF-8 strings")


def parse_expect_line(value):
    """An exact record without its line terminator. Spaces remain significant."""
    try:
        if (value.strip() and not any(ch in value for ch in "\r\n\x00")
                and len(value.encode("utf-8")) <= 16384):
            return value
    except UnicodeEncodeError:
        pass
    raise argparse.ArgumentTypeError("use one nonblank UTF-8 line up to 16 KiB, without CR, LF or NUL")


def matching_line(stdout, expected):
    """Return the first 1-based matching stdout line, using bounded memory."""
    needle = expected.encode("utf-8")
    number = 0
    while chunk := stdout.readline(65536):
        number += 1
        if len(chunk) == 65536:
            # A valid expectation is much shorter. Discard the entire record,
            # including any short tail that could otherwise look like a match.
            while not chunk.endswith(b"\n"):
                chunk = stdout.readline(65536)
                if not chunk:
                    return None
            continue
        if chunk.endswith(b"\n"):
            chunk = chunk[:-1].removesuffix(b"\r")
        if chunk == needle:
            return number
    return None


def missing_literals(stdout, literals):
    """Scan one output stream once. Positions in reports start at 1."""
    pending = {i: text.encode("utf-8") for i, text in enumerate(literals, 1)}
    tail = b""
    for chunk in iter(lambda: stdout.read(65536), b""):
        sample = tail + chunk
        pending = {i: needle for i, needle in pending.items() if needle not in sample}
        if not pending:
            break
        overlap = max(map(len, pending.values())) - 1
        tail = sample[-overlap:] if overlap else b""
    return list(pending)


def doctest_summary(path):
    try:
        with path.open("rb") as stream:
            raw = stream.read(32)
    except OSError:
        return None
    if not re.fullmatch(rb"[0-9]{1,9} [0-9]{1,9} [0-9]{1,9}", raw):
        return None
    attempted, failed, skipped = map(int, raw.split())
    if failed > attempted or (skipped and attempted):
        return None
    return {"attempted": attempted, "failed": failed, "skipped": skipped}


def execute(repo, snippet, executable, expected, timeout, *, min_node_passes=None, min_doctests=None,
            expect_line=None):
    with tempfile.TemporaryDirectory(prefix="readme-replay-") as directory:
        temp = Path(directory)
        home = temp / "home"
        checkout = temp / "checkout"
        home.mkdir()
        env = clean_env(home)
        object_format = "sha256" if len(snippet.commit) == 64 else "sha1"
        git(temp, "init", "--quiet", f"--object-format={object_format}", str(checkout), env=env)
        git(checkout, "fetch", "--quiet", "--no-tags", str(repo), snippet.commit, env=env)
        git(checkout, "-c", "core.autocrlf=false", "checkout", "--quiet", "--detach", snippet.commit, env=env)

        failure = temp / "failure-line"
        if snippet.shell == "bash":
            source = temp / "snippet.sh"
            preamble = ""
            invocation = [
                executable, "--noprofile", "--norc", "-eE", "-o", "pipefail", "-c",
                BASH_WRAPPER, "readme-replay", source.as_posix(), failure.as_posix(),
            ]
        elif snippet.shell == "pwsh":
            source = temp / "snippet.ps1"
            preamble = PWSH_PREAMBLE
            env["README_REPLAY_FAILURE"] = str(failure)
            invocation = [executable, "-NoProfile", "-NonInteractive", "-File", str(source)]
        else:
            source = temp / "snippet.py"
            preamble = ""
            wrapper = DOCTEST_WRAPPER if min_doctests is not None else PYTHON_WRAPPER
            invocation = [executable, "-I", "-B", "-X", "utf8", "-c", wrapper, str(source), str(failure)]
            if min_doctests is not None:
                summary_path = temp / "doctest-counts"
                invocation.append(str(summary_path))
        source.write_text(preamble + snippet.script, encoding="utf-8", newline="\n")

        timed_out = False
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            with subprocess.Popen(
                invocation, cwd=checkout, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                start_new_session=os.name != "nt",
            ) as process:
                try:
                    exit_code = process.wait(timeout)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    kill_process_tree(process)
                    exit_code = None
            stdout_size, stderr_size = stdout.seek(0, os.SEEK_END), stderr.seek(0, os.SEEK_END)
            stdout.seek(0)
            matched = None
            if min_node_passes is not None:
                counts = node_test_summary(stdout)
                matched = (counts is not None and counts["pass"] >= min_node_passes
                           and counts["fail"] == 0 and counts["cancelled"] == 0)
            elif expect_line is not None:
                position = matching_line(stdout, expect_line)
                matched = position is not None
            elif expected:
                missing = missing_literals(stdout, expected)
                matched = not missing

        failure_line = None
        if failure.is_file():
            line = failure.read_text(encoding="utf-8").strip()
            if line.isascii() and line.isdigit() and len(line) <= 9:
                source_line = snippet.first_line + int(line) - preamble.count("\n") - 1
                if snippet.first_line <= source_line <= snippet.last_line:
                    failure_line = source_line
        prompts = doctest_summary(summary_path) if min_doctests is not None else None
        if timed_out:
            status = "timeout"
        elif min_doctests is not None and prompts is None:
            status = "invalid_doctest_result"
        elif prompts and prompts["skipped"]:
            status = "doctest_skip"
        elif prompts and prompts["failed"]:
            status = "doctest_failed"
        elif exit_code:
            status = "nonzero_exit"
        elif prompts and prompts["attempted"] < min_doctests:
            status = "too_few_doctests"
        elif min_node_passes is not None and not matched:
            status = "invalid_node_summary" if counts is None else "node_check_failed"
        else:
            status = "pass" if matched is not False else "missing_expected_stdout"
        result = {
            **snippet.evidence(), "status": status, "exit_code": exit_code,
            "expected_stdout_matched": matched, "failure_line": failure_line,
            "stdout_bytes": stdout_size, "stderr_bytes": stderr_size,
        }
        if min_doctests is not None:
            result["doctests"] = prompts
        elif min_node_passes is not None:
            result["node_tests"] = counts
        elif expect_line is not None:
            result["matched_stdout_line"] = position
        elif expected and len(expected) > 1:
            result["missing_expectation_indices"] = missing
        return result


def markdown_report(data, github_repo):
    labels = {
        "pass": "Pass", "missing_expected_stdout": "Expected output missing",
        "invalid_node_summary": "Missing or invalid Node summary",
        "node_check_failed": "Node test requirement failed",
        "invalid_doctest_result": "Missing or invalid doctest result",
        "doctest_skip": "Skip directive found", "doctest_failed": "Doctest failed",
        "too_few_doctests": "Too few prompts",
        "nonzero_exit": "Command failed", "timeout": "Timed out",
    }
    document = data["document"]
    escaped = "".join(
        char if char.isalnum() or char in "/._- " else f"&#{ord(char)};" for char in document
    )
    host = data["host"]
    lines = ["## README replay", "", f"**Document** {escaped}", "",
             f"**Host** {host['platform']} with Python {host['python']}"]
    if "min_node_passes" in data:
        lines.extend(["", f"**Node tests** At least {data['min_node_passes']} passed, zero failed or cancelled."])
    if "same_fence" in data:
        lines.extend(["", "The code block is identical at both commits." if data["same_fence"]
                      else "The code block changed between commits."])
    check_label = "Exact stdout line" if data.get("check") == "expect-line" else "Stdout matched"
    if "min_doctests" in data:
        check_label = "Doctest prompts"
        lines.extend(["", f"**Python** At least {data['min_doctests']} prompts, all must pass."])
    lines.extend(["", f"| Revision | Source lines | Result | Exit | {check_label} | Failure line |",
                  "| --- | --- | --- | ---: | --- | ---: |"])
    for role, result in data["runs"].items():
        commit = result["commit"]
        first, last = result["lines"]
        span = str(first) if first == last else f"{first}-{last}"
        if github_repo:
            anchor = f"L{first}" if first == last else f"L{first}-L{last}"
            url = f"https://github.com/{github_repo}/blob/{commit}/{quote(document, safe='/')}#{anchor}"
            span = f"[{span}]({url})"
        exit_code = result["exit_code"] if result["exit_code"] is not None else "n/a"
        checked = result["expected_stdout_matched"]
        matched = "Not checked" if checked is None else ("Yes" if checked else "No")
        if result.get("matched_stdout_line") is not None:
            matched += f" (line {result['matched_stdout_line']})"
        if "doctests" in result:
            prompts = result["doctests"]
            matched = "n/a" if prompts is None else (
                f"{prompts['attempted']} run, {prompts['failed']} failed, {prompts['skipped']} marked skip"
            )
        if counts := result.get("node_tests"):
            matched += f" ({counts['pass']} passed, {counts['fail']} failed, {counts['cancelled']} cancelled)"
        if "missing_expectation_indices" in result:
            missing = result["missing_expectation_indices"]
            total = len(data["expected_stdout_sha256s"])
            matched += f" ({total - len(missing)}/{total})"
            if missing:
                matched += ", missing " + ", ".join(f"#{index}" for index in missing)
        failure = result["failure_line"] or "n/a"
        revision = "Baseline" if role == "base" else "Target"
        lines.append(f"| {revision} `{commit}` | {span} | {labels[result['status']]} | {exit_code} | {matched} | {failure} |")
    return "\n".join(lines)


def stable_heading_selector(markdown, target):
    """Convert a reviewed line selection to a unique heading and fence ordinal."""
    entries = list(scan_markdown(markdown))
    counts = Counter(entry.title for entry in entries if isinstance(entry, Heading))
    active = []
    for entry in entries:
        if isinstance(entry, Heading):
            active = [item for item in active if item[0].level < entry.level]
            active.append([entry, 0])
            continue
        for item in active:
            item[1] += 1
        if (entry.first_line, entry.last_line, entry.mode, entry.body) != (
            target.first_line, target.last_line, target.mode, target.body,
        ):
            continue
        for heading, ordinal in reversed(active):
            if counts[heading.title] != 1:
                continue
            try:
                selected = select_fence(markdown, heading.title, ordinal)
            except ReplayError:
                continue
            if selected == entry:
                return heading.title, ordinal
        break
    raise ReplayError("A recurring workflow needs a unique heading above the reviewed example. Add one and inspect again.")


def workflow_scalar(value, label):
    # JSON double-quoted strings are YAML scalars. Reject GitHub expressions
    # (which would be evaluated even inside quotes) and control characters.
    if not value or not value.strip() or not value.isprintable() or "${{" in value:
        raise ReplayError(f"{label} must be nonempty, printable, single-line text without GitHub expressions.")
    return json.dumps(value, ensure_ascii=False)


def recurring_workflow(repo, args, target, doc):
    """Produce a proposed workflow, without executing commands or writing files."""
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", args.branch):
        raise ReplayError("--branch must be one literal trusted branch name, not a glob or expression.")
    git(repo, "check-ref-format", "refs/heads/" + args.branch)
    heading, block = args.heading, args.block
    if args.line is not None:
        markdown = git(repo, "show", f"{target.commit}:{doc}").decode("utf-8-sig")
        heading, block = stable_heading_selector(markdown, target)
    branch = workflow_scalar(args.branch, "branch")
    document = workflow_scalar(doc, "document")
    section = workflow_scalar(heading, "heading")
    lines = [
        "# Generated by Readme Replay. Review before committing.",
        f"# Example reviewed at {target.commit}.",
        "# Future commits must be trusted, including scripts the example calls.",
        "# This is not a security sandbox; do not add secrets or fork PR triggers.",
        "name: README quickstart check",
        "",
        "on:",
        "  push:",
        "    branches:",
        f"      - {branch}",
        "",
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
        "  quickstart:",
        "    runs-on: ubuntu-latest",
        "    timeout-minutes: 10",
        "    steps:",
        f"      - uses: {CHECKOUT_ACTION} # v7.0.1",
        "        with:",
        "          ref: ${{ github.sha }}",
        "          persist-credentials: false",
        "          fetch-depth: 0",
        f"      - uses: {SETUP_PYTHON_ACTION} # v7.1.0",
        "        with:",
        '          python-version: "3.12"',
    ]
    if args.expect_line is not None:
        action = EXACT_REPLAY_ACTION
        check = "expect-line: " + workflow_scalar(args.expect_line, "expected line")
    elif args.expect_all:
        action = ALL_REPLAY_ACTION
        # Validate decoded values too, including escaped GitHub expressions.
        for text in args.expect_all:
            workflow_scalar(text, "expected stdout")
        encoded = json.dumps(args.expect_all, ensure_ascii=False, separators=(",", ":"))
        check = "expect-all: " + workflow_scalar(encoded, "expected stdout list")
    elif args.min_node_passes is None:
        action = REPLAY_ACTION + " # v0.8.0"
        check = "expect: " + workflow_scalar(args.expect, "expected stdout")
    else:
        lines.extend([
            f"      - uses: {SETUP_NODE_ACTION} # v7.2.0",
            "        with:",
            '          node-version: "24"',
            "          package-manager-cache: false",
        ])
        action = NODE_REPLAY_ACTION
        check = f'min-node-passes: "{args.min_node_passes}"'
    lines.extend([
        f"      - uses: {action}",
        "        id: replay",
        "        with:",
        "          ref: ${{ github.sha }}",
        f'          digest: "{target.digest}"',
        f"          doc: {document}",
        f"          heading: {section}",
        f'          block: "{block}"',
        f"          {check}",
        f'          timeout: "{args.timeout}"',
        "          github-repo: ${{ github.repository }}",
        "",
    ])
    return "\n".join(lines)


class StoreCheckOnce(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error(f"{self.option_strings[0]} may only be specified once")
        setattr(namespace, self.dest, values)


def parser_for_cli():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use locations --help for line numbers or audit --help for parser checks.")
    parser.add_argument("--version", action="version", version=f"Readme Replay {VERSION}")
    parser.add_argument("action", choices=["inspect", "run", "workflow"])
    parser.add_argument("--repo", default=".", help="local Git checkout")
    parser.add_argument("--doc", help="repo-relative Markdown path (default: README.md)")
    parser.add_argument("--heading", help="exact ATX heading text (default: Quick start)")
    parser.add_argument("--block", type=int, help="1-based supported fence under the heading (default: 1)")
    parser.add_argument("--line", type=int, help="1-based target document line inside or on a supported fence")
    language = parser.add_mutually_exclusive_group()
    language.add_argument("--python-example", action="store_true", default=None,
                          help="opt in to standalone python/py fences instead of shell fences")
    language.add_argument("--python-transcript", action="store_true", default=None,
                          help="inspect pycon/python-console prompts only, for a reviewed --min-doctests run")
    parser.add_argument("--base-line", type=int, help="1-based baseline fence line if it changed or occurs more than once")
    parser.add_argument("--ref", help="target ref (default: HEAD)")
    parser.add_argument("--base", help="optional baseline ref")
    parser.add_argument("--digest", help="reviewed target fence digest from inspect")
    parser.add_argument("--base-digest", help="reviewed baseline fence digest from inspect")
    check = parser.add_mutually_exclusive_group()
    check.add_argument("--expect", action=StoreCheckOnce, help="literal UTF-8 stdout substring required at each ref")
    check.add_argument("--expect-line", action=StoreCheckOnce, type=parse_expect_line, metavar="TEXT",
                       help="require one complete UTF-8 stdout line (case and spaces matter)")
    check.add_argument("--expect-all", action=StoreCheckOnce, type=parse_expect_all, metavar="JSON",
                       help="require all 2 to 32 literal strings in a JSON array in the same stdout, in any order")
    check.add_argument("--min-node-passes", action=StoreCheckOnce, type=int, metavar="N",
                       help="require a final Node test summary with at least N passes and no failures or cancellations")
    check.add_argument("--min-doctests", action=StoreCheckOnce, type=int, metavar="N",
                       help="Python run only: check at least N interactive prompts, no failures or skips")
    check.add_argument("--exit-only", action="store_true",
                       help="Python run only: require exit 0 without asserting stdout")
    parser.add_argument("--timeout", type=int, default=60, help="per-fence timeout in seconds")
    parser.add_argument("--bash", help="explicit Bash executable, useful for Git Bash on Windows")
    parser.add_argument("--save-review", type=Path, help="save the inspection to a new local JSON file")
    parser.add_argument("--review", type=Path, help="use a saved inspection after reviewing its commands")
    parser.add_argument("--branch", help="one trusted branch for the proposed recurring workflow")
    parser.add_argument("--format", choices=("json", "markdown"), default="json", help="run report format (default: json)")
    parser.add_argument("--summary-file", type=Path, help="append a Markdown report to a UTF-8 file")
    parser.add_argument("--github-repo", help="add pinned source links to Markdown using OWNER/REPO")
    return parser


def unique_json_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReplayError("The saved inspection has a duplicate JSON field.")
        result[key] = value
    return result


def read_review(path, args):
    try:
        review = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_fields)
    except json.JSONDecodeError as error:
        raise ReplayError(f"Invalid inspection JSON on line {error.lineno}.") from error
    except (RecursionError, ValueError) as error:
        raise ReplayError("The inspection JSON exceeds supported nesting or number limits.") from error
    if not isinstance(review, dict) or review.get("format") not in (
        REVIEW_FORMAT, LINE_REVIEW_FORMAT, PYTHON_REVIEW_FORMAT, TRANSCRIPT_REVIEW_FORMAT,
    ):
        raise ReplayError("Expected a saved inspection. Generate one with inspect --save-review.")
    args.doc = review.get("document")
    if not isinstance(args.doc, str):
        raise ReplayError("The saved inspection contains an invalid document selector.")

    runs = review.get("runs")
    if not isinstance(runs, dict) or set(runs) not in ({"target"}, {"base", "target"}):
        raise ReplayError("The saved inspection must include a target and may include a baseline.")
    args.python_example = review["format"] == PYTHON_REVIEW_FORMAT
    args.python_transcript = review["format"] == TRANSCRIPT_REVIEW_FORMAT
    if review["format"] == LINE_REVIEW_FORMAT or ((args.python_example or args.python_transcript) and "line" in review):
        args.line = review.get("line")
        args.base_line = review.get("base_line")
        if type(args.line) is not int or ("base" in runs and type(args.base_line) is not int):
            raise ReplayError("The saved inspection contains an invalid line selector.")
    else:
        args.heading = review.get("heading")
        args.block = review.get("block")
        if not isinstance(args.heading, str) or type(args.block) is not int:
            raise ReplayError("The saved inspection contains an invalid heading selector.")
    for role, entry in runs.items():
        if not isinstance(entry, dict) or not isinstance(entry.get("snippet"), str):
            raise ReplayError(f"The {role} inspection is missing its preview.")
        commit, digest = entry.get("commit"), entry.get("digest")
        if not isinstance(commit, str) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ReplayError(f"The {role} inspection has an invalid commit or digest.")
        if role == "target":
            args.ref, args.digest = commit, digest
        else:
            args.base, args.base_digest = commit, digest
    return runs


def fill_selection(args):
    if args.doc is None:
        args.doc = "README.md"
    if args.line is None:
        if args.heading is None:
            args.heading = "Quick start"
        if args.block is None:
            args.block = 1
    if args.ref is None:
        args.ref = "HEAD"


# One literal assignment or a single variable reference. Never expand it or
# include any part of the assignment in a locations report.
_REFERENCE = r"\$(?:[A-Za-z_][A-Za-z0-9_]*|\{[A-Za-z_][A-Za-z0-9_]*\})"
_ASSIGNMENT = re.compile(
    r"[A-Za-z_][A-Za-z0-9_]*="
    r"(?:[A-Za-z0-9_./:@%+,=-]*|'[^'\r\n]*'|\"[^\"$\\`\r\n]*\"|"
    + _REFERENCE + r'|"' + _REFERENCE + r'")[ \t]+'
)


@cache
def _audit_module():
    """Use the scanner shipped next to this runner, including under python -I."""
    path = Path(__file__).resolve().with_name("audit.py")
    spec = importlib.util.spec_from_file_location("readme_replay_audit", path)
    if not path.is_file() or spec is None or spec.loader is None:
        raise ImportError("expected audit.py beside replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def command_locations(repo, commit, scopes, program, *, require_each=False):
    """Find command starts without splitting arguments or invoking a validator."""
    audit = _audit_module()

    report = {
        "schema": "readme-replay/command-locations-v1", "commit": commit, "program": program,
        "scope": "line starts in POSIX fences, including simple assignment prefixes",
        "documents": [], "diagnostics": [], "validation": {"status": "not_run"},
    }
    totals = report["totals"] = {"documents": 0, "matched_documents": 0, "direct": 0, "prefixed": 0}
    name = re.compile(re.escape(program) + r"(?:$|[ \t|&;<>])")
    for path, blob, markdown in audit.documents_at(repo, commit, scopes):
        doc = {"path": path, "blob": blob, "direct_lines": [], "prefixed_lines": []}
        report["documents"].append(doc)
        totals["documents"] += 1
        for label, opener, body, closed in audit.fenced_blocks(markdown):
            if label not in audit.POSIX_LABELS:
                continue
            if not closed:
                report["diagnostics"].append({"path": path, "line": opener, "reason": "unclosed shell fence"})
                continue
            for number, line in body:
                start = line.lstrip()
                if label in audit.CONSOLE_LABELS and not start.startswith("$ "):
                    continue
                if start.startswith("$ "):
                    start = start[2:].lstrip()
                offset = 0
                while assignment := _ASSIGNMENT.match(start, offset):
                    offset = assignment.end()
                if not name.match(start, offset):
                    continue
                if totals["direct"] + totals["prefixed"] >= audit.MAX_CASES:
                    raise audit.AuditError(f"More than {audit.MAX_CASES} command locations; narrow --scan.")
                kind = "prefixed" if offset else "direct"
                doc[kind + "_lines"].append(number)
                totals[kind] += 1
        if doc["direct_lines"] or doc["prefixed_lines"]:
            totals["matched_documents"] += 1
        elif require_each:
            report["diagnostics"].append({"path": path, "reason": "no matching command location"})
    if not totals["matched_documents"] and not require_each:
        report["diagnostics"].append({"reason": "no matching command locations found"})
    return report


def locations_main(argv):
    """Report one-based line numbers for direct and assignment-prefixed command starts."""
    audit = _audit_module()

    parser = argparse.ArgumentParser(prog="replay.py locations", description=locations_main.__doc__)
    parser.add_argument("--repo", default=".", help="local Git repository")
    parser.add_argument("--ref", default="HEAD", help="committed revision to scan")
    parser.add_argument("--scan", action="append", help="tracked Markdown file or directory (repeatable, default README.md)")
    parser.add_argument("--command", required=True, help="literal CLI executable name")
    parser.add_argument("--require-each", action="store_true", help="require a matching line in every selected document")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.command):
        parser.error("--command must be a literal executable basename")
    try:
        scopes = [audit.scan_root(item) for item in (args.scan or ["README.md"])]
        root = Path(args.repo).resolve()
        commit = audit.git(root, "rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}").decode("ascii").strip()
        if not audit.OBJECT_ID.fullmatch(commit):
            raise audit.AuditError("Git returned an unexpected commit ID")
        report = command_locations(root, commit, scopes, args.command, require_each=args.require_each)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 2 if report["diagnostics"] else 0
    except (audit.AuditError, OSError, UnicodeError, subprocess.TimeoutExpired, ValueError) as error:
        print(f"readme-replay locations: {error}", file=sys.stderr)
        return 2


def main():
    parser = parser_for_cli()
    args = parser.parse_args()
    if args.review and (args.action not in ("run", "workflow") or any(getattr(args, key) is not None for key in REVIEW_OPTIONS)):
        parser.error("--review is for run or workflow and supplies the document selector, commits, and digests")
    if args.save_review and args.action != "inspect":
        parser.error("--save-review is for inspect")
    if args.min_doctests is not None:
        if args.action != "run" or not 1 <= args.min_doctests <= 999_999_999:
            parser.error("--min-doctests requires run and a positive count up to 999999999")
    if args.exit_only and args.action != "run":
        parser.error("--exit-only is for Python run")
    if args.expect_line is not None and args.action == "inspect":
        parser.error("--expect-line requires run or workflow")
    if args.python_transcript and args.action != "inspect":
        parser.error("inspect --python-transcript with --save-review, then run --review FILE --min-doctests N")
    if args.expect_all and args.action == "inspect":
        parser.error("--expect-all requires run or workflow")
    if args.min_node_passes is not None:
        if args.action == "inspect" or not 1 <= args.min_node_passes <= 999_999_999:
            parser.error("--min-node-passes requires run or workflow and a positive count up to 999999999")
    if args.action == "workflow":
        if not args.review or not (args.expect or args.expect_line or args.expect_all or args.min_node_passes) or not args.branch:
            parser.error("workflow requires --review, --branch and one of --expect, --expect-line, "
                         "--expect-all or --min-node-passes")
        if args.timeout > 300:
            parser.error("workflow supports a per-fence timeout of at most 300 seconds")
        if args.bash is not None:
            parser.error("workflow uses the hosted runner's shell, not a local --bash path")
    elif args.branch is not None:
        parser.error("--branch is for workflow")
    wants_markdown = args.format == "markdown" or args.summary_file is not None
    if wants_markdown and args.action != "run":
        parser.error("Markdown output is for run reports; inspect produces a JSON review")
    if args.github_repo is not None:
        if not wants_markdown:
            parser.error("--github-repo requires Markdown output")
        if not GITHUB_REPO.fullmatch(args.github_repo) or args.github_repo.split("/", 1)[1] in {".", ".."}:
            parser.error("--github-repo requires a GitHub OWNER/REPO")
    try:
        reviewed = read_review(args.review, args) if args.review else None
        if args.python_transcript and args.action != "inspect":
            if args.action != "run" or not reviewed or args.min_doctests is None:
                parser.error("Python transcripts require run --review FILE --min-doctests N")
        if args.min_doctests is not None and not (args.python_example or args.python_transcript):
            parser.error("--min-doctests is only supported for a reviewed Python example")
        if args.exit_only and not args.python_example:
            parser.error("--exit-only is only supported for a reviewed Python example")
        if args.python_example and args.min_node_passes is not None:
            parser.error("--min-node-passes is for shell examples")
        if (args.python_example or args.python_transcript) and args.bash is not None:
            parser.error("--bash does not apply to Python examples")
        if args.python_example and args.action == "workflow":
            parser.error("workflow currently supports shell examples only; use the Python source-runner setup")
        if args.action == "workflow" and args.base is not None:
            parser.error("workflow needs a single-target review; omit --base when inspecting. Use run for before/after checks.")
        fill_selection(args)
        if args.line is not None and (args.heading is not None or args.block is not None):
            parser.error("--line cannot be combined with --heading or --block")
        if args.base_line is not None and (args.line is None or not args.base):
            parser.error("--base-line requires --line and --base")
        path = PurePosixPath(args.doc)
        if path.is_absolute() or ".." in path.parts or ":" in args.doc or "\\" in args.doc or not path.parts:
            parser.error("--doc must be a repository-relative path using forward slashes")
        if any(value is not None and value < 1 for value in (args.block, args.line, args.base_line, args.timeout)):
            parser.error("--block, --line, --base-line and --timeout must be positive")
        if args.action in ("run", "workflow"):
            has_check = (args.expect or args.expect_line or args.expect_all or args.exit_only
                         or args.min_node_passes or args.min_doctests)
            if not args.digest or not has_check or bool(args.base) != bool(args.base_digest):
                parser.error("provide one output check and either --review or pinned commits with digests")
            pinned = [args.ref] + ([args.base] if args.base else [])
            if any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision) for revision in pinned):
                parser.error("run or workflow requires full commit IDs from inspect for --ref and --base")

        source = Path(args.repo).resolve()
        repo = Path(os.fsdecode(git(source, "rev-parse", "--path-format=absolute", "--show-toplevel").rstrip(b"\r\n")))
        target = load_snippet(repo, args.ref, path.as_posix(), args.heading, args.block, line=args.line,
                              python_example=args.python_example, python_transcript=args.python_transcript)
        snippets = {"target": target}
        if args.base:
            same_as = target if args.line is not None and args.base_line is None else None
            baseline = load_snippet(repo, args.base, path.as_posix(), args.heading, args.block,
                                    line=args.base_line, same_as=same_as, python_example=args.python_example,
                                    python_transcript=args.python_transcript)
            snippets = {"base": baseline, **snippets}
        data = {"document": path.as_posix()}
        if args.line is None:
            data.update(heading=args.heading, block=args.block)
        else:
            data["line"] = args.line
            if args.base:
                data["base_line"] = args.base_line if args.base_line is not None else baseline.first_line
        if args.base:
            data["same_fence"] = baseline.digest == target.digest
        if args.action in ("run", "workflow"):
            approved = {"target": args.digest, "base": args.base_digest}
            for role, snippet in snippets.items():
                if snippet.digest != approved[role]:
                    raise ReplayError(f"The {role} digest does not match. Inspect both fences before running.")
                if reviewed and snippet.inspection() != reviewed[role]:
                    raise ReplayError(f"The {role} preview does not match Git. Save a fresh inspection.")
        if args.action == "workflow":
            # Print only: the caller must review the proposed YAML and decide
            # whether to add it to a trusted repository's workflow directory.
            sys.stdout.reconfigure(encoding="utf-8")
            print(recurring_workflow(repo, args, target, path.as_posix()), end="")
            return 0
        if args.action == "inspect":
            if args.python_transcript:
                data["format"] = TRANSCRIPT_REVIEW_FORMAT
            elif args.python_example:
                data["format"] = PYTHON_REVIEW_FORMAT
            else:
                data["format"] = REVIEW_FORMAT if args.line is None else LINE_REVIEW_FORMAT
            data["runs"] = {role: snippet.inspection() for role, snippet in snippets.items()}
            if args.save_review:
                with args.save_review.open("x", encoding="utf-8", newline="\n") as output:
                    json.dump(data, output, ensure_ascii=True, indent=2)
                    output.write("\n")
            code = 0
        else:
            executables = {shell: resolve_shell(shell, args.bash) for shell in sorted({s.shell for s in snippets.values()})}
            for snippet in snippets.values():
                check_console_commands(repo, snippet, executables[snippet.shell])
            data["host"] = {"platform": platform.system(), "python": platform.python_version()}
            expected = args.expect_all or ([args.expect] if args.expect else [])
            if args.min_doctests is not None:
                data["check"] = "doctest"
                data["min_doctests"] = args.min_doctests
            elif args.exit_only:
                data["check"] = "exit-only"
            elif args.min_node_passes is not None:
                data["check"] = "node-tests"
                data["min_node_passes"] = args.min_node_passes
            elif args.expect_line is not None:
                data["check"] = "expect-line"
                data["expected_stdout_sha256"] = hashlib.sha256(args.expect_line.encode()).hexdigest()
            elif args.expect_all:
                data["check"] = "expect-all"
                data["expected_stdout_sha256s"] = [hashlib.sha256(text.encode()).hexdigest() for text in expected]
            else:
                data["expected_stdout_sha256"] = hashlib.sha256(args.expect.encode()).hexdigest()
            data["runs"] = {
                role: execute(repo, snippet, executables[snippet.shell], expected, args.timeout,
                              min_node_passes=args.min_node_passes, min_doctests=args.min_doctests,
                              expect_line=args.expect_line)
                for role, snippet in snippets.items()
            }
            code = 0 if data["runs"]["target"]["status"] == "pass" else 1
        if wants_markdown:
            summary = markdown_report(data, args.github_repo)
            if args.summary_file is not None:
                try:
                    with args.summary_file.open("a", encoding="utf-8", newline="\n") as output:
                        output.write("\n" + summary + "\n\n")
                except OSError:
                    print("readme-replay: could not write the Markdown summary file", file=sys.stderr)
        if args.format == "markdown":
            sys.stdout.reconfigure(encoding="utf-8")
            print(summary)
        else:
            print(json.dumps(data, ensure_ascii=True, indent=2))
        return code
    except (ReplayError, OSError, UnicodeError, subprocess.TimeoutExpired) as error:
        print(f"readme-replay: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in {"audit", "locations"}:
        try:
            scanner = _audit_module()
        except (ImportError, OSError) as error:
            print(f"readme-replay: cannot load the command scanner: {error}", file=sys.stderr)
            sys.exit(2)
        entry = scanner.main if sys.argv[1] == "audit" else locations_main
        sys.exit(entry(sys.argv[2:]))
    sys.exit(main())
