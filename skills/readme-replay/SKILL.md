---
name: readme-replay
description: Check whether a README or Markdown quickstart still works at one or two Git commits. Locate examples by line, audit documented CLI flags without running them, or replay a reviewed shell or Python example and verify its output. Use for documentation regressions, release checks and evidence for a pull request.
license: MIT
---

# Readme Replay

Use the bundled [replay.py](scripts/replay.py) with Python 3.10+ and Git 2.31+.
Replace `TOOL` below with the path to this copy of `scripts/replay.py`.
Use `--repo` for the local project. A checkout can be read at a commit even
when the working tree has edits. Uncommitted changes are outside the result.

## Choose how much to do

- **Find examples.** Use `locations --repo PROJECT --scan README.md --command CLI`.
  This lists line numbers without printing arguments. Add `--require-each` if every
  selected document must mention the command.
- **Check options without executing documentation.** Use [the audit route](#audit-cli-arguments).
- **Verify behavior.** Inspect one example, review what will execute, then run
  it with a check that represents the user's intended outcome.
- **Suggest CI.** Start with a passing, single-revision shell example. Use
  [a trusted push workflow](#suggest-a-workflow) only if requested.

## Select and review

1. Identify the local checkout, committed document, target and optional baseline.
   Use the user's reference or explain how you chose the baseline. Resolve a
   GitHub line link against that repository. If a range crosses several fences,
   identify the intended example before proceeding.
2. Use a line in the example, or replace `--line 60` with an exact heading
   and a one-based block number such as `--heading "Quick start" --block 2`.
   For a moved example, a unique identical baseline is matched automatically.
   For edits or duplicates, review the old location and add `--base-line N`.
3. Choose a new filename for `--save-review`. Omit `--base OLD_REF` for one
   revision. The review contains source text. Keep private reviews local.

```text
python TOOL inspect --repo PROJECT --doc README.md --line 60 --ref NEW_REF --base OLD_REF --save-review review.json
```

Default selection covers Bash, PowerShell and console transcripts. Use Git Bash
on Windows for Bash and console, or PowerShell 7.4+ for PowerShell. Inspect every
`$ ` line in a console example, including lines that might actually be output.
Use `--bash PATH` to select a specific Bash for local runs.

For standalone `python` or `py` fences, add `--python-example` to inspection.
For `pycon` or `python-console` sessions, add `--python-transcript` instead.
Each selector counts its own fence types. Never change a highlighting label or
reinterpret a transcript as a script just to make it selectable.

Show the exact commands, source ranges and pinned commits. Check the project,
dependencies, working directory, and effects. Respect any review pause the user
requested. Only execute trusted examples with permission. A fresh checkout
starts at the project root and still has access to the host and network.
Stop before side effects outside scope such as publishing, installing a service
or using credentials. Offer the inspection alone where appropriate.

## Verify the requested outcome

Use the saved file so Replay rechecks the preview against Git. Do not repeat
inspection selectors, refs or digests with `--review`.

```text
python TOOL run --repo PROJECT --review review.json --expect-line "ready"
```

Choose **one** check. Never repeat or combine flags.

| Promise | Check |
| --- | --- |
| Complete status or count on a line | `--expect-line "ready"`. Exact case and spaces. `already` fails. |
| Stable text within a longer line | `--expect "TEXT"` |
| Multiple distinct fragments, any order | `--expect-all '["ready","finished"]'`. Use 2–32 values. |
| One complete Node 24 test summary | `--min-node-passes 1` or the actual minimum. No failures or cancellations. |
| Python prompts and their expected responses | `--min-doctests N`. Required for `--python-transcript`. Count imports and `>>>` prompts, excluding `...` continuations. A skip directive rejects the block. |
| An ordinary Python script where exit status alone suffices | `--exit-only` |

A matching line can come from an earlier retry. Separate fragments can belong
to different records. A count cannot identify which tests passed. If the
promise concerns a particular record, package or test name, use a separately
reviewed project-specific assertion and state which check proved what.

Exit 0 means the **target** passed, 1 means it failed and 2 means Replay could
not complete the check. Read both results. Report commits, source lines, whether
the example changed and each status. For a complete line, `matched_stdout_line`
is an output position, distinct from the Markdown source. For `--expect-all`,
`missing_expectation_indices` starts at 1. Use `--format markdown` to prepare a
PR table. Add `--github-repo OWNER/REPO` only if it contains both commits.
Limit conclusions to the selected example and environment.

## Audit CLI arguments

```text
python TOOL audit --repo PROJECT --scan README.md --scan DOCS_DIR --command CLI --inventory-only
```

Inventory is limited to direct invocations in supported POSIX shell fences.
Use `--join-options` for literal indented continuation options in unprompted
examples. Report the entire span if `end_line` is present. For parser verification,
substitute an explicitly trusted `--validator` with repeated `--validator-arg`
values. Inspect its source and the argument parser before using it. They execute
on the host even though the documented commands are never run by this route.

Report the commit, path, line, rejected arguments by position where possible,
diagnostics, omitted pipeline tails and any explicit substitutions for dynamic
tokens. An incomplete or empty inventory cannot prove success. Do not confuse
finding a line with a parser accepting it.

## Suggest a workflow

Use a reviewed shell example at one revision and a stable public expectation.
Use the trusted branch the user specified, or establish which branch is trusted
before generating YAML. A line selection needs a unique enclosing heading.

```text
python TOOL workflow --repo PROJECT --review review.json --expect-line "ready" --branch TRUSTED_BRANCH
```

The proposal uses a pinned Action with read-only permissions. Future project
code remains part of the trust decision. Keep secrets and untrusted pull
requests out. Review the YAML before adoption and only publish workflow changes
when authorized. For a separate parser-only CI check, ensure documentation-only
changes are covered.
