#!/usr/bin/env python3
"""Build the single-file Readme Replay demo and CLI from a Git release."""

import argparse
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
FILES = ("LICENSE", "examples/demo.py", "skills/readme-replay/scripts/replay.py")
AUDIT = "skills/readme-replay/scripts/audit.py"
LAUNCHER = """import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

if len(sys.argv) == 1 or sys.argv[1] in ("-h", "--help"):
    print("Usage: python readme-replay.pyz demo | inspect [options] | run [options] | workflow [options] | audit [options] | locations [options]")
    print("Use <command> --help for options. Older runner revisions may not support workflow, audit or locations.")
    raise SystemExit(0)

command = sys.argv[1]
if command not in ("demo", "inspect", "run", "workflow", "audit", "locations"):
    raise SystemExit("Choose demo, inspect, run, workflow, audit or locations.")
if command == "demo" and len(sys.argv) != 2:
    raise SystemExit("The demo takes no arguments.")
runner = "skills/readme-replay/scripts/replay.py"
audit = "skills/readme-replay/scripts/audit.py"
with tempfile.TemporaryDirectory(prefix="readme-replay-bundle-") as directory:
    with ZipFile(sys.argv[0]) as archive:
        names = (runner, "examples/demo.py")
        if audit in archive.namelist():
            names += (audit,)
        elif command in ("audit", "locations"):
            raise SystemExit("This bundle revision does not include the Markdown scanner.")
        for name in names:
            path = Path(directory, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(name))
    entry = Path(directory, "examples/demo.py" if command == "demo" else runner)
    args = [] if command == "demo" else sys.argv[1:]
    result = subprocess.run([sys.executable, os.fspath(entry), *args], check=False)
raise SystemExit(result.returncode)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="existing Git tag or commit to package")
    parser.add_argument("output", type=Path, help="path for the new .pyz file")
    args = parser.parse_args()
    commit = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", "--end-of-options", f"{args.ref}^{{commit}}"],
        text=True,
    ).strip()
    payload = {
        name: subprocess.check_output(["git", "-C", str(ROOT), "show", f"{commit}:{name}"])
        for name in FILES
    }
    # The generator can still bundle older releases without the audit module.
    optional = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{AUDIT}"],
                              capture_output=True, check=False)
    if optional.returncode == 0:
        payload[AUDIT] = optional.stdout
    with ZipFile(args.output, "x") as archive:
        for name, data in {"__main__.py": LAUNCHER.encode(), **payload}.items():
            entry = ZipInfo(name)
            # ZipInfo otherwise records a different creator OS on Windows.
            entry.create_system = 3
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"Packaged {commit} in {args.output}")


if __name__ == "__main__":
    main()
