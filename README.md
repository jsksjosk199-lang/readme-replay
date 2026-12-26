# Readme Replay

**Catch broken README commands even when they exit 0.**

In a real Bash Handbook example, both versions exited successfully. The old one printed the literal word `now`; adding a single `$` made it print the time. Readme Replay rejected the first output and accepted the fix.

| Same README example | Exit | Standard output | Replay |
| --- | ---: | --- | --- |
| Before | 0 | `now` | Failed: expected `:` |
| After | 0 | A time containing `:` | Passed |

[**Try output checks in your browser**](https://jsksjosk199-lang.github.io/readme-replay/#try-output) · [Real replay report](docs/field-test.md#a-one-character-documentation-fix) · [Offline demo](#single-file-demo) · [Install the skill](#try-it) · [简体中文](README.zh-CN.md)

In the browser, add `total=3` below `ready` to see both checks pass. Copy the JSON for `--expect-all`. The preview compares text locally and runs no commands.

**Does the example retry?** [See how two attempts can look like one success](https://jsksjosk199-lang.github.io/readme-replay/?case=attempts#try-output). `--expect-all` searches all of stdout. To require both fields on the same attempt, [check its final record](docs/retries.md).

**What if Node ran zero tests?** [Open an empty run that exited 0](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=empty). Switch to **3 passed**, then try a minimum of 4. [Reproduce it using Runfilm](docs/github-actions.md#runfilm-example) or [see the passing GitHub Actions run](https://github.com/jsksjosk199-lang/runfilm/actions/runs/51595479585).

[Tell us what happened or where you got stuck](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml). One sentence helps. If Replay caught a problem for you, a GitHub star helps others find it.

Readme Replay runs one reviewed example from a trusted Git repository at pinned commits and checks its output. Use it from your terminal, an agent, or GitHub Actions. It is open source under [MIT](LICENSE).

## Try it

[Download v0.10.0](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.10.0/readme-replay.pyz) · [Watch the 17-second replay](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-en.mp4) · [Public CI results](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions setup](docs/github-actions.md)

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

GitHub CLI 2.90+ also supports installing a pinned release into the current Codex project.

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.10.0 --agent codex --scope project
```

Open a Git repository in an agent that supports Agent Skills and try this prompt.

> Use readme-replay to find one self-contained Bash or PowerShell example in this README. Show the exact command, source lines, and candidate success output first. Wait for my approval before running anything. Then compare HEAD with the last release tag and report the result at each revision.

You can also give the agent a GitHub permalink to a specific example and the output you expect. The skill runs reviewed Bash and PowerShell fences from trusted local projects. Bash also handles terminal transcripts with `$ ` prompts. It needs Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows use Git Bash for Bash fences and transcripts.

Use the [native plugin setup](docs/plugins.md) if you manage skills through the Codex or Claude Code plugin interface.

## Use it in a real project, not just a demo

**Independent test.** A tester installed the plugin in Codex CLI on Ubuntu 24.04 (WSL2) and replayed a Bash Handbook example at two commits. Both runs printed the expected `9`. [Test report](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220) · [Firsthand walkthrough on Medium](https://medium.com/@loga2480.g/exploring-readme-replay-through-interactive-testing-a8b5b8f0a87d)

**Trying it yourself?** [Share a real example or feedback](https://github.com/jsksjosk199-lang/readme-replay/issues/2). The tool is free under [MIT](LICENSE).

**Want help setting it up?** [See a sample check](docs/quickstart-ci-pilot.md) or [discuss a paid setup for one README command](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml). The form is public. Use a public link or a synthetic example.

If you maintain a README, pick a short example that runs locally and has a known success message. After one reviewed successful run, the `workflow` command in v0.10.0 generates a proposed GitHub Actions check for future pushes to a trusted branch. No manual commit ID entry on each update; unexpected output fails the check and changed command text requires a fresh review.

> Use readme-replay to inspect one self-contained example in my README, and show the exact commands for review. After approval, test it against the expected output and generate a proposed recurring check for the trusted main branch. Do not add a workflow until I approve it.

[Step-by-step setup](docs/github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update) · [Real Table Delta check: a wrong CSV report was detected in a controlled local regression](docs/adoption-example.md) · [Share an actual use case or integration need](https://github.com/jsksjosk199-lang/readme-replay/issues/2)

**Does your README say `npm test`?** [`--min-node-passes 1`](docs/github-actions.md#require-passing-node-tests) catches a summary with zero passes. A name filter can still miss every test and report a file as one pass. [Compare two runs that both say “1 passed”](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=filter).

In a [local trial on gated-mcp](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7658764973), the repository owner's AI assistant reported that `npm test` passed 47 tests and exited 0 three times. Readme Replay passed the checks with minimums of 1 and 47. When the assistant deliberately raised the minimum to 48, Replay returned `node_check_failed` and exited 1.

The generator prints YAML for review. You decide whether to install the workflow. Review all project changes and dependencies before running commands. Replay runs without a sandbox.

## Catch outdated commands and flags without running examples

Maintaining a CLI with many README and website examples? The `audit` command
extracts direct CLI argument lists from selected Markdown
documents at a pinned Git revision. Connect your **actual CLI parser** to fail
CI on rejected commands or flags, including documentation-only changes. No
documented command is executed.

For unprompted shell examples that wrap options onto indented lines, use
`audit --command curl --join-options --inventory-only`. The report includes
the full line range. It also flags an unquoted `&` that would split a URL.

[Parser-only setup and adapter contract](docs/command-audit.md) ·
[Real whyshelf #293 requirement: 25 documented calls inventoried and a proposed native-parser integration](examples/whyshelf-293/README.md)

Use the inventory to see which arguments the scanner found. A parser checks whether the CLI accepts those arguments. Use `run` to check actual output.

## Preview: test standalone Python examples

For a Python library whose README contains a runnable `python` or `py` fence,
the v0.10.0 CLI offers `--python-example`. Review one example,
then execute it against the selected checkout's code. Require a literal stdout
substring or explicitly use `--exit-only` for a silent example. Existing shell
selection and output checks are unchanged.

[Python example setup](docs/python-examples.md) ·
[Public labalias #6 requirement and proposed CI integration](examples/labalias-6/README.md).
The latter is a maintainer-side proposal, not a claimed external adoption.
This experimental mode works in the v0.10.0 single-file CLI and the source CLI.
The Action and workflow generator still handle shell examples only.

## Single-file demo

![Readme Replay demo. The same quickstart exits 2 on the old commit and passes on the fixed commit with expected output total=3.](docs/replay-result.png)

Download [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.10.0/readme-replay.pyz), then run this in the download folder. The offline demo uses the Python, Git and shell prerequisites above.

```sh
python readme-replay.pyz demo
```

Use `python3` if needed. The [v0.10.0 release](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.10.0) includes `inspect`, `run`, `workflow` and `audit` in the same file. For command options, try `python readme-replay.pyz audit --help`.

SHA-256 for the v0.10.0 download is `d788fa5a57e758d0c8783d1a577932ae11be699dee1a16f74c6f1b8bec7f7765`.

**Need two pieces of evidence from the same run?** With v0.10.0, use `--expect-all '["ready","total=3"]'` in place of `--expect`. A command that prints only `ready` fails even if it exits 0. The report identifies missing check #2. [CLI and GitHub Actions example](docs/github-actions.md#check-several-literals-in-one-run)

Choose one output check. Repeating `--expect`, `--expect-all` or `--min-node-passes` stops with exit 2 before execution or YAML generation.

To rebuild the bundle from a trusted Git clone with the release tag, choose an unused output filename and run `python examples/build-demo-bundle.py v0.10.0 readme-replay-local.pyz`.

## Run the demo

Clone the repository or download and extract the [source ZIP](https://github.com/jsksjosk199-lang/readme-replay/archive/refs/tags/v0.10.0.zip), then run this in the project directory.

```sh
python examples/demo.py
```

Use `python3` if that is your Python launcher. The demo creates a tiny local repository called Tally. The first commit rejects the documented `--format compact` flag. The second adds support. Both use the same quickstart, and the replay verifies that the second emits `total=3` and exits zero. The demo runs offline and cleans up its own files.

The [Bash Handbook arithmetic check](docs/field-test.md#an-unchanged-example-moved-to-new-lines) also shows one example passing at two commits even though its source lines moved.

## Run without an agent

```text
python skills/readme-replay/scripts/replay.py inspect --repo PROJECT --base OLD_REF --ref NEW_REF --line 60 --save-review replay-review.json
python skills/readme-replay/scripts/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT"
```

Replace the uppercase placeholders and use a line in the target fence. The baseline is matched by the same fence text and mode in the same document. If it changed or appears more than once, pass the reviewed baseline line with `--base-line`. For a single commit, omit `--base`. Use `--doc docs/start.md` for another document, or replace `--line` with `--heading "Quick start" --block 2` to select by heading. Review the commands in the JSON before running. The runner reloads the pinned commits and verifies both previews. Keep the review file local when it contains commands you want to keep private.

### Share the result in a PR

```text
python skills/readme-replay/scripts/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT" --format markdown --github-repo OWNER/REPO > replay-report.md
```

Use the GitHub repository that contains both commits, or omit `--github-repo` for plain source line numbers. The table includes both results and their exit codes. It omits the command text, raw output, and expected text. [See the report from the Bash Handbook run](docs/field-test.md#a-one-character-documentation-fix).

| JSON field | Interpretation |
| --- | --- |
| `same_fence` | Both fenced examples have the same mode and source text. |
| `expected_stdout_matched` | Whether stdout met the selected literal or Node check. Null for exit-only runs. |
| `node_tests` | Counts from the final Node summary, or null if invalid. Only present with `--min-node-passes`. |
| `failure_line` | Source line for a shell error when the shell supplies one. |
| `status` | `pass`, `nonzero_exit`, `missing_expected_stdout`, `timeout`, `invalid_node_summary`, or `node_check_failed`. |

The CLI exits 0 when the target passes, 1 when the target fails its check, and 2 when a runner or input error prevents replay. The JSON records the baseline outcome and each shell exit code separately. Run reports include output byte counts and, for literal checks, an expectation digest. Raw command output stays out of the report.

## Scope

- Select a single standalone fence by source line or by its position under a unique ATX heading. Supported script labels are `bash`, `sh`, `shell`, `powershell` and `pwsh`. On Windows the demo prefers native PowerShell when installed.
- In `console` and `shell-session` fences, inspect lists each `$ ` prompt and its line number. The runner executes the reviewed commands in Bash. Documented output rows provide context and the runner checks actual stdout. Put multiline commands in a Bash fence.
- Bash uses `errexit` and `pipefail`. PowerShell treats ordinary errors and nonzero native exits as terminating.
- Each run starts at the repository root in a fresh local checkout with a temporary home directory and the host's tools. The host files and network remain accessible. Review the fence and the project before running it.
- Use self-contained, finite examples. Cloud credentials, background services, privileged setup and full platform coverage require separate verification.

## Acknowledgements

Thanks to [@mithra916](https://github.com/mithra916) for independently verifying Readme Replay in an interactive Codex CLI session on Ubuntu 24.04 (WSL2) and [sharing the test results](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220).

## License

[MIT](LICENSE)
