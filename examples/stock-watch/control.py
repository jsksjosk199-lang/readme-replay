"""Check a reviewed Stock Watch checkout using synthetic files in disposable Git clones."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SDK = "1049681a73025caf9e827b195e29ef9bbb721439"
ACTION = "7f14c41b935c367214a11dfcf3aeaae3a51633a9"
SCRIPT = "skills/readme-replay/scripts/replay.py"
SCRIPT_SHA256 = "c4ea6bc70345750f8396900c35a35ef4539866156e92e2c8762bec446e605667"
DIGEST = "37f9db312bbfee31c08b9914dc6c101d3e215a4bb80ce223b0aae0a50346cb70"
PILOT = "examples/stock-watch/pilot.test.mjs"
DOC = "examples/stock-watch/PILOT.md"
VERIFY = "examples/stock-watch/verify-pilot.mjs"
CMD = "node --test " + PILOT


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "-C", str(repo), *args], timeout=45
    )


def runner(folder):
    # Load the exact runner used by the pinned Action, not the local branch's CLI.
    contents = git(ROOT, "show", f"{ACTION}:{SCRIPT}")
    if hashlib.sha256(contents).hexdigest() != SCRIPT_SHA256:
        raise RuntimeError("Review the pinned runner before changing its digest")
    path = folder / "replay.py"
    path.write_bytes(contents)
    return path


@dataclass(frozen=True)
class Case:
    title: str
    source: str
    passes: int | None
    completed: int
    decision: str = "hold"
    skips: int = 0
    todos: int = 0
    drift: bool = False


def cases(source):
    name = "'ignore harmless row and column reordering'"
    first = "test(" + name
    limit = "test('one missing SKU at limits '"
    assertion = "assert.equal(r.output.gross,'0');"
    if any(source.count(s) != 1 for s in (first, limit, assertion)):
        raise ValueError("Review the updated fixture")
    start = source.index(first)
    end = source.index("\n});", start) + 4
    reorder = source[start:end]
    filler = "\ntest('unrelated passing control',()=>{});\n"
    skip = source.replace(first, "test.skip(" + name)
    todo = source.replace(first, "test.todo(" + name)

    def skip_limit(text, gross):
        select = f"(gross === '{gross}' ? test.skip : test)("
        return text.replace(limit, limit.replace("test(", select))

    nested = "test('outer',async t=>{await t." + reorder + "});\n"
    suite = "describe(" + name + ",()=>{test('other name',()=>{})});\n"
    two = skip_limit(skip, "10") + filler + "test('unrelated passing control 2',()=>{});\n"
    return [
        Case("Reviewed SDK", source, 3, 3, "pass"),
        Case("Skip reordering", skip, 2, 2, skips=1),
        Case("Skip reordering + substitute", skip + filler, 3, 2, skips=1),
        Case("Skip 10/0 + substitute", skip_limit(source, "10") + filler, 3, 2, skips=1),
        Case("Skip 70/1 + substitute", skip_limit(source, "70") + filler, 3, 2, skips=1),
        Case("Rename a case", source.replace(first, "test('renamed control'"), 3, 2),
        Case("Three cases + extra pass", source + filler, 4, 3, "pass"),
        Case("Duplicate name", source + f"\ntest({name},()=>{{}});\n", 4, 3),
        Case("Required TODO + substitute", todo + filler, 3, 2, todos=1),
        Case("Nested substitute", source.replace(reorder, nested), 4, 2),
        Case("Suite substitute", "import {describe} from 'node:test';\n" + source.replace(reorder, suite), 3, 2),
        Case("Unrelated skip", source + "\ntest.skip('separate',()=>{});\n", 3, 3, skips=1),
        Case("Unrelated TODO", source + "\ntest.todo('future');\n", 3, 3, todos=1),
        Case("Incorrect gross assertion", source.replace(assertion, assertion.replace("'0'", "'1'")), None, 2),
        Case("Required TODO", todo, 2, 2, todos=1),
        Case("Two skips + two substitutes", two, 3, 1, skips=2),
        Case("Only documented command changed", source, None, 3, "pass", drift=True),
    ]


def replay(repo, tool, ref, case):
    result = subprocess.run([
        sys.executable, "-B", str(tool), "run", "--repo", str(repo), "--ref", ref,
        "--digest", DIGEST, "--doc", DOC, "--heading", "Three checks before connecting a real report",
        "--block", "1", "--min-node-passes", "3", "--timeout", "60",
    ], capture_output=True, text=True, encoding="utf-8", timeout=100)
    if case.drift:
        if result.returncode != 2 or "digest does not match" not in result.stderr + result.stdout:
            raise RuntimeError("The changed command was not blocked at review")
        return "digest mismatch"
    target = json.loads(result.stdout)["runs"]["target"]
    if target["commit"] != ref or target["digest"] != DIGEST:
        raise RuntimeError("Wrong input revision or command")
    if case.passes is None:
        expected = ("nonzero_exit", 1, 1)
    else:
        counts = target["node_tests"]
        actual = tuple(counts[k] for k in ("pass", "skipped", "todo", "fail", "cancelled"))
        if actual != (case.passes, case.skips, case.todos, 0, 0):
            raise RuntimeError(f"{case.title}: unexpected counts {actual}")
        expected = ("pass", 0, 0) if case.passes >= 3 else ("node_check_failed", 0, 1)
    if (target["status"], target["exit_code"], result.returncode) != expected:
        raise RuntimeError(f"{case.title}: unexpected replay result")
    return target["status"]


def verify(repo, case):
    result = subprocess.run(["node", VERIFY], cwd=repo, capture_output=True, text=True,
                            encoding="utf-8", timeout=75)
    expected = {"schema": "nexus.pilot/v1", "decision": case.decision,
                "required": 3, "passed": case.completed}
    if result.returncode != int(case.decision == "hold") or json.loads(result.stdout) != expected:
        raise RuntimeError(f"{case.title}: unexpected SDK receipt")


def main(sdk):
    if git(sdk, "rev-parse", "HEAD").decode().strip() != SDK:
        raise RuntimeError(f"Review SDK commit {SDK} and use a checkout of that commit")
    if not subprocess.check_output(["node", "--version"], text=True, timeout=10).startswith("v24."):
        raise RuntimeError("Use Node 24 for the pinned summary format")
    table = [
        "### Stock Watch | the documented command and the SDK receipt", "",
        f"SDK {SDK[:7]} / Readme Replay {ACTION[:7]} / synthetic inputs", "",
        "| Case | Node passes | Replay | Required passes | SDK | Both checks |",
        "| --- | ---: | --- | ---: | --- | --- |",
    ]
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        tool = runner(folder)
        repo = folder / "control"
        git(folder, "clone", "--quiet", "--no-local", "--no-checkout", str(sdk), str(repo))
        git(repo, "checkout", "--quiet", "--detach", SDK)
        test, document = repo / PILOT, repo / DOC
        original, guide = test.read_text(encoding="utf-8"), document.read_text(encoding="utf-8")
        if guide.count(CMD) != 1:
            raise ValueError("Review the pilot documentation")
        all_cases = cases(original)
        if len(set((case.source, case.drift) for case in all_cases)) != 17:
            raise ValueError("Expected 17 distinct inputs")
        passed = []
        for number, case in enumerate(all_cases):
            if number:
                test.write_bytes(case.source.encode())
                if case.drift:
                    changed = guide.replace(CMD, "node --test --test-reporter=tap " + PILOT)
                    document.write_bytes(changed.encode())
                git(repo, "add", "--", PILOT, DOC)
                git(repo, "-c", "user.name=Local control", "-c", "user.email=control@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", case.title)
                delta = git(repo, "diff", "--name-only", SDK, "HEAD").decode().splitlines()
                if delta != [DOC if case.drift else PILOT]:
                    raise RuntimeError("Unexpected change outside the test fixture")
            ref = git(repo, "rev-parse", "HEAD").decode().strip()
            outcome = replay(repo, tool, ref, case)
            # Evaluate even if the first check failed to show both results in this report.
            verify(repo, case)
            accepted = outcome == "pass" and case.decision == "pass"
            if accepted:
                passed.append(case.title)
            count = case.passes if case.passes is not None else "n/a"
            table.append(f"| {case.title} | {count} | {outcome} | {case.completed}/3 | "
                         f"{case.decision} | {'pass' if accepted else 'hold'} |")
    if passed != ["Reviewed SDK", "Three cases + extra pass"]:
        raise RuntimeError("The expected decisions changed")
    table.extend(["", "17 scenarios verified. Two pass both checks. All edits stayed in a disposable clone."])
    report = "\n".join(table) + "\n"
    print(report, end="")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(report)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pass the path to the reviewed SDK checkout.")
    main(Path(sys.argv[1]).resolve(strict=True))
