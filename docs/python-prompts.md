# Check a Python transcript in Markdown

A reader sees two prompts and a result. Python's file-based doctest can treat
the closing Markdown fence as part of that result. Readme Replay selects the
inside of a single fence first, then checks the prompts together.

Use Python 3.10+, Git 2.31+ and the source script or the
[v0.11.0 CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.11.0/readme-replay.pyz).

[中文试跑](#中文试跑) · [Where this came up](#a-real-readme)

## Two prompts

```python
>>> from collections import Counter
>>> Counter("banana")["a"]
3
```

## Try it locally

From the root of the Readme Replay checkout, inspect the committed example.
Choose a new review filename for each inspection. For the single-file CLI,
replace `skills/readme-replay/scripts/replay.py` with the path to `readme-replay.pyz`.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo . --doc docs/python-prompts.md --heading "Two prompts" --python-example --save-review prompts.json
```

Read the two prompts, the commit and the source lines. The next step executes
Python in a fresh checkout. Project code can access your files and network.
Run it only if you trust the project, its dependencies and the example.

```sh
python skills/readme-replay/scripts/replay.py run --repo . --review prompts.json --min-doctests 2
```

Look for `"status": "pass"`, two attempts, zero failures and zero skips.
Run the same reviewed example with `--min-doctests 3` to see
`too_few_doctests`. Both prompts succeed, but only two ran. Replay exits 1.

## Use your own README

Use a trusted local Git checkout as `--repo`. Replace the heading and document
options above with `--line 31` for a prompt on line 31 of your README.
Include `--base OLD_REF` during inspection to compare two commits. If the
example changed, add `--base-line` with its old line number. Inspect both
versions before running the saved review.

- Use a `python` or `py` fence containing only prompts and their expected
  results. The import counts as a prompt. A continuation line beginning with
  `...` belongs to the previous prompt. All prompts share one session per
  revision. A new revision starts fresh.
- `--min-doctests N` requires at least N attempts and zero failures. A
  `+SKIP` directive rejects the whole block before execution. Remove the
  directive only when the example can safely run. Replay enables Python's
  `DONT_ACCEPT_TRUE_FOR_1` so `True` cannot silently satisfy an expected `1`.
- An output mismatch or unexpected exception points to the first failing
  **prompt line**. A malformed transcript or an early exit without a complete
  result also fails. The report contains counts and source locations. It
  omits the raw output, traceback and expected values.
- `--format markdown` gives a comparison table. The target decides the CLI
  exit code. A failing baseline and a passing target therefore return 0.
- This check is for `run`. For an ordinary Python script, use
  [the script checks](python-examples.md). The workflow generator and
  GitHub Action currently accept shell examples only.

## A real README

In [banglachhanda #6](https://github.com/kishormorol/banglachhanda/issues/6),
a closing fence caused two apparent failures across five prompts. We checked
[the first two prompts](https://github.com/kishormorol/banglachhanda/blob/361deb1ed2dff12d62cbaa4f27f895a180ad3d63/README.md#L11-L19)
and [the other three](https://github.com/kishormorol/banglachhanda/blob/361deb1ed2dff12d62cbaa4f27f895a180ad3d63/README.md#L72-L78)
as separate sessions. All five passed. The [proposed pytest test](https://github.com/kishormorol/banglachhanda/pull/17)
uses only the Python standard library. These are our checks of a public
example. The project can keep its existing test command.

[Share a result or a blocker](https://github.com/jsksjosk199-lang/readme-replay/issues/2).
An invented transcript and the line number are enough. Leave out personal
data, access tokens, private filenames and internal code.

## 中文试跑

在 Readme Replay 的源码目录中，先运行上面的 `inspect` 命令，核对示例和提交。
只在信任项目、依赖和示例后运行 `run`。执行时可以访问本机文件和网络。

示例里的导入和统计共两条提示符，正确结果是 3。用 `--min-doctests 2` 可以通过。
改用 `--min-doctests 3`，同一份记录会因为只执行了两条而失败。
输出不一致时，报告指向出错的提示符所在行。含有 `+SKIP` 的示例会在执行前被拒绝。

v0.11.0 源码和单文件包均支持交互示例。使用单文件包时，把命令中的脚本路径换为该包的实际路径。
