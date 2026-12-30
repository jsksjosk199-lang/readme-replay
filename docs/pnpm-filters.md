# A passing test in the wrong pnpm package

[Switch packages in the browser](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=pnpm) · [中文演示](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=pnpm) · [本地复验](#本地复验)

The README promises a seat reservation test. A copied filter selects a clock
package instead. Both packages have a test, both commands exit 0, and both
Node summaries show one pass.

| Filter | pnpm exit | What ran | Output from the test |
| --- | ---: | --- | --- |
| `--filter @demo/seat` | 0 | Nothing matched | — |
| `--filter @demo/seat --fail-if-no-match` | 1 | Nothing matched | — |
| `--filter @demo/clock --fail-if-no-match` | 0 | One clock test | `time format confirmed` |
| `--filter @demo/seats --fail-if-no-match` | 0 | One reservation test | `reservation total confirmed` |

### Choose what to check

1. Start with [pnpm's `--fail-if-no-match`](https://pnpm.io/filtering#--fail-if-no-match)
   to catch an empty selection. In this example, `seat` is missing the final `s`.
2. To check a minimum number of passing Node tests, use Readme Replay with
   `--min-node-passes 1`. Both real packages pass this check.
3. To distinguish the two packages here, use Readme Replay with
   `--expect "reservation total confirmed"` instead. Only the reservation
   test prints that text, after its assertion. The wrong package now reports
   `missing_expected_stdout` even though it exits 0.

These are separate checks. A literal can match anywhere in stdout, including
a command echoed by a package manager. Choose an output unique to the tested
behavior. If you need to enforce the identities of all selected tests,
check them in the native test suite.

## Reproduce locally

Read [the example script](../examples/pnpm_filter.py) and use a trusted
checkout of this repo with Python 3.10+, Git, Bash, Node 24 and pnpm on
`PATH`. It runs a temporary Git repository with two dependency-free packages.
The four commits differ only in their README command. It does not install
anything or run commands from your project.

```sh
python examples/pnpm_filter.py skills/readme-replay/scripts/replay.py
```

You can also pass the path to the [v0.11.0 CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.11.0)
as the script's argument. The script compares the inspected commands with a
fixed list before replaying them. It prints four comparisons and returns 0
when the observed outcomes, including the intentional failures, match the table.
The `output` comparison goes from the wrong package to the right one.
`regression` tests the reverse direction.

Recorded with Codex, Node 24.24.0 and Readme Replay v0.11.0 on Ubuntu under
WSL with pnpm 9.15.9, 10.28.0 and 12.31.0. Windows with Git Bash and
pnpm 10.28.0 gave the same results. The [browser example](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=pnpm)
uses the saved pnpm 12.31.0 output and runs no commands.

## 本地复验

文档说要测座位预订。把 `@demo/seats` 少写一个 `s`，没有包匹配。
pnpm 自带的 `--fail-if-no-match` 会让命令失败。要是复制成了另一个存在的包
`@demo/clock`，两个包各有一项测试，都能通过。

[切换两个包](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=pnpm)，
观察测试自己打印的那行文字。座位测试只在断言通过后打印
`reservation total confirmed`。Readme Replay 用 `--expect` 核对这行输出，
就能发现文档选错了包。这个例子特意避免在包脚本的命令行中写出预期文字，
以免仅凭命令回显就通过。

先查看[演示脚本](../examples/pnpm_filter.py)，确认本机有 Python 3.10 以上版本、
Git、Bash、Node 24 和 pnpm。在本仓库的可信源码目录中运行上面的命令。
脚本会在临时目录中生成两个包和四个 Git 提交，不需要安装业务依赖。
最后退出码为 0 表示四组对照都符合预期，其中包括刻意构造的失败用例。
