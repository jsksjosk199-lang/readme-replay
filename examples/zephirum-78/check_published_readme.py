#!/usr/bin/env python3
"""Optional companion to Readme Replay inspect for a trusted installed Python wheel.

This example never installs packages. It checks one reviewed, finite Python fence
against a clean virtual environment supplied by the maintainer. It is not a sandbox.
"""

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from itertools import zip_longest
from pathlib import Path
import re
import subprocess
import sys
import sysconfig
import tempfile
from urllib.parse import urlsplit


class CheckError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def reviewed_fence(path, commit, approved_digest):
    """Accept a fresh inspection from the pinned, read-only inspector."""
    require(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit), "Expected a full Git commit ID.")
    require(re.fullmatch(r"[0-9a-f]{64}", approved_digest), "Expected a reviewed SHA-256 digest.")
    review = json.loads(path.read_text(encoding="utf-8"))
    require(review["format"] == "readme-replay/python-inspection-v1", "Not a Python inspection.")
    require(review["document"] == "README.md", "Inspect README.md for this example.")
    require(set(review["runs"]) == {"target"}, "Use a single-target inspection.")
    entry = review["runs"]["target"]
    require(entry["commit"] == commit, "Inspection is for a different commit.")
    require(entry["shell"] == entry["fence_mode"] == "python", "Expected a Python fence.")
    snippet = entry["snippet"]
    require(isinstance(snippet, str) and bool(snippet.strip()), "Empty or invalid snippet.")
    digest = sha256(("python\n" + snippet).encode("utf-8"))
    require(entry["digest"] == digest == approved_digest,
            "README example changed or inspection was altered; review again before executing.")
    start, end = entry["lines"]
    require(type(start) is int and type(end) is int and start > 0 and end >= start
            and snippet.endswith("\n") and end - start + 1 == len(snippet[:-1].split("\n")),
            "Unexpected source line range.")
    return snippet, {"document": review["document"], "commit": commit,
                     "lines": [start, end], "reviewed_digest": digest}


def normalized_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def installed_wheel(repo, distribution, module, report, local_fixture):
    require(sys.flags.isolated and sys.prefix != sys.base_prefix,
            "Run with -I using a dedicated virtual-environment interpreter.")
    repo = repo.resolve()
    prefix = Path(sys.prefix).resolve()
    require(repo.is_dir(), "Target checkout does not exist.")
    require(not Path.cwd().resolve().is_relative_to(repo) and not prefix.is_relative_to(repo),
            "The working directory and virtual environment must be outside the target checkout.")
    require(not any(Path(p).resolve().is_relative_to(repo) for p in sys.path),
            "The checkout is present on sys.path.")
    config = (prefix / "pyvenv.cfg").read_text(encoding="utf-8").splitlines()
    require(any(line.strip().lower() == "include-system-site-packages = false" for line in config),
            "Use a virtual environment without system site packages.")
    require(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", module),
            "This example checks one top-level import name.")
    roots = {Path(sysconfig.get_path(key)).resolve() for key in ("purelib", "platlib")}
    require(all(root.is_relative_to(prefix) for root in roots), "Unexpected site-package roots.")
    dist = importlib.metadata.distribution(distribution)
    spec = importlib.util.find_spec(module)
    require(spec is not None and spec.origin is not None, "Installed import not found.")
    origin = Path(spec.origin).resolve()
    require(any(origin.is_relative_to(root) for root in roots),
            "Import resolves outside the virtual environment's site packages.")
    require(dist.files is not None and any(Path(dist.locate_file(f)).resolve() == origin for f in dist.files),
            "Import is not recorded as a file of the requested distribution.")

    installation = json.loads(report.read_text(encoding="utf-8"))
    matches = [
        entry for entry in installation["install"]
        if normalized_name(entry["metadata"]["name"]) == normalized_name(distribution)
    ]
    require(len(matches) == 1 and matches[0]["requested"] is True,
            "Pip report does not record a new, directly requested package installation.")
    entry = matches[0]
    require(entry["metadata"]["version"] == dist.version,
            "Pip report and installed distribution versions differ.")
    download = entry["download_info"]
    url = urlsplit(download["url"])
    require(url.path.lower().endswith(".whl"), "Expected a wheel, not a source build.")
    if local_fixture:
        require(url.scheme == "file" and url.netloc in ("", "localhost"),
                "Fixture mode accepts only a local wheel report.")
    else:
        require(url.scheme == "https" and url.hostname == "files.pythonhosted.org"
                and url.port in (None, 443) and url.username is None and url.password is None,
                "Pip report does not identify a wheel from PyPI's public file host.")
    digest = download["archive_info"]["hashes"]["sha256"]
    require(re.fullmatch(r"[0-9a-f]{64}", digest), "Pip report has no valid wheel SHA-256.")
    return {"distribution": distribution, "version": dist.version,
            "source_mode": "local-wheel-fixture" if local_fixture else "pypi-wheel",
            "wheel_sha256": digest, "import_from_installed_distribution": True}


def exact_output(snippet, expected, timeout):
    require(bool(expected) and len(expected) <= 65536, "Expected small, nonempty stdout bytes.")
    expected.decode("utf-8")
    expected = expected.replace(b"\r\n", b"\n")
    result = {"check": "exact-stdout", "expected_stdout_sha256": sha256(expected)}
    with tempfile.TemporaryDirectory(prefix="published-readme-home-") as home:
        keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG", "LC_ALL", "TZ"}
        env = {key: value for key, value in os.environ.items() if key.upper() in keep}
        env.update(HOME=home, USERPROFILE=home, TMP=home, TEMP=home, TMPDIR=home)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "-X", "utf8", "-c", snippet],
                cwd=Path.cwd(), env=env, stdin=subprocess.DEVNULL,
                capture_output=True, timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            return {**result, "status": "timeout", "exit_code": None}
    actual = proc.stdout.replace(b"\r\n", b"\n")
    equal = actual == expected
    different = next(
        (i for i, (a, b) in enumerate(
            zip_longest(actual.split(b"\n"), expected.split(b"\n")), start=1) if a != b),
        None,
    )
    status = "nonzero_exit" if proc.returncode else ("pass" if equal else "stdout_mismatch")
    return {**result, "status": status, "exit_code": proc.returncode,
            "stdout_matched": equal, "first_different_stdout_line": different,
            "observed_stdout_sha256": sha256(actual),
            "stdout_bytes": len(proc.stdout), "stderr_bytes": len(proc.stderr)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--review-only", action="store_true", help="Do not execute or install anything.")
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--distribution")
    parser.add_argument("--module")
    parser.add_argument("--pip-report", type=Path)
    parser.add_argument("--expect-file", type=Path)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--local-wheel-fixture", action="store_true", help="Only for our offline fixture test.")
    args = parser.parse_args()
    try:
        snippet, evidence = reviewed_fence(args.review, args.commit, args.digest)
        compile(snippet, "README.md", "exec")  # Syntax validation, no execution.
        if args.review_only:
            result = {**evidence, "status": "review_ok"}
        else:
            require(all((args.repo, args.distribution, args.module, args.pip_report, args.expect_file)),
                    "Run requires --repo, --distribution, --module, --pip-report and --expect-file.")
            require(1 <= args.timeout <= 300, "Timeout must be between 1 and 300 seconds.")
            provenance = installed_wheel(args.repo, args.distribution, args.module, args.pip_report,
                                         args.local_wheel_fixture)
            result = {**evidence, **provenance, **exact_output(snippet, args.expect_file.read_bytes(), args.timeout)}
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if result["status"] in ("pass", "review_ok") else 1
    except (CheckError, SyntaxError, OSError, UnicodeError, ValueError, TypeError, KeyError,
            ImportError, importlib.metadata.PackageNotFoundError) as error:
        # Don't print arbitrary package output, URLs, environment data or raw tracebacks.
        message = str(error) if isinstance(error, CheckError) else "Invalid or unavailable inspection, installation or input."
        print(json.dumps({"status": "setup_error", "error": message}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
