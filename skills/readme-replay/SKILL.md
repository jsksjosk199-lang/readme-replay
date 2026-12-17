---
name: readme-replay
description: Verify a README or docs quickstart by replaying a Bash, PowerShell, or console code fence in clean local checkouts at pinned Git commits. Also inventory direct POSIX CLI invocations across committed Markdown and validate them with a maintainer-approved parser without running the examples. Use for broken install examples, README line links, outdated commands/flags, and release or PR evidence.
license: MIT
---

# Readme Replay

Run one reviewed code fence against committed files. Use two revisions when the question concerns a fix or regression.

Requires Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows, use Git Bash for Bash fences.

1. Identify the local repo, documentation path, target ref, and an observable success message. For a GitHub `/blob/` link with a line anchor, resolve the ref and repo-relative path against the local repo and pass its line with `--line`. If a range covers multiple fences, confirm which one to run. Given a heading, use its exact ATX text and the one-based fence ordinal. Choose the baseline from the user's reference or explain its provenance.
2. Inspect before execution. Inspect prints the source, line span, commit ID, and digest for each revision. For `console` and `shell-session`, inspect lists the commands taken from lines beginning with `$ `. Those commands must be complete on one line. Confirm the selected commands, working directory, prerequisites, and effects. Execute trusted examples within the user's requested scope. Flag examples needing a secret, persistent service, privileged operation, or publication and explain what evidence is available locally.
3. When selecting by line, a baseline is matched automatically when one fence has the same text and mode in the baseline document. For an edited or repeated example, identify the baseline fence and pass `--base-line`. Save the inspection with `--save-review`, then pass the reviewed file to `run --review` with the literal stdout substring. The runner checks the source lines, commands, and digests against the pinned commits before executing. Both checkouts start at the repo root with transient home and temp directories. The host filesystem and network remain available to the reviewed commands.
4. Report the per-revision status, commit, source line or span, and whether the fence itself changed. Use `run --format markdown` for a table to paste into a PR. Add `--github-repo OWNER/REPO` if that GitHub repository contains the compared commits. Default JSON remains available for scripts. Limit conclusions to the selected fence and host. Make doc edits within the requested scope.

5. If the user wants a recurring check in their own trusted GitHub.com project, first choose and review a **single-target** example and run it successfully with a public, stable expected stdout substring. With a current runner that supports `workflow`, ask which dedicated or protected branch is appropriate (or use the explicit branch the user already supplied), then generate YAML with `workflow --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT" --branch TRUSTED_BRANCH`. Show the proposed workflow and its limitations. It pins reviewed command content, not all future project code; execute only trusted project changes, with read-only permissions and no secrets. Do not add or publish a workflow unless authorized. If the document has no unique enclosing heading for a line selection, identify or add a stable heading within scope and inspect again. For a two-revision review use `run`, not the recurring workflow generator.

6. If the request is to check command names or options across documentation without executing examples, choose `audit` instead of `run`. Use `audit --repo PROJECT --scan README.md --scan DOCS_DIR --command CLI --inventory-only` for a committed inventory; do not label it a parser pass. For literal commands with a standalone trailing backslash followed by indented option lines, add `--join-options` only on unprompted POSIX examples. Report the full line range when `end_line` is present. For validation, use an explicitly trusted adapter (`--validator` with repeated `--validator-arg`) that calls the project's actual argument parser, or integrate the inventory into its native tests. Never execute documentation commands in this mode. Report the pinned commit, file/line, parser rejection or diagnostic, and whether dynamic tokens were replaced with explicit representative literals or pipeline tails omitted. Unsupported matched constructs and empty inventories must not be treated as success. Inspect the trusted parser and adapter; neither runs in a security sandbox. If CI integration is requested, ensure the check also runs on documentation-only PRs; don't modify other people's repositories or install workflow changes without authorization.

Run the bundled [replay.py](scripts/replay.py) with the project repo as `--repo`. Replace the uppercase placeholders for the project. Omit `--base` for a single revision.

```text
python PATH_TO_SKILL/scripts/replay.py inspect --repo PROJECT --base OLD_REF --ref NEW_REF --line 60 --save-review replay-review.json
python PATH_TO_SKILL/scripts/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT"
```

Use Python's actual launcher on the host. Replace `60` with a line in the example. Set `--doc docs/start.md` for another document. To select by heading, use `--heading "Quick start" --block 2` in place of `--line`. The review file must be new and includes the snippet source. Use `--bash` to select Git Bash explicitly on Windows. Exit 0 means the target passed, 1 means the target failed its check, and 2 means the runner could not complete the replay. Read the JSON for the baseline status.
