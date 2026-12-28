# Preview: replay one Python README example

The [v0.10.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.10.0/readme-replay.pyz) and the source CLI both support standalone fenced Python examples.
Use it when a library's API can change independently of its published examples.
For a project's ordinary native unit tests, pytest or unittest may be sufficient.
Readme Replay adds reviewable code selection, pinned Git revisions, before/after
comparison and source-line reporting without making a second copy of an example.

## Run a reviewed example

[Try an offline search result](search-results.md#offline-check) to see how checking for `true` can match the wrong JSON field. The exercise uses only the standard library.

Use the Python 3.10+ interpreter and dependencies you trust, and Git 2.31+.
Replace `TOOL/skills/readme-replay/scripts/replay.py` with the path to `readme-replay.pyz` or the reviewed source script. Replace `PROJECT` with the local Git repository path and `31` with a document line.

```text
python TOOL/skills/readme-replay/scripts/replay.py inspect --repo PROJECT --python-example --line 31 --save-review python-review.json
python TOOL/skills/readme-replay/scripts/replay.py run --repo PROJECT --review python-review.json --exit-only
```

The first command **does not execute** the example. Review the exact source and
its effects before the second command. A saved Python review carries its mode;
do not pass `--python-example` or other selection options together with
`--review`. Alternatively, select with `--python-example --heading "Use" --block 1`:
the ordinal counts only Python fences. Normal shell fence ordinals do not change.
To compare an older code revision, use `--base OLD_COMMIT` during inspection.
For a changed or repeated baseline example selected by line, add `--base-line`.

Each run starts from the selected commit in a fresh local Git checkout. The
same interpreter that launched Readme Replay runs the snippet as a script.
It uses isolated Python mode (ignoring user-site packages and PYTHONPATH), with
the selected checkout's `src/` and root **first** on the import path. Use a
clean virtual environment containing only trusted required dependencies; do
not rely on an installed version of the target project. Dependencies and
build steps are not automatically installed or pinned. This is **not a sandbox**:
trusted snippet and project code can still access host files and network.

## Pick the right success criterion

- Use `--expect "EXPECTED_TEXT"` instead of `--exit-only` when the example
  prints a stable result. This requires exit 0 **and** matching stdout.
- Use explicit `--exit-only` when it is sufficient to verify that a complete
  script runs without uncaught exceptions. It is available only for opted-in
  Python examples. Write executable `assert` statements inside examples when
  you want to check their return values. Comments describing expected values
  do not become assertions; a silent wrong result can pass an exit-only check.
- The JSON report records `check: "exit-only"` and
  `expected_stdout_matched: null` when stdout is not checked. Nonzero exit
  and timeout still fail. For Python exceptions the report gives a document
  failure line when available; raw traceback and stdout are not published.

Run with `--format markdown --github-repo OWNER/REPO` for a pinned-source
summary, using the repository containing the actual revisions. This checks
one standalone `python`/`py` fence, not doctest prompts, notebook sessions,
dependent multi-fence tutorials, or an entire package.

## Checking an installed release instead of source

This runner deliberately imports from the pinned checkout, so it cannot
prove that the wheel a visitor installs from PyPI contains working examples.
For that different check, see the
[optional published-package smoke-test proposal](../examples/zephirum-78/README.md):
inspect the exact committed fence read-only, use a separate fresh virtual
environment outside the checkout, verify the installed package and compare
complete stdout. It is a companion example, not a released CLI/Action feature
or a claim of upstream adoption.

## Recurring checks

Use a reviewed, immutable tool source commit and a trusted target branch.
After an initial successful review, keep the approved digest in CI. The
CLI accepts a full target commit ID and the approved digest.

```text
python TOOL/skills/readme-replay/scripts/replay.py run --repo PROJECT --ref FULL_COMMIT_ID --python-example --heading "Use" --block 1 --digest REVIEWED_DIGEST --exit-only
```

Before updating a digest, review the changed code. This intentionally fails
closed if the excerpt changes. Start on trusted pushes with read-only CI
permissions, no secrets, and no untrusted PR execution. The existing composite
Action and the `workflow` generator still target shell examples only. See the
[labalias proposal](../examples/labalias-6/README.md) for a specific workflow
template. The source runner's unit tests cover pinned imports, syntax and
assertion failures, wrong stdout, timeouts and tampered previews.
