"""Exercise named pilot cases in a temporary clone of one reviewed SDK revision."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "7c738b414db59f72e1356e3870a21edcb35861ce"
DIGEST = "37f9db312bbfee31c08b9914dc6c101d3e215a4bb80ce223b0aae0a50346cb70"
CLI = Path(__file__).resolve().parents[2] / "skills/readme-replay/scripts/replay.py"
PILOT = "examples/stock-watch/pilot.test.mjs"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, timeout=45).strip()


def check(repo, ref, expected):
    result = subprocess.run([
        sys.executable, str(CLI), "run", "--repo", str(repo),
        "--ref", ref, "--digest", DIGEST, "--doc", "examples/stock-watch/PILOT.md",
        "--heading", "Three checks before connecting a real report",
        "--block", "1", "--min-node-passes", "3",
    ], capture_output=True, text=True, encoding="utf-8", timeout=90)
    if result.returncode not in (0, 1):
        raise RuntimeError("Unable to run the reviewed example")
    target = json.loads(result.stdout)["runs"]["target"]
    counts = target["node_tests"]
    observed = (target["exit_code"], counts["tests"], counts["pass"], counts["fail"],
                counts["skipped"], counts["cancelled"], target["status"], result.returncode)
    if observed != expected or target["commit"] != ref or target["digest"] != DIGEST:
        raise RuntimeError(f"Unexpected result: {observed!r}")
    return observed


def named_check(repo, should_pass):
    # Extract the literal here-document in the proposed, inactive workflow.
    import textwrap
    yml = Path(__file__).with_name("stock-watch.yml").read_text(encoding="utf-8")
    _, script = yml.split("node - <<'NODE'\n")
    code, tail = script.split("          NODE\n")
    if tail.strip():
        raise RuntimeError("Unexpected content after the named check")
    result = subprocess.run(["node", "-"], input=textwrap.dedent(code), cwd=repo,
                            text=True, encoding="utf-8", capture_output=True, timeout=45)
    if result.returncode != int(not should_pass) or result.stdout.count("completed passes:") != 3:
        raise RuntimeError(f"Unexpected named check: {result.stdout} {result.stderr}")
    return "Pass" if should_pass else "Reject"


def main(sdk):
    if git(sdk, "rev-parse", "HEAD") != PIN:
        raise RuntimeError("Review the exact SDK revision before running this experiment")
    summary = [
        "### Stock Watch · three passes and three specific cases", "",
        "| Experiment | Node exit | Passed | Skipped | Minimum 3 | Named cases |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    with tempfile.TemporaryDirectory() as folder:
        repo = Path(folder) / "control"
        git(sdk, "clone", "--quiet", "--no-local", "--no-checkout", str(sdk), str(repo))
        git(repo, "-c", "core.autocrlf=false", "checkout", "--quiet", "--detach", PIN)
        test = repo / PILOT
        source = test.read_bytes()
        first = b"test('ignore harmless row and column reordering'"
        limits = b"test('one missing SKU at limits '"
        if source.count(first) != 1 or source.count(limits) != 1:
            raise RuntimeError("Unexpected pilot source")
        filler = b"\ntest('unrelated passing control', () => {});\n"
        skip = source.replace(first, first.replace(b"test(", b"test.skip("))

        def skip_limit(gross):
            select = b"(gross === '" + gross + b"' ? test.skip : test)("
            return source.replace(limits, limits.replace(b"test(", select)) + filler

        # Every variant starts from the original bytes. No edits leave this clone.
        variants = [
            ("Published SDK", source, 3, 0, True),
            ("Skip reordering", skip, 2, 1, False),
            ("Skip reordering + unrelated pass", skip + filler, 3, 1, False),
            ("Skip 10/0 + unrelated pass", skip_limit(b"10"), 3, 1, False),
            ("Skip 70/1 + unrelated pass", skip_limit(b"70"), 3, 1, False),
            ("Replace a required name", source.replace(first, b"test('renamed control'"), 3, 0, False),
            ("Keep all three + unrelated pass", source + filler, 4, 0, True),
        ]
        for label, code, passed, skipped, valid in variants:
            if code != source:
                test.write_bytes(code)
                git(repo, "-c", "core.autocrlf=false", "-c", "user.name=Local control",
                    "-c", "user.email=control@example.invalid", "-c", "commit.gpgsign=false",
                    "commit", "-q", "-m", label, "--", PILOT)
                if git(repo, "diff", "--name-only", PIN, "HEAD") != PILOT:
                    raise RuntimeError("Unexpected change outside the control")
            ref = git(repo, "rev-parse", "HEAD")
            matched = passed >= 3
            status = "pass" if matched else "node_check_failed"
            expected = (0, passed + skipped, passed, 0, skipped, 0, status, int(not matched))
            check(repo, ref, expected)
            named = named_check(repo, valid)
            minimum = "Pass" if matched else "Reject"
            summary.append(f"| {label} | 0 | {passed} | {skipped} | {minimum} | {named} |")

    summary.extend(["", "Only the first row is upstream. All controls matched their expected results.", ""])
    text = "\n".join(summary)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
