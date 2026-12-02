# Field check on Bash Handbook

## A one-character documentation fix

Both revisions exited with code 0. The old example printed the literal word `now`, and the corrected example printed the current time. Readme Replay detected the difference by requiring a colon in stdout, a stable part of the time format in this example. The handbook's own patch adds the missing `$`. [Upstream patch](https://github.com/denysdovhan/bash-handbook/commit/e72abb55bc6ce219e43999416634b79af5cb91bf)

| Revision | README source | Exit | Replay result |
| --- | --- | ---: | --- |
| Base `062889c` | [Lines 297–301](https://github.com/denysdovhan/bash-handbook/blob/062889ca255970a2f6849c6e074f4a870c9aa1a7/README.md#L297-L301) | 0 | Missing expected stdout |
| Fixed `e72abb5` | [Lines 297–301](https://github.com/denysdovhan/bash-handbook/blob/e72abb55bc6ce219e43999416634b79af5cb91bf/README.md#L297-L301) | 0 | Passed |

This result is from Windows with Git Bash. The [recorded JSON](../examples/bash-handbook-fix.json) includes both commit IDs, fence digests, and the stdout check. To reproduce, clone [Bash Handbook](https://github.com/denysdovhan/bash-handbook) to `../bash-handbook`, then run the following from the Readme Replay checkout.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo ../bash-handbook --heading "Command substitution" --base 062889ca255970a2f6849c6e074f4a870c9aa1a7 --ref e72abb55bc6ce219e43999416634b79af5cb91bf
```

After reviewing the two fences, replay them with the recorded digests.

```sh
python skills/readme-replay/scripts/replay.py run --repo ../bash-handbook --heading "Command substitution" --base 062889ca255970a2f6849c6e074f4a870c9aa1a7 --ref e72abb55bc6ce219e43999416634b79af5cb91bf --base-digest 40ddfd71051491f413ba48d0ec60028da54af47be06dddbd803ca69a3ed6b13a --digest 2dad4aa17034e86adbc4da917e4234963b5665871569c096b548877ea8f3a7a5 --expect ":"
```

## An unchanged example moved to new lines

The same arithmetic example passed on two commits of Bash Handbook. The documentation around it moved, and the report tracked the source line numbers independently. The check ran on Windows with Git Bash and required stdout to contain `9`.

| Revision | README source | Exit | Stdout check |
| --- | --- | ---: | --- |
| Base `c3741a8` | [Lines 310–311](https://github.com/denysdovhan/bash-handbook/blob/c3741a8775c0c65403cb7ab3dc3297bb8337c6a6/README.md#L310-L311) | 0 | Matched |
| Target `662be28` | [Lines 313–314](https://github.com/denysdovhan/bash-handbook/blob/662be2812b342f1f96581e444a3ab5b9df286963/README.md#L313-L314) | 0 | Matched |

To reproduce from your Readme Replay checkout, clone [Bash Handbook](https://github.com/denysdovhan/bash-handbook) to `../bash-handbook`. Use the bundled script to inspect the two pinned examples.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo ../bash-handbook --heading "Arithmetic expansion" --base c3741a8775c0c65403cb7ab3dc3297bb8337c6a6 --ref 662be2812b342f1f96581e444a3ab5b9df286963
```

Review both commands. Then replay the inspected observations with both digests.

```sh
python skills/readme-replay/scripts/replay.py run --repo ../bash-handbook --heading "Arithmetic expansion" --base c3741a8775c0c65403cb7ab3dc3297bb8337c6a6 --ref 662be2812b342f1f96581e444a3ab5b9df286963 --base-digest 1e25b800c48089458b82292c19cb4d9aedd1db7be6ae7af6af700afdf08b38c8 --digest 1e25b800c48089458b82292c19cb4d9aedd1db7be6ae7af6af700afdf08b38c8 --expect "9"
```

Use your local Python launcher. On Windows, add `--bash` with the path to Git Bash if the runner cannot locate it. The report covers this one example.
