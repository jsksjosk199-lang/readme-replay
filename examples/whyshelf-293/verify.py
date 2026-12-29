"""Verify a reviewed whyshelf #293 proposal in a disposable, offline Git checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

BASE = "07513084f11324b49cb64f01625100d2dfd84811"
PATCH_HASH = "5b0b67a555fb96c2429923d55e90b70b79ebdcaed77bba726aa8eb0e0d8c0c5c"
TEST_NAME = "args::documented::documented_commands_parse"
README = "README.md"
PAGE = "site/content/docs/getting-started/quickstart.md"
NEW_PAGE = "site/content/docs/extra-sample.md"
IGNORED = "docs/unrelated-sample.md"


def shell(repo, *args):
    return sp.run(args, cwd=repo, text=True, encoding="utf8", errors="replace",
                  stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT, timeout=1200)


def checked(repo, *args):
    out = shell(repo, *args)
    if out.returncode:
        raise RuntimeError(f"{args[0]} failed with {out.returncode}\n{out.stdout[-1750:]}")
    return out.stdout.strip()


def git(repo, *args):
    return checked(repo, "git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false",
                   "-c", "user.name=Temporary fixture", "-c", "user.email=fixture@example.invalid",
                   "-c", "commit.gpgSign=false", *args)


def require(value, description):
    if not value:
        raise RuntimeError(description)


def gate(repo, base):
    lines = checked(repo, "just", "changes", base).splitlines()
    return [x for x in lines if x.startswith(("code=", "site="))]


def try_docs(repo, expect, marker=None):
    p = shell(repo, "cargo", "test", "--frozen", "-p", "whyshelf", "--bin", "whyshelf",
              TEST_NAME, "--", "--exact", "--nocapture")
    log = p.stdout
    if expect == "pass":
        ok = (p.returncode == 0 and 'Parser accepted 26 documented calls' in log and
              'test result: ok. 1 passed; 0 failed;' in log)
    else:
        ok = (p.returncode != 0 and "test result: FAILED. 0 passed; 1 failed;" in log
              and expect in log and marker in log)
    require(ok, f"unexpected check or zero tests for {expect}\n{log[-2200:]}")
    return dict(cargoExit=p.returncode, tests=1, expected=expect,
                marker=marker, matched=True)


def evaluate(source, patch):
    require(hashlib.sha256(patch.read_bytes()).hexdigest() == PATCH_HASH, "review the exact patch first")
    os.environ.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                      GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", CARGO_NET_OFFLINE="true",
                      INSTA_UPDATE="no", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    require(git(source, "rev-parse", BASE + "^{commit}") == BASE, "missing the pinned source")
    results = []
    with tempfile.TemporaryDirectory(prefix="rr-docs-") as td:
        root = Path(td)
        # workspace() uses CARGO_MANIFEST_DIR compiled into the test binary.
        # A target cache from another checkout can point at the wrong README.
        os.environ["CARGO_TARGET_DIR"] = str(root / "target")
        repo = root / "project"
        repo.mkdir()
        git(repo, "init", "--quiet", "-b", "ci/documentation-test")
        git(repo, "fetch", "--quiet", "--no-tags", str(source), BASE)
        git(repo, "checkout", "-q", "--detach", BASE)
        git(repo, "apply", "--check", str(patch))
        git(repo, "apply", "--index", str(patch))
        git(repo, "diff", "--cached", "--check")
        require(len(git(repo,"diff","--cached","--name-only").splitlines())==7, "wrong patch size")
        git(repo, "commit", "-qm", "Temporary reviewed test and checked-in tool")
        control = git(repo, "rev-parse", "HEAD")
        versions = [checked(repo, x, "--version") for x in ("rustc", "cargo", "just", "python3", "git")]
        print(versions,flush=True)
        checked(repo, "cargo", "fmt", "--all", "--", "--check")
        print("apply/format ok",flush=True)
        baseline = try_docs(repo, "pass")
        print("baseline",baseline,flush=True)
        cases = [
            ("readme-option", README, "whyshelf check ", "whyshelf check --rr-unknown ",
             ["code=true", "site=false"], "README.md:24", "--rr-unknown"),
            ("site-command", PAGE, "whyshelf check\n", "whyshelf imaginary-command\n",
             ["code=true", "site=true"], PAGE+":31", "imaginary-command"),
            ("new-page-option", NEW_PAGE, "", "# Sample\n\n~~~sh\nwhyshelf check --missing-option\n~~~\n",
             ["code=true", "site=true"], NEW_PAGE+":4", "--missing-option"),
            ("site-continued-option", PAGE, "whyshelf check\n", "whyshelf check \\\n    --removed-option\n",
             ["code=true", "site=true"], PAGE+":31", "--removed-option"),
            ("readme-extraction-failure", README, "whyshelf check ", "whyshelf check \"$INPUT\" ",
             ["code=true", "site=false"], "incomplete command inventory", "README.md"),
            ("valid-readme-only", README, "whyshelf check ", "whyshelf check --help ",
             ["code=true", "site=false"], "pass", None),
            ("unrelated-doc-only", IGNORED, "", "Independent note.\n",
             ["code=false", "site=false"], "pass", None),
        ]
        for case,path,old,new,expected_gate,expected,marker in cases:
            git(repo, "checkout", "-q", "--detach", control)
            file = repo / path
            if old:
                text = file.read_text("utf8")
                require(text.count(old)==1, f"{case} must have a unique mutation site")
                file.write_text(text.replace(old,new,1),"utf8",newline="\n")
            else:
                require(not file.exists(),f"{case} would overwrite a file")
                file.parent.mkdir(exist_ok=True,parents=True)
                file.write_text(new,"utf8",newline="\n")
            git(repo, "add", "--", path)
            git(repo, "commit", "-qm", "Synthetic control " + case)
            require(git(repo, "diff", "--name-only",control,"HEAD")==path, "unexpected changed path")
            actual=gate(repo,control)
            require(actual==expected_gate,f"unexpected gate for {case}: {actual!r}")
            run=try_docs(repo,expected,marker)
            require(not git(repo,"status","--porcelain"),"unintended workspace write")
            results.append(dict(case=case,path=path,gate=actual,**run))
            print(case,actual,run,flush=True)
        git(repo, "checkout", "-q", "--detach",control)
        restored=try_docs(repo,"pass")
        require(not git(repo,"status","--porcelain"),"dirty after restoration")
        return dict(source=BASE,patchHash=PATCH_HASH,versions=versions,formatChecked=True,patchApplies=True,
                    clean=baseline,changes=results,restored=restored,calls=26,parserOnly=True,
                    isolatedTarget=True,githubActionsRun=False,upstreamChanged=False)


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("source",type=Path,help="trusted, local copy containing the pinned commit")
    a.add_argument("--patch",type=Path,default=Path(__file__).with_name("integration.patch"))
    a.add_argument("--json",type=Path,help="new evidence file, optional")
    args=a.parse_args()
    data=evaluate(args.source.resolve(),args.patch.resolve())
    if args.json:
        with args.json.open("x",encoding="utf8") as f:
            json.dump(data,f,indent=2)
    print("Original, seven controlled changes and restoration verified.")


if __name__ == "__main__":
    main()
