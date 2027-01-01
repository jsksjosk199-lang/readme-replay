# Check documented CLI arguments without executing examples

Use `audit` when the main risk is a renamed command or option in a README or
documentation website. It finds direct invocations of a named CLI in committed
Markdown shell fences, turns them into argument arrays, and hands those arrays
to a maintainer-selected parser. This complements `run`, which executes one
reviewed example to verify actual behavior and expected output.

The [v0.12.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz) includes `audit`.
To use it with the commands below, replace `skills/readme-replay/scripts/replay.py`
with the path to `readme-replay.pyz`.

To compare the argument lists in two translations, use the separate [README comparison example](compare-readmes.md) in a source checkout.

## Try the real parser in one command

From a Readme Replay source checkout, run this with Python 3.10+ and Git.

```sh
python examples/check_cli_docs.py
```

The check reads committed examples in the [field test](field-test.md),
[GitHub Actions guide](github-actions.md) and [Python prompts](python-prompts.md).
It sends the arguments to the same `argparse` parser as `inspect`, `run` and
`workflow`. It leaves the commands unexecuted. Here is a run against
[7dc0a8c](https://github.com/jsksjosk199-lang/readme-replay/tree/7dc0a8ceab5fc93f7db442be5f3450a48d632569).

```text
docs/field-test.md  4/4 accepted
docs/github-actions.md  9/9 accepted
docs/python-prompts.md  2/2 accepted
7dc0a8ceab5f  15/15 accepted. No examples executed.
```

The preview branch also checks two transcript commands in the Python guide.
It accepts 17 commands across the same three files.

Change `--review` to `--review-file` on a test branch and commit that Markdown
edit. The check exits 1 and prints the path and line without echoing arguments.
Use `--ref` to select a different committed revision or repeat `--scan` to
choose different guides. An incomplete inventory or a selected file with no
matching Python command exits 2. An uncommitted edit has no effect.

To adapt the [example](../examples/check_cli_docs.py), replace the trusted
parser factory and the list of entry points. Keep the parser in a reviewed
checkout, separate from any docs under test. A parser can run custom types
and callbacks. Review those too. The example only accepts `python` followed
by one of the listed runner paths and a supported action. Help requests,
unrelated scripts and unexpected flags fail the check. It checks argument
syntax, not project files, runtime output or the rest of a shell pipeline.

**What a real check caught.** Three [brow examples](https://github.com/detrin/brow/pull/47)
gave distances and a page number as positional arguments. The project's
Typer parser expected `--pixels` and `--index`. We used Codex to check 206
calls with the wheel and the source tree. The patch proposes a project-native
test. Its 210 calls include the new setup command and three indented examples.

### 一条命令检查文档参数

在源码仓库根目录运行 `python examples/check_cli_docs.py`。它读取 Git 已提交的三份指南，
调用项目自己的参数解析器。上面的实测中，15 条命令都能解析。检查不会运行文档里的命令。
例如把 `--review` 写成 `--review-file` 并提交到测试分支，检查会显示文件和行号，
退出码为 1。如果指定的某份文档没有可检查的 Python 命令，或提取结果不完整，
退出码为 2。修改后尚未提交的内容不参与检查。

接入其他项目时，在[示例脚本](../examples/check_cli_docs.py)中换成自己核对过的
解析器和入口路径。只从可信代码加载解析器，先审查类型转换和回调。参数能被接受，
还需要另行验证实际运行结果。此示例需要源代码检出目录。

## Inventory committed examples

From your local Readme Replay checkout:

```sh
python skills/readme-replay/scripts/replay.py audit --repo /path/to/project --scan README.md --scan docs --command mycli --inventory-only
```

Use `--scan` once per literal Markdown path or directory. A directory
includes its tracked `.md`, `.markdown` and `.mdx` descendants; overlapping
paths are deduplicated. The optional `--ref` pins the scan to a Git commit or
tag (default: HEAD). Uncommitted changes are intentionally not scanned.
All selected files must exist in that commit.

The JSON contains the commit, document blob hashes, and one case per supported
direct invocation with a case ID, file, one-based source line and `argv`.
It is an inventory, **not** a passing CLI parser test:
`validation.status` is `not_run` until a parser checks the cases.

## Find command lines without printing arguments

The source CLI and the v0.12.0 download both include this mode. From a
Readme Replay checkout, try the following check against the two quickstarts.

```sh
python skills/readme-replay/scripts/replay.py locations --repo . --scan README.md --scan README.zh-CN.md --command npx --require-each
```

Choose a directory with `--scan recipes` to check a collection of guides in
another repository. The report groups line numbers by file. A line beginning
with `npx` goes in `direct_lines`. A line beginning with a simple assignment,
such as `MODE=demo npx`, goes in `prefixed_lines`. In the following example
the first command is on line 2 and the second is on line 3.

````text
```sh
npx demo help
MODE=demo npx demo run <file>
```
````

The report includes the requested program, Git IDs, file paths, line
numbers and counts. It omits command text, argument lists and the names
and values of the assignments. Review file paths before sharing a report.
The program need not be installed. No command runs.

Each line is considered on its own. Use top-level Bash, sh, shell or zsh
fences. Console and shell-session lines require a `$ ` prompt. Prefixes
can contain several `NAME=value` words separated by spaces or tabs. A
value can be empty, an unquoted word made of letters, digits or common path
characters, a single- or double-quoted literal, or a simple variable reference such as `$MODE` or `"${MODE}"`. The scan never reads
the value from your environment. It skips wrappers such as `env` and
`sudo`, command substitutions in the prefix, compound expansions and
commands later in a pipeline. It cannot distinguish every continuation
or here-document from a new line.

Use `--require-each` to flag any selected document with no matching line.
This catches a missing example even if another file repeats the command.
Without it, check `totals.matched_documents` against `totals.documents`.
Exit 2 indicates an empty result, an unclosed supported fence, a missing
required match or a scan error. Exit 0 means the location check passed.
A line with a placeholder or a typo in its arguments can still match.

The JSON uses `readme-replay/command-locations-v1` and always reports
`validation.status` as `not_run`. Use this mode by itself. To test arguments
for direct invocations, run a separate inventory or parser check.

### A check across 49 guides

In a [pinned copy of Claude Agent Recipes](https://github.com/aibarista/claude-agent-recipes/tree/fa4092fac30a49e78614d562334ba390fb14bbd8/recipes),
the [second run command in one guide](https://github.com/aibarista/claude-agent-recipes/blob/fa4092fac30a49e78614d562334ba390fb14bbd8/recipes/032-api-errors/README.md#L37-L38)
made the number of commands different from the number of files. We used Codex to cross-check all 99 file and line pairs against a separate
scan of the recipe paths at this revision.

| Program | Direct lines | Prefixed lines | Files with a match |
| --- | ---: | ---: | ---: |
| `npx` | 1 | 49 | 49 / 49 |
| `pnpm` | 49 | 0 | 49 / 49 |

This was a local documentation check. We ran no recipes or model calls.
The argument inventory continues to select direct invocations only.

### 仅看命令位置

v0.12.0 源码与单文件包均支持这个模式。使用单文件包时，请将脚本路径换成下载文件的实际路径。
把 `--repo .` 换成项目路径，用 `--scan recipes` 选择目录。`direct_lines` 记录以程序名开头的行，
`prefixed_lines` 记录前面有简单环境变量赋值的行。`--require-each` 要求每份选中的文档
至少匹配一行。即使一份文档重复了两次，另一份漏写也能发现。

报告会显示程序名、Git 标识、文件路径和位置，分享前请先检查路径。
工具不会执行命令，也不把环境变量赋值或命令参数写进位置报告。
行号匹配只能说明找到了程序名，参数是否有效还需要单独检查。

## Audit options split across lines

Use `--join-options` for unprompted Bash, sh, zsh or shell examples like this one.

```bash
curl 'https://example.invalid/items?sort=date&limit=5' \
  -H 'Accept: application/json' \
  --max-time 5
```

To inspect a trusted project's committed README without sending the request, run

```sh
python skills/readme-replay/scripts/replay.py audit --repo /path/to/project --command curl --join-options --inventory-only
```

The inventory keeps the complete URL as one argument. It reports the first `line`
and adds `end_line` for a joined command. Quote URLs containing `&` so the shell
passes all query parameters to the same command. The scanner flags an unquoted
`&` in a direct URL even without `--join-options`.

By default, a trailing continuation backslash still blocks the audit. With this
option, it must be unquoted, separated from the previous argument by whitespace
and immediately followed by a newline. The next line in the same fence must
start with indentation and a short or long option such as `-H` or `--data`.
Prompts, split words, multiline quoted strings and blank continuations are
unsupported. Dynamic tokens still require explicit replacements. No HTTP request
or parser validation occurs in inventory-only mode.

## Check with the actual CLI parser

Use either:

- `--validator /absolute/path/to/trusted-parser-adapter`, plus repeated
  `--validator-arg` values if needed. The adapter receives the JSON inventory
  on stdin and returns the JSON response described below. It must invoke only
  the real argument parser, not CLI dispatch.
- `--inventory-only` inside the CLI's existing tests, followed by a test that
  parses all returned argument arrays and fails on any rejection.

The second approach is useful in Rust projects where the parser is private to
the application binary. In our local [whyshelf #293 trial](../examples/whyshelf-293/README.md),
the project's own `args::parse` accepted all 26 documented calls. The test then
rejected an unknown flag on README line 24 and a removed command on a site page.
The proposed patch also puts README-only changes through the existing check.
Upstream adoption has not been confirmed.

### Use a Python virtual environment

In v0.12.0, `--validator` keeps the Python interpreter you selected,
including a virtual environment whose Python is a symlink. Pass the **absolute**
path to your reviewed adapter script. The adapter starts in a temporary directory.

```sh
python skills/readme-replay/scripts/replay.py audit --repo . --command mycli --validator .venv/bin/python --validator-arg "$PWD/parser_adapter.py"
```

On Windows, use `.venv\Scripts\python.exe` and the full path to your adapter.
The v0.11.0 download can follow a symlink to the base interpreter and miss
packages installed in the virtual environment. With that release on Linux
or macOS, pass the interpreter as an argument to `/usr/bin/env` instead.

```sh
python readme-replay.pyz audit --repo . --command mycli --validator /usr/bin/env --validator-arg "$PWD/.venv/bin/python" --validator-arg "$PWD/parser_adapter.py"
```

Replace `mycli` and `parser_adapter.py` with your own CLI name and trusted
adapter. Both examples read committed commands in the root README.

**中文**　v0.12.0 会保留所选虚拟环境的解释器路径。适配脚本在临时目录中
运行，请给它传绝对路径。Linux 和 macOS 用户如果还在用 v0.11.0 下载版，
可以用上面的第二条命令，让 `/usr/bin/env` 启动虚拟环境里的 Python。

### Adapter contract

The scanner sends one UTF-8 JSON object (schema
`readme-replay/command-inventory-v1`). The trusted adapter reads
`cases[].argv` and uses the same parser as the CLI. Its stdout must contain
exactly one UTF-8 JSON object:

```json
{
  "schema": "readme-replay/parser-results-v1",
  "results": [
    {"id": 1, "accepted": true},
    {"id": 2, "accepted": false, "message": "unrecognized option"}
  ]
}
```

Return exactly one result for every input case ID, even if it is rejected.
Only parser errors are rejections. Treat help/version as accepted if the
actual CLI considers them successful exits. Keep unrelated output off stdout.
Exit zero when the adapter successfully reports all verdicts (including
rejections); a nonzero adapter exit, timeout, malformed output, or missing
verdict is an audit error rather than a parser pass.

For Python CLIs, import the actual parser from a trusted module and call
`parse_args(argv[1:])` without calling the application. See the
[regression test using argparse](../tests/test_audit.py). Do not compare against
a copied list of options: it can become stale for the same reason the docs do.

| Exit | Meaning |
| --- | --- |
| 0 | Location criteria met, a complete direct-command inventory, or all parser cases accepted, depending on the selected mode. |
| 1 | The parser rejected at least one case. |
| 2 | No locations met the requested criteria, a scan found a diagnostic, the input was invalid or a check failed to run. |

Use the reported path/line and per-case verdict to find invalid commands.
CI must run the check for both code changes and changes in the selected
documentation, otherwise a documentation-only PR can bypass validation.

## What is and is not checked

The following rules describe argument inventories and parser checks. The locations command above reports positions separately.

- Supported scope: direct lines starting with the named executable inside
  ordinary top-level Bash, sh, shell, zsh, console or shell-session fences.
  Console/transcript examples must use a `$ ` prompt. Blank lines, comments,
  other programs, and non-shell fences are not checked. This is not a
  general Markdown or shell parser: nested fences, environment prefixes,
  wrappers such as `sudo`, commands on subsequent pipeline stages,
  embedded commands and multiline shell programs are outside its scope.
- The scanner handles literal shell words, single/double quotes, escaped
  characters and inline comments. It extracts the first named command before
  a pipeline and marks the tail as not validated. Unsupported syntax encountered
  in matching lines (such as chaining, redirections or multiline quotes),
  unclosed shell fences, and empty inventories fail visibly.
- A dynamic token that the shell would evaluate requires explicit, exact
  `--replace-token RAW_TOKEN LITERAL_ARG` arguments, e.g. in a POSIX shell
  `--replace-token '"$(git merge-base origin/main HEAD)"' HEAD`.
  Only the representative literal reaches the parser; the expansion is never
  evaluated. An unused substitution also blocks the audit until reviewed.
- Neither a successful inventory nor parser acceptance proves that the
  program, its files, dependencies, pipes, network or output work at runtime.
  Use an independently reviewed runtime replay when that is the question.
- The scanner only reads committed ordinary Markdown Git blobs. No documented
  command or expansion runs; no checkout or shell execution of those examples
  is needed. A chosen validator is additional trusted code: it is run with
  argv, not a shell, in a temporary working directory/home and with a reduced
  environment, **not** a security sandbox. Review the adapter, parser and their
  dependencies. For PR CI, use a trusted check with minimal permissions and
  no secrets; do not execute an unreviewed adapter or parser.

The standalone scanner at
[`skills/readme-replay/scripts/audit.py`](../skills/readme-replay/scripts/audit.py)
requires only Git and Python 3.10+. It can also be vendored into a project under
the repository's [MIT license](../LICENSE).
