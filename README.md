# Readme Replay

**Run a README example at two Git commits and check what it prints.**

[**Try it in your browser →**](https://jsksjosk199-lang.github.io/readme-replay/try/) · [Check your README](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=blank) · [Install v0.12.0](#try-it) · [简体中文](README.zh-CN.md)

The guide promises `ready`. The command prints `already` and exits 0. Even a search for `ready` passes. Change the sample output below and compare the checks.

[![The output already contains ready. Only the full-line check catches the extra letters.](docs/try/preview-en.png)](https://jsksjosk199-lang.github.io/readme-replay/try/)

The browser compares text locally without running commands or uploading files. **Stable v0.12.0** supports substring checks. Whole-line matching is available in the browser and the [source preview](https://github.com/jsksjosk199-lang/readme-replay/blob/71c24dd38a282facfeb5679249f4116133a48381/docs/exact-output.md).

## What an exit code missed

In [Bash Handbook](docs/field-test.md#a-one-character-documentation-fix), `echo now` printed the word `now`. Changing it to `echo $now` printed the time. Both exited 0. Checking for a colon in the output caught the old version.

| What do you want to check? | Start here |
| --- | --- |
| Can Replay find my command? | [Open Markdown](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=blank) or [get the offline inspector](https://jsksjosk199-lang.github.io/readme-replay/inspect/readme-replay-browser.zip) |
| What if every run exits 0? | [Try a report that misses both checks](https://jsksjosk199-lang.github.io/readme-replay/?case=links&report=both#try-output) |
| Did any Node tests actually run? | [Try a zero-test report](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=empty) |
| Do the translated steps agree? | [Compare Stashpad’s second step before and after the fix](https://jsksjosk199-lang.github.io/readme-replay/#translations) |
| How can I repeat this before a release? | [Review a trusted-branch GitHub Actions check](docs/github-actions.md) |

<details>
<summary>More examples with highlighted lines, duplicate blocks and retries</summary>

[![A shell example with a highlighting marker is skipped. A plain sh example is selectable.](docs/inspect/preview-en.png)](https://jsksjosk199-lang.github.io/readme-replay/inspect/)

In this sample, the first selectable command is on line 8. [Try removing `{1}`](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=labels) to include line 4, or [see why two old matches need review](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=duplicates). [Selection rules](docs/inspect-guide.md)

[Check output locally](https://jsksjosk199-lang.github.io/readme-replay/#try-output) · [Compare retries](https://jsksjosk199-lang.github.io/readme-replay/?case=attempts#try-output) · [Spot an empty Node test run](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=empty) · [Offline demo](#single-file-demo)

</details>

[Share a result or a blocker](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml). An invented example is enough. If this helped you catch a mistake, a star helps other maintainers find it.

The CLI runs a reviewed example from a trusted repository. Review the commands, project and dependencies first. The runner has access to the host and network. [MIT license](LICENSE).

## Try it

**Run locally.** [Download v0.12.0](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz) and run `python readme-replay.pyz demo` in the download folder. The demo is working if the old commit exits 2 and the fixed commit exits 0. It needs Python 3.10+, Git 2.31+ and Bash or PowerShell 7.4+. [See the output](#single-file-demo).

[Watch the 17-second replay](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-en.mp4) · [Public CI results](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions setup](docs/github-actions.md)

**Install the agent skill.** If you use an agent, choose one of the two installation commands below.

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

GitHub CLI 2.90+ also supports installing a pinned release into the current Codex project.

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.12.0 --agent codex --scope project
```

Open a Git repository in an agent that supports Agent Skills and try this prompt.

> Use readme-replay to find one self-contained Bash or PowerShell example in this README. Show the exact command, source lines, and candidate success output first. Wait for my approval before running anything. Then compare HEAD with the last release tag and report the result at each revision.

You can also give the agent a GitHub permalink to a specific example and the output you expect. The skill runs reviewed Bash and PowerShell fences from trusted local projects. Bash also handles terminal transcripts with `$ ` prompts. On Windows use Git Bash for Bash fences and transcripts.

Using GitHub Copilot CLI, Codex or Claude Code? [Load the skill and check your copy](docs/plugins.md). The install check catches a wrong total even when both commands exit 0.

## Use it in a real project, not just a demo

**Independent test.** A tester installed the plugin in Codex CLI on Ubuntu 24.04 (WSL2) and replayed a Bash Handbook example at two commits. Both runs printed the expected `9`. [Test report](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220) · [Firsthand walkthrough on Medium](https://medium.com/@loga2480.g/exploring-readme-replay-through-interactive-testing-a8b5b8f0a87d)

**Did the right three tests pass?** [Compare two runs](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=pilot). Both have three passes. The [NEXUS verifier](https://github.com/zorsimovic/nexusagent-sdk/blob/9a571fc2a902c142bd3f97b3a5d5fd572dc39843/examples/stock-watch/PILOT.md#L19-L29) caught the one missing a required case. The [maintainer reported 17 local checks](https://github.com/zorsimovic/nexusagent-sdk/pull/8) using the proposed commands, the pinned Replay digest and its summary parser. [Our hosted run](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/52868858780) shows the two checks together. The [SDK workflow](https://github.com/zorsimovic/nexusagent-sdk/pull/2) is still a draft.

**A failing Python quickstart.** In our [tulip comparison](docs/python-examples.md#the-same-example-before-and-after-a-fix), the first run stopped at README line 115. The proposed fix printed a model explanation using synthetic data.

**Trying it yourself?** [Share a real example or feedback](https://github.com/jsksjosk199-lang/readme-replay/issues/2). [Contributing and local tests](CONTRIBUTING.md). The tool is free under [MIT](LICENSE).

**Want help setting it up?** [See a sample check](docs/quickstart-ci-pilot.md) or [discuss a paid setup for one README command](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml). The form is public. Use a public link or a synthetic example.

If you maintain a README, pick a short example that runs locally and has a known success message. After one reviewed successful run, the `workflow` command in v0.12.0 generates a proposed GitHub Actions check for future pushes to a trusted branch. No manual commit ID entry on each update; unexpected output fails the check and changed command text requires a fresh review.

> Use readme-replay to inspect one self-contained example in my README, and show the exact commands for review. After approval, test it against the expected output and generate a proposed recurring check for the trusted main branch. Do not add a workflow until I approve it.

[Step-by-step setup](docs/github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update) · [Real Table Delta check: a wrong CSV report was detected in a controlled local regression](docs/adoption-example.md) · [Share an actual use case or integration need](https://github.com/jsksjosk199-lang/readme-replay/issues/2)

**Does your README say `npm test`?** [`--min-node-passes 1`](docs/github-actions.md#require-passing-node-tests) catches a summary with zero passes. A name filter can still miss every test and report a file as one pass. [Compare two runs that both say “1 passed”](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=filter).

**Which package ran?** [Switch between two pnpm filters](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=pnpm). Each found a package and reported one passing test. Only one tested seat reservations. [Reproduce locally](docs/pnpm-filters.md).

In a [local trial on gated-mcp](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7658764973), the repository owner's AI assistant reported that `npm test` passed 47 tests and exited 0 three times. Readme Replay passed the checks with minimums of 1 and 47. When the assistant deliberately raised the minimum to 48, Replay returned `node_check_failed` and exited 1.

The generator prints YAML for review. You decide whether to install the workflow. Review all project changes and dependencies before running commands. Replay runs without a sandbox.

## Catch outdated commands and flags without running examples

**Do two translations install the same thing?** Changing one word from `--scope project` to `--scope user` changes where a skill is installed. Compare the committed English and Chinese READMEs from this checkout with Git and Python 3.10+.

```sh
python examples/compare_readmes.py --command gh
```

This compares arguments and counts. Did a translation put confirmation before preview? [Try the three-step example in your browser](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=steps) or [check committed files in order](docs/compare-readmes.md#compare-steps-in-order) with `--steps`. Both checks locate differences without printing argument values.

Maintaining a CLI with many README and website examples? The `audit` command
extracts direct CLI argument lists from selected Markdown
documents at a pinned Git revision. Connect your **actual CLI parser** to fail
CI on rejected commands or flags, including documentation-only changes. No
documented command is executed.

For unprompted shell examples that wrap options onto indented lines, use
`audit --command curl --join-options --inventory-only`. The report includes
the full line range. It also flags an unquoted `&` that would split a URL.

[Find commands after environment assignments](docs/command-audit.md#find-command-lines-without-printing-arguments) with `locations` in v0.12.0. The report lists paths and line numbers without printing arguments or assignment values.

Try `python examples/check_cli_docs.py` from a source checkout. It checks three guides with the real parser and reports any rejected line. [See the 15-command example](docs/command-audit.md#try-the-real-parser-in-one-command).

[Parser-only setup and adapter contract](docs/command-audit.md) ·
[whyshelf #293: 26 calls accepted by the actual Rust parser, with failing controls](examples/whyshelf-293/README.md)

Use the inventory to see which arguments the scanner found. A parser checks whether the CLI accepts those arguments. Use `run` to check actual output.

## Preview: test standalone Python examples

For a Python library whose README contains a runnable `python` or `py` fence,
the v0.12.0 CLI offers `--python-example`. Review one example and run it
in a fresh checkout. An installed copy can hide a missing source file.
[Check where the import comes from](docs/python-examples.md#which-copy-did-python-find).
Require a literal stdout substring or use `--exit-only` for a silent example.

**Seeing a closing fence in your doctest failure?** [Check two `>>>` prompts in one session](docs/python-prompts.md). Use `--min-doctests 2` to catch a missing prompt or incorrect result.

[Python example setup](docs/python-examples.md) ·
[Public labalias #6 requirement and proposed CI integration](examples/labalias-6/README.md).
The latter is a maintainer-side proposal, not a claimed external adoption.
This experimental mode works in the v0.12.0 single-file CLI and the source CLI.
The Action and workflow generator still handle shell examples only.

## Single-file demo

![Readme Replay demo. The same quickstart exits 2 on the old commit and passes on the fixed commit with expected output total=3.](docs/replay-result.png)

Download [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz), then run this in the download folder. The offline demo uses the Python, Git and shell prerequisites above.

```sh
python readme-replay.pyz demo
```

Use `python3` if needed. The [v0.12.0 release](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.12.0) includes `inspect`, `run`, `workflow`, `audit` and `locations` in the same file. For command options, try `python readme-replay.pyz audit --help`.

SHA-256 for the v0.12.0 download is `e72a7428473416cb1bbb1a57e2d17323645cdae6474be82002d62110a3d0b39f`.

**Need two pieces of evidence from the same run?** With v0.12.0, use `--expect-all '["ready","total=3"]'` in place of `--expect`. A command that prints only `ready` fails even if it exits 0. The report identifies missing check #2. [CLI and GitHub Actions example](docs/github-actions.md#check-several-literals-in-one-run)

[Compare four link reports](https://jsksjosk199-lang.github.io/readme-replay/?case=links#try-output). All four commands exited 0. Only one report passed both checks. [Restore the guide and keep the broken link](https://jsksjosk199-lang.github.io/readme-replay/?case=links&report=both#try-output) to see both failures. [See the four cases in Starter’s test](https://github.com/DioExodus99/codex-oss-starter/blob/e68bce716c635698994bc65468dae89a8faa60ce/test_bundle.py#L171-L199).

Choose one output check. Repeating `--expect`, `--expect-all` or `--min-node-passes` stops with exit 2 before execution or YAML generation.

To rebuild the bundle from a trusted Git clone with the release tag, choose an unused output filename and run `python examples/build-demo-bundle.py v0.12.0 readme-replay-local.pyz`.

## Run the demo

Clone the repository or download and extract the [source ZIP](https://github.com/jsksjosk199-lang/readme-replay/archive/refs/tags/v0.12.0.zip), then run this in the project directory.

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

**What does a saved review pin?** The commit and selected commands. Supply the expected text when you run it. `--expect 0.3.4` also matches `0.3.40`. For an exact version, parse the field and compare it for equality. [See the same review with three different checks](docs/github-actions.md#one-saved-review-three-expectations).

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

Thanks to the RepoReady maintainer for testing an inline command and [checking the fix](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-8194658274). Their AI-assisted browser test prompted the [before and after example](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=inline).

## License

[MIT](LICENSE)
