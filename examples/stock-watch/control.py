"""Exercise a deliberate skip in a temporary clone of one reviewed SDK revision."""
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


def main(sdk):
    if git(sdk, "rev-parse", "HEAD") != PIN:
        raise RuntimeError("Review the exact SDK revision before running this experiment")
    original = check(sdk, PIN, (0, 3, 3, 0, 0, 0, "pass", 0))
    with tempfile.TemporaryDirectory() as folder:
        repo = Path(folder) / "control"
        git(sdk, "clone", "--quiet", "--no-local", "--no-checkout", str(sdk), str(repo))
        git(repo, "-c", "core.autocrlf=false", "checkout", "--quiet", "--detach", PIN)
        test = repo / PILOT
        source = test.read_bytes()
        marker = b"test('ignore harmless row and column reordering'"
        if source.count(marker) != 1:
            raise RuntimeError("Unexpected pilot source")
        test.write_bytes(source.replace(marker, marker.replace(b"test(", b"test.skip(")))
        git(repo, "-c", "user.name=Local control", "-c", "user.email=control@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-q", "-m", "Synthetic skip", "--", PILOT)
        changed = git(repo, "rev-parse", "HEAD")
        if git(repo, "diff", "--name-only", PIN, changed) != PILOT:
            raise RuntimeError("Unexpected change outside the control")
        control = check(repo, changed, (0, 3, 2, 0, 1, 0, "node_check_failed", 1))

    summary = [
        "### Stock Watch · minimum of 3 passes",
        "",
        "| Source | Node exit | Tests | Pass | Fail | Skip | Cancel | Replay | Replay exit |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |",
    ]
    for label, row in [("Reviewed SDK", original), ("Temporary skip", control)]:
        summary.append("| " + " | ".join(map(str, [label, *row])) + " |")
    summary.extend(["", "The skipped test was introduced only in a temporary clone. Both outcomes matched the experiment.", ""])
    text = "\n".join(summary)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
