#!/usr/bin/env python3
"""Replay one reviewed Markdown shell fence at one or two local Git revisions."""

import argparse
import hashlib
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
from dataclasses import dataclass


FENCE_MODES = {
    "bash": "bash", "sh": "bash", "shell": "bash",
    "powershell": "pwsh", "pwsh": "pwsh",
    "console": "console", "shell-session": "console",
}
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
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


class ReplayError(Exception):
    pass


REVIEW_FORMAT = "readme-replay/inspection-v1"
REVIEW_OPTIONS = ("doc", "heading", "block", "ref", "base", "digest", "base_digest")


@dataclass(frozen=True)
class Snippet:
    commit: str
    mode: str
    first_line: int
    last_line: int
    body: str

    @property
    def shell(self):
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
        if self.mode == "console":
            result["fence_mode"] = "console"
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


def select_fence(markdown, heading_name, block_number):
    selected_level = None
    headings_found = 0
    blocks = []
    open_fence = None
    for line_number, raw_line in enumerate(markdown.split("\n"), 1):
        line = raw_line.removesuffix("\r")
        if open_fence:
            marker, indentation, mode, opener, body = open_fence
            if re.fullmatch(r" {0,3}" + re.escape(marker[0]) + r"{" + str(len(marker)) + r",}[ \t]*", line):
                if mode:
                    blocks.append((mode, opener + 1, line_number - 1, "\n".join(body) + "\n"))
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
            mode = FENCE_MODES.get(label.strip().lower()) if selected_level is not None else None
            open_fence = (marker, len(padding), mode, line_number, [])
            continue

        heading = HEADING.match(line)
        if heading:
            level, title = heading.groups()
            if selected_level is not None and len(level) <= selected_level:
                selected_level = None
            if re.sub(r"[ \t]+#+$", "", title) == heading_name:
                headings_found += 1
                selected_level = len(level)

    if headings_found != 1:
        raise ReplayError(f"Expected one ATX heading named {heading_name!r}, found {headings_found}.")
    if open_fence and open_fence[2]:
        raise ReplayError("The selected section contains an unclosed shell fence.")
    if block_number > len(blocks):
        raise ReplayError(f"Found {len(blocks)} supported shell fences under that heading. Check --block.")
    selected = blocks[block_number - 1]
    if not selected[3].strip():
        raise ReplayError("The selected shell fence is empty.")
    return selected


def load_snippet(repo, ref, doc, heading, block):
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ReplayError("Git returned an unexpected commit ID.")
    markdown = git(repo, "show", f"{commit}:{doc}").decode("utf-8-sig")
    snippet = Snippet(commit, *select_fence(markdown, heading, block))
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


def execute(repo, snippet, executable, expected, timeout):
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
        else:
            source = temp / "snippet.ps1"
            preamble = PWSH_PREAMBLE
            env["README_REPLAY_FAILURE"] = str(failure)
            invocation = [executable, "-NoProfile", "-NonInteractive", "-File", str(source)]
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
            # A pass requires a contiguous substring, including across read boundaries.
            needle = expected.encode("utf-8")
            matched = False
            tail = b""
            for chunk in iter(lambda: stdout.read(65536), b""):
                sample = tail + chunk
                if needle in sample:
                    matched = True
                    break
                tail = sample[-(len(needle) - 1):] if len(needle) > 1 else b""

        failure_line = None
        if failure.is_file():
            line = failure.read_text(encoding="utf-8").strip()
            if line.isascii() and line.isdigit() and len(line) <= 9:
                source_line = snippet.first_line + int(line) - preamble.count("\n") - 1
                if snippet.first_line <= source_line <= snippet.last_line:
                    failure_line = source_line
        if timed_out:
            status = "timeout"
        elif exit_code:
            status = "nonzero_exit"
        else:
            status = "pass" if matched else "missing_expected_stdout"
        return {
            **snippet.evidence(), "status": status, "exit_code": exit_code,
            "expected_stdout_matched": matched, "failure_line": failure_line,
            "stdout_bytes": stdout_size, "stderr_bytes": stderr_size,
        }


def parser_for_cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", "run"])
    parser.add_argument("--repo", default=".", help="local Git checkout")
    parser.add_argument("--doc", help="repo-relative Markdown path (default: README.md)")
    parser.add_argument("--heading", help="exact ATX heading text (default: Quick start)")
    parser.add_argument("--block", type=int, help="1-based supported fence under the heading (default: 1)")
    parser.add_argument("--ref", help="target ref (default: HEAD)")
    parser.add_argument("--base", help="optional baseline ref")
    parser.add_argument("--digest", help="reviewed target fence digest from inspect")
    parser.add_argument("--base-digest", help="reviewed baseline fence digest from inspect")
    parser.add_argument("--expect", help="literal UTF-8 stdout substring required at each ref")
    parser.add_argument("--timeout", type=int, default=60, help="per-fence timeout in seconds")
    parser.add_argument("--bash", help="explicit Bash executable, useful for Git Bash on Windows")
    parser.add_argument("--save-review", type=Path, help="save the inspection to a new local JSON file")
    parser.add_argument("--review", type=Path, help="run from a saved inspection after reviewing its commands")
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
    if not isinstance(review, dict) or review.get("format") != REVIEW_FORMAT:
        raise ReplayError("Expected a saved inspection. Generate one with inspect --save-review.")
    args.doc = review.get("document")
    args.heading = review.get("heading")
    args.block = review.get("block")
    if not isinstance(args.doc, str) or not isinstance(args.heading, str) or type(args.block) is not int:
        raise ReplayError("The saved inspection contains an invalid document selector.")

    runs = review.get("runs")
    if not isinstance(runs, dict) or set(runs) not in ({"target"}, {"base", "target"}):
        raise ReplayError("The saved inspection must include a target and may include a baseline.")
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
    if args.heading is None:
        args.heading = "Quick start"
    if args.block is None:
        args.block = 1
    if args.ref is None:
        args.ref = "HEAD"


def main():
    parser = parser_for_cli()
    args = parser.parse_args()
    if args.review and (args.action != "run" or any(getattr(args, key) is not None for key in REVIEW_OPTIONS)):
        parser.error("--review is for run and supplies the document selector, commits, and digests")
    if args.save_review and args.action != "inspect":
        parser.error("--save-review is for inspect")
    try:
        reviewed = read_review(args.review, args) if args.review else None
        fill_selection(args)
        path = PurePosixPath(args.doc)
        if path.is_absolute() or ".." in path.parts or ":" in args.doc or "\\" in args.doc or not path.parts:
            parser.error("--doc must be a repository-relative path using forward slashes")
        if args.block < 1 or args.timeout < 1:
            parser.error("--block and --timeout must be positive")
        if args.action == "run":
            if not args.digest or not args.expect or bool(args.base) != bool(args.base_digest):
                parser.error("run requires --expect and either --review or pinned commits with digests")
            pinned = [args.ref] + ([args.base] if args.base else [])
            if any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision) for revision in pinned):
                parser.error("run requires full commit IDs from inspect for --ref and --base")

        source = Path(args.repo).resolve()
        repo = Path(os.fsdecode(git(source, "rev-parse", "--path-format=absolute", "--show-toplevel").rstrip(b"\r\n")))
        refs = {"target": args.ref}
        if args.base:
            refs = {"base": args.base, **refs}
        snippets = {
            role: load_snippet(repo, ref, path.as_posix(), args.heading, args.block) for role, ref in refs.items()
        }
        data = {"document": path.as_posix(), "heading": args.heading, "block": args.block}
        if args.base:
            data["same_fence"] = snippets["base"].digest == snippets["target"].digest
        if args.action == "inspect":
            data["format"] = REVIEW_FORMAT
            data["runs"] = {role: snippet.inspection() for role, snippet in snippets.items()}
            if args.save_review:
                with args.save_review.open("x", encoding="utf-8", newline="\n") as output:
                    json.dump(data, output, ensure_ascii=True, indent=2)
                    output.write("\n")
            code = 0
        else:
            approved = {"target": args.digest, "base": args.base_digest}
            for role, snippet in snippets.items():
                if snippet.digest != approved[role]:
                    raise ReplayError(f"The {role} digest does not match. Inspect both fences before running.")
                if reviewed and snippet.inspection() != reviewed[role]:
                    raise ReplayError(f"The {role} preview does not match Git. Save a fresh inspection.")
            executables = {shell: resolve_shell(shell, args.bash) for shell in sorted({s.shell for s in snippets.values()})}
            for snippet in snippets.values():
                check_console_commands(repo, snippet, executables[snippet.shell])
            data["host"] = {"platform": platform.system(), "python": platform.python_version()}
            data["expected_stdout_sha256"] = hashlib.sha256(args.expect.encode()).hexdigest()
            data["runs"] = {
                role: execute(repo, snippet, executables[snippet.shell], args.expect, args.timeout)
                for role, snippet in snippets.items()
            }
            code = 0 if data["runs"]["target"]["status"] == "pass" else 1
        print(json.dumps(data, ensure_ascii=True, indent=2))
        return code
    except (ReplayError, OSError, UnicodeError, subprocess.TimeoutExpired) as error:
        print(f"readme-replay: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
