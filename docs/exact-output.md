# When a successful command prints the wrong word

A quickstart is supposed to print `ready`. A broken version prints `already` instead.
Both commands exit 0. A substring check sees the five letters in both outputs.
An exact line check accepts only the intended status.

[Try the comparison](https://jsksjosk199-lang.github.io/readme-replay/try/) · [中文](#中文) · [Review a command](../README.md#run-without-an-agent)

**Preview only.** The v0.12.0 download keeps its existing substring behavior.
Use the source on this branch for `--expect-line` and `demo --case exact`.

## Run the built-in example

From a source checkout with Python 3.10+ and Git 2.31+:

```sh
python examples/demo.py --case exact
```

The demo creates two commits in a temporary local repository. The README
contains the same two lines of Python at both revisions. The helper it imports
changes one word. The demo checks that both processes exited 0 and that only
the corrected output passed. It needs no package installation, account or
network. It leaves the current repository alone.

## A complete status line

Here is a second example for a Bash or Git Bash user. Its first line
includes the requested word. Its second line matches exactly.

```sh
printf 'already\nready\ncount=30\n'
```

### Inspect before running

From this checkout, choose a new review filename. The inspection reads committed
files. The review includes the command, commit and line numbers.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo . --doc docs/exact-output.md --heading "A complete status line" --save-review status.json
```

Read `status.json` and verify the selected code and repository. A replay runs
real commands with access to your machine and network. Continue only with a
trusted project and dependencies.

```sh
python skills/readme-replay/scripts/replay.py run --repo . --review status.json --expect-line ready
```

Look for `pass` and `matched_stdout_line` equal to 2. Change the expectation to
`--expect-line count=3`. The example still exits 0, but the check fails with
`missing_expected_stdout` and Replay exits 1. The third line contains `count=30`.

## Choose a check

| What the guide promises | Check |
| --- | --- |
| A fragment such as a stable part of a URL | `--expect TEXT` |
| One complete status line | `--expect-line TEXT` |
| Two or more distinct fragments anywhere in one output | `--expect-all JSON` |
| A single Node 24 summary with at least one passing test | `--min-node-passes 1` |
| Reviewed Python prompts and their expected responses | `--min-doctests N` |

Use one check at a time. A full line is matched as UTF-8 with exact case and
spacing. LF and CRLF are line endings. The last line can end at EOF.
A lone CR, leading spaces, trailing spaces and terminal colors remain part of
the content. Use one nonblank line up to 16 KiB, without CR, LF or NUL.
The report contains the first matching output line number and a digest.
The source line numbers in `lines` refer to the Markdown document.

A matching line can belong to an earlier retry. When the final attempt
matters, [check the final record](retries.md). A nonzero exit still fails even
if the program wrote the expected line first.

## Use in CI

For a reviewed, single-target shell example on a trusted branch:

```sh
python skills/readme-replay/scripts/replay.py workflow --repo . --review status.json --expect-line ready --branch main
```

Review the proposed YAML before adopting it. The generator pins an
[Action revision with exact matching](https://github.com/jsksjosk199-lang/readme-replay/blob/f76524ddde608648fc975eff4c1a0419afb10cdb/action.yml).
It prints the public expectation in the workflow. Keep private values out.
The generated job uses read-only permissions and runs on pushes to the chosen branch.
A future project change can still affect the command. [Details](github-actions.md)

## 中文

[免安装比较](https://jsksjosk199-lang.github.io/readme-replay/try/?lang=zh)里的 `already` 和 `ready` 都包含 `ready`。
如果文档要求单独一行恰好等于 `ready`，用 `--expect-line ready`。
上方的 `python examples/demo.py --case exact` 会在临时 Git 仓库实跑两个提交。
两次程序都返回 0，只有第二次通过整行检查。

检查自己的代码时，先用 `inspect --save-review` 生成新文件，审阅项目、依赖和实际命令。
确认可信后，才用 `run --review`。`matched_stdout_line` 表示第一次命中的输出行号，
`lines` 表示 Markdown 原文位置。大小写、空格和终端颜色都会影响匹配。
如果有多次重试，整行命中也不能说明最后一次成功。

[反馈一个虚构的例子](https://github.com/jsksjosk199-lang/readme-replay/issues/2)时，
只需给出预期的短句和实际判断。请勿提交原始日志、私有文件或凭据。
