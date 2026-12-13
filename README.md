# Readme Replay

**Catch broken README quickstarts before a release.**

Software changes. Its setup instructions can silently stop working—even when the command exits successfully. Readme Replay runs one reviewed Bash or PowerShell example from a trusted Git repository, compares its actual exit code and expected output at pinned commits, and produces evidence you can share in a pull request. For command/flag drift across Markdown files, the new parser-only audit checks arguments without running the documented commands. Use it with Codex, Claude Code, directly from the command line, or in a GitHub Actions check.

**Trying it yourself?** [Share a real example or feedback](https://github.com/jsksjosk199-lang/readme-replay/issues/2). The tool is free under [MIT](LICENSE).

**Want help setting it up?** [See a sample check](docs/quickstart-ci-pilot.md) or [discuss a paid setup for one README command](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml). The form is public. Use a public link or a synthetic example.

[简体中文](README.zh-CN.md) · [Watch the 17-second replay](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-en.mp4) · [Single-file demo](#single-file-demo) · [Public CI results](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions setup](docs/github-actions.md)

![Readme Replay demo. The same quickstart exits 2 on the old commit and passes on the fixed commit with expected output total=3.](docs/replay-result.png)

In Bash Handbook, both revisions exited 0. Readme Replay caught the bad output and verified the fix. [Compare two real cases](https://jsksjosk199-lang.github.io/readme-replay/#case-results) · [Reproduce the one-character fix](docs/field-test.md#a-one-character-documentation-fix)

**Independent test.** A tester installed the plugin in Codex CLI on Ubuntu 24.04 (WSL2) and replayed a Bash Handbook example at two commits. Both runs printed the expected `9`. [Test report](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220) · [Firsthand walkthrough on Medium](https://medium.com/@loga2480.g/exploring-readme-replay-through-interactive-testing-a8b5b8f0a87d)

## Try it

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

GitHub CLI 2.90+ also supports installing a pinned release into the current Codex project.

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.8.0 --agent codex --scope project
```

Open a Git repository in an agent that supports Agent Skills and try this prompt.

> Use readme-replay to check the example at `README.md:60` at HEAD and the last release tag. Expect stdout to contain `total=3`. Show the source lines and the outcome at each commit.

Use your own README line or paste its GitHub permalink. Replace `total=3` with the success text for that command. The skill runs reviewed Bash and PowerShell fences from trusted local projects. Bash also handles terminal transcripts with `$ ` prompts. It needs Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows use Git Bash for Bash fences and transcripts.

Use the [native plugin setup](docs/plugins.md) if you manage skills through the Codex or Claude Code plugin interface.

## Use it in a real project, not just a demo

If you maintain a README, pick a short example that runs locally and has a known success message. After one reviewed successful run, the new `workflow` command (current `main` source) generates a proposed GitHub Actions check for future pushes to a trusted branch. No manual commit ID entry on each update; unexpected output fails the check and changed command text requires a fresh review.

> Use readme-replay to inspect one self-contained example in my README, and show the exact commands for review. After approval, test it against the expected output and generate a proposed recurring check for the trusted main branch. Do not add a workflow until I approve it.

[Step-by-step setup](docs/github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update) · [Real Table Delta check: a wrong CSV report was detected in a controlled local regression](docs/adoption-example.md) · [Share an actual use case or integration need](https://github.com/jsksjosk199-lang/readme-replay/issues/2)

**Does your README say `npm test`?** Node can exit successfully with zero tests. Use [`--min-node-passes 1`](docs/github-actions.md#require-passing-node-tests) in the source CLI to catch empty runs while letting the suite grow. The generated workflow uses Node 24 and a pinned Action commit.

In a [local trial on gated-mcp](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7658764973), the repository owner's AI assistant reported that `npm test` passed 47 tests and exited 0 three times. Readme Replay passed the checks with minimums of 1 and 47. When the assistant deliberately raised the minimum to 48, Replay returned `node_check_failed` and exited 1.

The generator prints YAML for review; it does not install anything or run commands. Use only trusted project changes; execution is not sandboxed. The released v0.8.0 single-file download still supports `inspect` and `run`, not `workflow`.

## Catch outdated commands and flags without running examples

Maintaining a CLI with many README and website examples? The new `audit` mode
(current source) extracts direct CLI argument lists from selected Markdown
documents at a pinned Git revision. Connect your **actual CLI parser** to fail
CI on rejected commands or flags, including documentation-only changes. No
documented command is executed.

[Parser-only setup and adapter contract](docs/command-audit.md) ·
[Real whyshelf #293 requirement: 25 documented calls inventoried and a proposed native-parser integration](examples/whyshelf-293/README.md)

Inventory alone is not parser validation; runtime replay remains the way to
check output and side effects. Both new source features (`workflow` and `audit`)
are not in the previously published v0.8.0 single-file bundle.

## Preview: test standalone Python examples

For a Python library whose README contains a runnable `python` or `py` fence,
the current source has an opt-in `--python-example` mode. Review one example,
then execute it against the selected checkout's code. Require a literal stdout
substring or explicitly use `--exit-only` for a silent example. Existing shell
selection and output checks are unchanged.

[Python example setup](docs/python-examples.md) ·
[Public labalias #6 requirement and proposed CI integration](examples/labalias-6/README.md).
The latter is a maintainer-side proposal, not a claimed external adoption.
This experimental mode is for the source CLI, not the published v0.8.0 bundle
or the existing workflow generator/Action.

## Single-file demo

Download [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/latest/download/readme-replay.pyz), then run this in the download folder. The offline demo uses the Python, Git and shell prerequisites above.

```sh
python readme-replay.pyz demo
```

Use `python3` if needed. The same download accepts `inspect` and `run` for a trusted local project. See `python readme-replay.pyz inspect --help` for options. The [bundle builder](examples/build-demo-bundle.py) packages the source from the selected Git ref.

## Run the demo

Clone the repository or download and extract the [source ZIP](https://github.com/jsksjosk199-lang/readme-replay/archive/refs/tags/v0.8.0.zip), then run this in the project directory.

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
