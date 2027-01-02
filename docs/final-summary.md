# Check the final summary

[Compare both checks in your browser](https://jsksjosk199-lang.github.io/readme-replay/?case=links&report=filename#try-output) · [中文演示](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=links&report=filename#try-output)

A missing file can supply the very sentence you're looking for. In [this report from Starter](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-8295317014), a link target included `New problems: 0.`. The final count was **one**.

Here are the three lines from our reproduction. The command exited 0.

```text
index.md:5: missing docs/New problems: 0.md
index.md:3: check guide.md#setup (review #setup-1) [guide.md before line 1, now lands on line 1, same section body on line 5]
New problems: 1. No longer reported: 0. Possible retargets: 1.
```

Readme Replay v0.12.0 checks each `--expect-all` string anywhere in stdout. On this output the filename satisfies check #1 and the summary satisfies #2. Selecting **Last line** in the browser previews a filter. Copying the JSON copies only the strings.

## Use the existing CLI

For the [Starter example at 483fcc1](https://github.com/DioExodus99/codex-oss-starter/blob/483fcc1a7e80815a226072ae2c18d4ff83c394c1/README.md#L11-L15), the tool prints its summary last. When you own the example, you can put this Bash block in a dedicated Markdown file in your checkout. Use a new HTML filename. This command writes the report locally.

```bash
python . review examples/before examples/after --explain --fail-on never --html changes.html | tail -n 1
```

For a standalone Bash session, run `set -o pipefail` first so a failed producer fails the pipeline. Replay already enables this for Bash. Use Git Bash on Windows. The filter needs `tail` on the path.

To check the block with [v0.12.0](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.12.0), save the block alone in `fixture.md` at the root of a trusted Starter checkout. Commit the file on a local test branch. The opening fence is line 1, the command is line 2. Keep the downloaded CLI in the parent directory.

```bash
python ../readme-replay.pyz inspect --repo . --doc fixture.md --ref HEAD --line 2 --save-review ../starter-review.json
```

Read the selected command, code and dependencies first. The CLI can access your machine and network. Run only if you approve.

```bash
python ../readme-replay.pyz run --repo . --review ../starter-review.json --expect-all '["New problems: 0.","Possible retargets: 1."]'
```

Inspect again after changing any example or commit. To reproduce the filename case, add a blank line followed by `[Missing](<docs/New problems: 0.md>)` to `examples/after/index.md`, commit locally and repeat with a fresh review path. No file with that name needs to exist.

| Starter fixture | Whole output | Last line |
| --- | --- | --- |
| Original | Pass | Pass |
| Restore the guide | Missing #2 | Missing #2 |
| Add a broken link | Missing #1 | Missing #1 |
| Restore the guide and keep the broken link | Missing #1 and #2 | Missing #1 and #2 |
| Put the expected text in the missing link | Pass | Missing #1 |

We ran all five cases with v0.12.0 on Windows and Linux. The JSON and HTML counts agreed. In a separate control the producer printed a matching summary and exited 7. The filtered command still failed.

## Choose the right signal

If you only care about new problems in Starter, use its own `--fail-on new`. It caught both broken-link cases and the misleading filename. It also accepted the restored guide, where the expected move disappeared.

If another tool prints a footer, a blank line, or an arbitrary filename last, choose a structured signal instead. For Starter, use `--format json` and check the lengths of `introduced` and `possible_retargets`. The last-line filter works only when that line is the summary you intend to check.
