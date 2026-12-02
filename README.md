# Readme Replay

**Does your README work from a clean checkout?**

Readme Replay runs a quickstart fence from each of two Git commits. It reports the source lines, actual exit codes, and whether both runs printed the success text you expected.

[English](#try-it) · [简体中文](README.zh-CN.md) · [Sample report](examples/sample-report.json)

![Readme Replay demo. The same quickstart exits 2 on the old commit and passes on the fixed commit with expected output total=3.](docs/replay-result.png)

## Try it

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

Open a Git repository in an agent that supports Agent Skills and ask:

> Use readme-replay to check the “Quick start” in README.md at the last release tag and HEAD. Expect stdout to contain `total=3`. Report whether the example itself changed and where the failing revision stopped.

Use the expected text from **your** example. The skill runs reviewed Bash or PowerShell fences from trusted local projects. It needs Git 2.31+, Python 3.10+, and Bash or PowerShell 7.4+. On Windows use Git Bash for Bash fences.

## Run the demo

In a clone of this repository, run:

```sh
python examples/demo.py
```

Use `python3` if that is your Python launcher. The demo creates a tiny local repository called Tally. The first commit rejects the documented `--format compact` flag. The second adds support. Both use the same quickstart, and the replay verifies that the second emits `total=3` and exits zero. The demo creates and cleans up its own files and needs no network after cloning.

## Run without an agent

```text
python skills/readme-replay/scripts/replay.py inspect --repo PROJECT --base OLD_REF --ref NEW_REF --heading "Quick start"
python skills/readme-replay/scripts/replay.py run --repo PROJECT --base OLD_COMMIT --base-digest OLD_DIGEST --ref NEW_COMMIT --digest NEW_DIGEST --heading "Quick start" --expect "EXPECTED_TEXT"
```

Replace the uppercase placeholders. Review the inspected fences, then pass their full commit IDs and digests to `run`. For a single commit, omit both baseline options. For a different document or fence, add `--doc docs/start.md` or `--block 2` to both commands.

| Report field | Interpretation |
| --- | --- |
| `same_fence` | Both fenced examples have the same shell and command text. |
| `expected_stdout_matched` | Stdout contained the UTF-8 text passed to `--expect`. |
| `failure_line` | Source line for a shell error when the shell supplies one. |
| `status` | `pass`, `nonzero_exit`, `missing_expected_stdout`, or `timeout`. |

The CLI exits 0 when the target passes, 1 when the target fails its check, and 2 when a runner or input error prevents replay. The JSON records the baseline outcome and each shell exit code separately. Run reports include output byte counts and an expectation digest. Raw command output stays out of the report.

## Scope

- A single standalone shell fence under a unique Markdown heading. Supported fence labels are `bash`, `sh`, `shell`, `powershell` and `pwsh`. On Windows the demo prefers native PowerShell when installed.
- Bash uses `errexit` and `pipefail`. PowerShell treats ordinary errors and nonzero native exits as terminating.
- Each run starts at the repository root in a fresh local checkout with a temporary home directory and the host's tools. The host files and network remain accessible. Review the fence and the project before running it.
- Use self-contained, finite examples. Cloud credentials, background services, privileged setup and full platform coverage require separate verification.

## License

[MIT](LICENSE)
