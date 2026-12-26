# Pick a README example before running it

[Open the local preview](https://jsksjosk199-lang.github.io/readme-replay/inspect/) · [中文说明](#中文说明) · [CLI instructions](../README.md#run-without-an-agent)

A documentation site can display a command that the CLI skips. In the [two-block example](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=labels), the first command is `npm test` on line 4. Its label is `bash {1}`. Readme Replay v0.10.0 looks for the entire language label, so the first shell block it can select starts with `sh` and contains `npm run docs` on line 8.

Try removing the highlighting marker in the sample. Both blocks now appear as selectable. The preview never edits your file.

## Three ways to use the preview

1. **Find the line.** Paste a Markdown file into Current or open it locally. Choose a block and select **Show lines**. Check that the selected command is the one you want. Inspecting by line avoids choosing a later block by accident.
2. **Compare revisions.** Open Earlier and paste the previous version. An [unchanged example that moved](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=moved) gets a link to its earlier lines. With [two possible matches](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=duplicates), inspect both before choosing `--base-line`. A missing match can mean an edit, a new example or a different runner.
3. **Share the scope.** Download a Markdown checklist. It contains line numbers, runner modes and selection outcomes. It leaves out filenames, labels and code. Review it before sharing. Nothing is submitted automatically.

## Inspect locally

The suggested command assumes the [v0.10.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.10.0) is in the repository root. It reads the **committed** README.md at HEAD. Unsaved and uncommitted changes in the browser or working tree can differ. For other files or commits, set `--doc`, `--ref` and, if needed, `--base`. The suggested `HEAD~1` is only appropriate for the first parent of HEAD.

The browser compares the runner and the entire block body using the CLI’s indentation and line rules. It treats `bash` and `sh` as the same runner. It recognizes `python` and `py` separately with [the Python option](python-examples.md). For a console transcript, each `$ ` prompt must contain a complete command. A green selection label means the block can be located. It says nothing about the command’s correctness or safety.

### Keep the formatting

VitePress supports [code groups, line highlighting and line numbers](https://vitepress.dev/guide/markdown). You may want those decorations to stay. For labels such as `sh [pnpm]`, [inventory-only mode](command-audit.md) can still look for direct invocations using the first word of the label. For `sh:line-numbers`, even that first word differs. Inspect the actual source lines in the inventory. A command appearing there does not mean it can be replayed.

The preview suggests inventory commands only for a short list of program names. It never puts pasted arguments or paths into a shell command. For a recurring check that needs to run an example, use a reviewed, self-contained plain block in a trusted project. Recheck rendered documentation before changing any markup.

## Boundaries

- The page reads UTF-8 Markdown up to 512 KiB and 30,000 lines per version. Use LF or CRLF. Pasted text follows the browser’s newline handling.
- It mirrors v0.10.0 line selection for backtick and tilde fences. It does not render a documentation site, expand includes, resolve dependencies, interpret a shell or inspect your Git history.
- Only the local CLI can inspect a real commit. **Running** an example executes project code with access to the host and network. Review the entire project and its dependencies first.
- [Tell us about a missed block](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) with a made-up label and expected line number. GitHub issues are public.

## 中文说明

[打开中文版](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh)。示例里的第 4 行是 `npm test`，但它上面的标签写成了 `bash {1}`。复跑工具按完整标签选取，第一条能选中的命令就成了第 8 行的 `npm run docs`。点“试试去掉 {1}”可以看到两条命令都被识别。示例只在网页中变化，原文件保持不变。

1. 打开当前版本，点“定位原文”，核对选中的命令。文档站需要保留高亮时，不要为了复跑直接删除展示标记。
2. 添加旧版本，核对相同代码的旧行号。如果有多处匹配，先查看原文，再用 `--base-line` 指定对照位置。
3. 下载检查清单。清单不含源文件名、原始标签和代码。分享前仍应自行检查。
4. 复制的命令默认检查仓库根目录下已提交的 README.md。若文件在别处，请用 `--doc` 指定相对路径。旧版默认假设是 `HEAD~1`，实际提交不同时请修改。

`sh [pnpm]` 这类标签可能出现在命令清单里，却无法直接复跑。带 `--inventory-only` 的命令只列出候选调用。网页选择结果不代表命令执行成功，也不能证明安全。只有在审核过的可信项目中才应复跑。若遇到遗漏，可以[提供虚构的起始标签和预期行号](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)。
