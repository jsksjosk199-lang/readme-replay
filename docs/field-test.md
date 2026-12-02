# Field check on Bash Handbook

## A one-character documentation fix

Both revisions exited with code 0. The old example printed the literal word `now`, and the corrected example printed the current time. Readme Replay detected the difference by requiring a colon in stdout, a stable part of the time format in this example. The handbook's own patch adds the missing `$`. [Upstream patch](https://github.com/denysdovhan/bash-handbook/commit/e72abb55bc6ce219e43999416634b79af5cb91bf)

| Revision | README source | Exit | Replay result |
| --- | --- | ---: | --- |
| Base `062889c` | [Lines 297–301](https://github.com/denysdovhan/bash-handbook/blob/062889ca255970a2f6849c6e074f4a870c9aa1a7/README.md#L297-L301) | 0 | Missing expected stdout |
| Fixed `e72abb5` | [Lines 297–301](https://github.com/denysdovhan/bash-handbook/blob/e72abb55bc6ce219e43999416634b79af5cb91bf/README.md#L297-L301) | 0 | Passed |

This result is from Windows with Git Bash. The [recorded JSON](../examples/bash-handbook-fix.json) includes both commit IDs, fence digests, and the stdout check. To reproduce, clone [Bash Handbook](https://github.com/denysdovhan/bash-handbook) to `../bash-handbook`, then run the following from the Readme Replay checkout. Both GitHub permalinks point to line 301. The example changed, so give each revision its own line selector.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo ../bash-handbook --base 062889ca255970a2f6849c6e074f4a870c9aa1a7 --base-line 301 --ref e72abb55bc6ce219e43999416634b79af5cb91bf --line 301 --save-review handbook-fix.review.json
```

Review the two fences in the inspection file, then replay them against the same success condition.

```sh
python skills/readme-replay/scripts/replay.py run --repo ../bash-handbook --review handbook-fix.review.json --expect ":"
```

The same run with `--format markdown --github-repo denysdovhan/bash-handbook` produces the report below. Each link opens the example at its pinned commit.

### Markdown report

**Document** README.md

**Host** Windows with Python 3.12.10

The code block changed between commits.

| Revision | Source lines | Result | Exit | Stdout matched | Failure line |
| --- | --- | --- | ---: | --- | ---: |
| Baseline `062889ca255970a2f6849c6e074f4a870c9aa1a7` | [297-301](https://github.com/denysdovhan/bash-handbook/blob/062889ca255970a2f6849c6e074f4a870c9aa1a7/README.md#L297-L301) | Expected output missing | 0 | No | n/a |
| Target `e72abb55bc6ce219e43999416634b79af5cb91bf` | [297-301](https://github.com/denysdovhan/bash-handbook/blob/e72abb55bc6ce219e43999416634b79af5cb91bf/README.md#L297-L301) | Pass | 0 | Yes | n/a |

## An unchanged example moved to new lines

The same arithmetic example passed on two commits of Bash Handbook. The documentation around it moved, and the report tracked the source line numbers independently. The check ran on Windows with Git Bash and required stdout to contain `9`.

| Revision | README source | Exit | Stdout check |
| --- | --- | ---: | --- |
| Base `c3741a8` | [Lines 310–311](https://github.com/denysdovhan/bash-handbook/blob/c3741a8775c0c65403cb7ab3dc3297bb8337c6a6/README.md#L310-L311) | 0 | Matched |
| Target `662be28` | [Lines 313–314](https://github.com/denysdovhan/bash-handbook/blob/662be2812b342f1f96581e444a3ab5b9df286963/README.md#L313-L314) | 0 | Matched |

To reproduce from your Readme Replay checkout, clone [Bash Handbook](https://github.com/denysdovhan/bash-handbook) to `../bash-handbook`. The baseline fence is identical and occurs once, so the target line is enough to locate both versions.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo ../bash-handbook --base c3741a8775c0c65403cb7ab3dc3297bb8337c6a6 --ref 662be2812b342f1f96581e444a3ab5b9df286963 --line 313 --save-review handbook-arithmetic.review.json
```

Review both commands, then replay from the inspection file.

```sh
python skills/readme-replay/scripts/replay.py run --repo ../bash-handbook --review handbook-arithmetic.review.json --expect "9"
```

Use your local Python launcher. On Windows, add `--bash` with the path to Git Bash if the runner cannot locate it. The report covers this one example.
