---
name: readme-replay
description: Verify a README or docs quickstart by replaying a Bash, PowerShell, or console code fence in clean local checkouts at pinned Git commits. Use for broken install examples, before-and-after documentation checks, and release or PR evidence tied to an exact code block.
license: MIT
---

# Readme Replay

Run one reviewed code fence against committed files. Use two revisions when the question concerns a fix or regression.

Requires Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows, use Git Bash for Bash fences.

1. Identify the repo, documentation path, exact ATX heading (such as `Quick start`), and the ordinal of the supported fence under it. Identify one observable success message already implied by the example. Choose the baseline from the user's reference or explain its provenance.
2. Inspect before execution. Inspect prints the source, line span, commit ID, and digest for each revision. For `console` and `shell-session`, inspect lists the commands taken from lines beginning with `$ `. Those commands must be complete on one line. Confirm the selected commands, working directory, prerequisites, and effects. Execute trusted examples within the user's requested scope. Flag examples needing a secret, persistent service, privileged operation, or publication and explain what evidence is available locally.
3. Save the inspection for replay with `--save-review`. After reviewing the commands, pass the file to `run --review` with a literal stdout substring for success. The runner checks the document and digests against the saved full commit IDs before executing either fence. Both checkouts start at the repository root with transient home and temp directories. The host filesystem and network remain available to the reviewed commands.
4. Report the per-revision status, commit, source line or span, and whether the fence itself changed. If a command exited successfully without the expected text, report the unmet expectation. If a failure line is absent, report the fenced span. Save the JSON when a PR or release needs reproducible evidence. Limit the conclusion to the selected fence and host. Make doc edits only within the requested scope.

Run the bundled [replay.py](scripts/replay.py) with the project repo as `--repo`. Replace the uppercase placeholders for the project. Omit `--base` for a single revision.

```text
python PATH_TO_SKILL/scripts/replay.py inspect --repo PROJECT --base OLD_REF --ref NEW_REF --heading "Quick start" --save-review replay-review.json
python PATH_TO_SKILL/scripts/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT"
```

Use Python's actual launcher on the host. Add `--doc docs/start.md` or `--block 2` to `inspect` when needed. The review file must be new and includes the snippet source. Use `--bash` to select Git Bash explicitly on Windows. Exit 0 means the target passed, 1 means the target failed its check, and 2 means the runner could not complete the replay. Read the JSON for the baseline status.
