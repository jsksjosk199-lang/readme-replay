# Field check on Bash Handbook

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
