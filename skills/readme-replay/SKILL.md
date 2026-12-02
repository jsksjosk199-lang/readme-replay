---
name: readme-replay
description: Verify a README or docs quickstart by replaying a Bash, PowerShell, or console code fence in clean local checkouts at pinned Git commits. Use for broken install examples, README line links, and before-and-after evidence for a release or PR.
license: MIT
---

# Readme Replay

Run one reviewed code fence against committed files. Use two revisions when the question concerns a fix or regression.

Requires Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows, use Git Bash for Bash fences.

1. Identify the local repo, documentation path, target ref, and an observable success message. For a GitHub `/blob/` link with a line anchor, resolve the ref and repo-relative path against the local repo and pass its line with `--line`. If a range covers multiple fences, confirm which one to run. Given a heading, use its exact ATX text and the one-based fence ordinal. Choose the baseline from the user's reference or explain its provenance.
2. Inspect before execution. Inspect prints the source, line span, commit ID, and digest for each revision. For `console` and `shell-session`, inspect lists the commands taken from lines beginning with `$ `. Those commands must be complete on one line. Confirm the selected commands, working directory, prerequisites, and effects. Execute trusted examples within the user's requested scope. Flag examples needing a secret, persistent service, privileged operation, or publication and explain what evidence is available locally.
3. When selecting by line, a baseline is matched automatically when one fence has the same text and mode in the baseline document. For an edited or repeated example, identify the baseline fence and pass `--base-line`. Save the inspection with `--save-review`, then pass the reviewed file to `run --review` with the literal stdout substring. The runner checks the source lines, commands, and digests against the pinned commits before executing. Both checkouts start at the repo root with transient home and temp directories. The host filesystem and network remain available to the reviewed commands.
4. Report the per-revision status, commit, source line or span, and whether the fence itself changed. If a command exited successfully without the expected text, report the unmet expectation. If a failure line is absent, report the fenced span. Save the JSON when a PR or release needs reproducible evidence. Limit the conclusion to the selected fence and host. Make doc edits only within the requested scope.

Run the bundled [replay.py](scripts/replay.py) with the project repo as `--repo`. Replace the uppercase placeholders for the project. Omit `--base` for a single revision.

```text
python PATH_TO_SKILL/scripts/replay.py inspect --repo PROJECT --base OLD_REF --ref NEW_REF --line 60 --save-review replay-review.json
python PATH_TO_SKILL/scripts/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT"
```

Use Python's actual launcher on the host. Replace `60` with a line in the example. Set `--doc docs/start.md` for another document. To select by heading, use `--heading "Quick start" --block 2` in place of `--line`. The review file must be new and includes the snippet source. Use `--bash` to select Git Bash explicitly on Windows. Exit 0 means the target passed, 1 means the target failed its check, and 2 means the runner could not complete the replay. Read the JSON for the baseline status.
