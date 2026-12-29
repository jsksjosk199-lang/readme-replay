# Pick a README example before running it

[Open the local preview](https://jsksjosk199-lang.github.io/readme-replay/inspect/) · [Offline browser kit](https://jsksjosk199-lang.github.io/readme-replay/inspect/readme-replay-browser.zip) · [中文说明](#中文说明) · [CLI instructions](../README.md#run-without-an-agent)

A documentation site can display a command that the CLI skips. In the [two-block example](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=labels), the first command is `npm test` on line 4. Its label is `bash {1}`. Readme Replay v0.11.0 looks for the entire language label, so the first shell block it can select starts with `sh` and contains `npm run docs` on line 8.

Try removing the highlighting marker in the sample. Both blocks now appear as selectable. The preview never edits your file.

## Three ways to use the preview

1. **Find the line.** Paste a Markdown file into Current or open it locally. Choose a block and select **Show lines**. Check that the selected command is the one you want. Inspecting by line avoids choosing a later block by accident.
2. **Compare revisions.** Open Earlier and paste the previous version. An [unchanged example that moved](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=moved) gets a link to its earlier lines. With [two possible matches](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=duplicates), inspect both before choosing `--base-line`. A missing match can mean an edit, a new example or a different runner.
3. **Share the scope.** Download a Markdown checklist. It contains line numbers, runner modes and selection outcomes. It leaves out filenames, labels and code. Review it before sharing. Nothing is submitted automatically.

You can open **Earlier** first. Importing a document clears the untouched example on the other tab. Add **Current** to compare your own pair. Files you have already opened or edited stay in place.

For a long README, drop a file or paste a whole document. When the editor handles a large multiline paste in one step, **Undo paste** restores the previous text and selection. **Redo paste** reapplies it. This one-step history stays in memory until another edit, import, sample or clear. An oversized paste handled this way leaves the previous text intact.

For a short report, select a block and expand **Share the result without your document**. The note uses fixed phrases. It omits the file, text, original label, line numbers and match counts. If you maintain the documentation, you can say so with the optional checkbox. It resets after any edit. Review and copy the note, then choose whether to paste it into the [public feedback form](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) or a discussion. Add what you expected. A browser result only describes selection.

## When the preview finds no blocks

[Try an inline command](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=inline).
A single pair of backticks marks a piece of text inside a sentence. Give a
standalone command its own fenced block with an explicit language such as
`sh`. The preview shows a fixed before-and-after example when a nonblank
document has no fences. Only the built-in sample has a conversion button.
Your own Markdown stays unchanged. Selection checks formatting only.

## Inspect locally

The suggested command assumes the [v0.11.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.11.0) is in the repository root. It reads the **committed** README.md at HEAD. Unsaved and uncommitted changes in the browser or working tree can differ. For other files or commits, set `--doc`, `--ref` and, if needed, `--base`. The suggested `HEAD~1` is only appropriate for the first parent of HEAD.

The browser compares the runner and the entire block body using the CLI’s indentation and line rules. It treats `bash` and `sh` as the same runner. It recognizes `python` and `py` separately with [the Python option](python-examples.md). For a console transcript, each `$ ` prompt must contain a complete command. A green selection label means the block can be located. It says nothing about the command’s correctness or safety.

### When output looks like a command

In [Console prompts](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=console), line 5 prints `$ echo blue` on line 6. A reader typed two commands. Replay sees **three** on lines 5, 6 and 7 because each starts with a dollar sign and a space. Use **Show prompt** to visit them one at a time. **Separate output** moves the printed line into a plain text block in the built-in example.

For a selectable `console` or `shell-session` block, the suggested inspection command points to the first prompt. The CLI selects the **entire block**. Read the `commands` map in the inspection before deciding whether to run it. The website does not execute prompts or infer which lines came from a terminal.

### Keep the formatting

VitePress supports [code groups, line highlighting and line numbers](https://vitepress.dev/guide/markdown). You may want those decorations to stay. For labels such as `sh [pnpm]`, [inventory-only mode](command-audit.md) can still look for direct invocations using the first word of the label. For `sh:line-numbers`, even that first word differs. Inspect the actual source lines in the inventory. A command appearing there does not mean it can be replayed.

The preview suggests inventory commands only for a short list of program names. It never puts pasted arguments or paths into a shell command. For a recurring check that needs to run an example, use a reviewed, self-contained plain block in a trusted project. Recheck rendered documentation before changing any markup.

## Package tabs in VitePress

[Try a synthetic code group](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=group). Both tabs show a command. The selector skips the two labeled blocks, so the first selectable Bash command in this example is on line 16. Choose each tab in the results to see an inventory command.

I checked two fixed Markdown files with the v0.10.0 CLI. The table shows what happened for one npm invocation in each file. The source links point to the exact revisions. Only the Markdown was inspected. No dependency was installed, external command run or upstream workflow changed.

| Source | Text inventory | Line inspection |
| --- | --- | --- |
| [VitePress guide](https://github.com/vuejs/vitepress/blob/82705dd4c47e349ca05fab497283b5fa618f43b7/docs/en/guide/getting-started.md#L24-L26) | Found npm on line 25 | Skipped the labeled block |
| [Vite guide](https://github.com/vitejs/vite/blob/744c1c3c6a98234674b51a081467c4c17e16337f/docs/guide/index.md#L50-L52) | Found npm on line 51 | Skipped the labeled block |

To reproduce, save the linked VitePress file unchanged as README.md in a new local Git repository and commit it. Place the v0.10.0 CLI in the repository root. Run the two commands separately.

```sh
python readme-replay.pyz audit --repo . --scan README.md --command npm --inventory-only
```

The inventory includes lines 25 and 162. Its validation status is `not_run`. This checks locations only.

```sh
python readme-replay.pyz inspect --repo . --line 25
```

Expect exit 2 because the opening label is `sh [npm]`. This is a limitation of Replay’s line selector. VitePress uses those labels to render the tabs. If the original sample contains a shell prompt, simply removing the display label can also leave a literal `$` in a script. Review any change to the source and rendered page.

## Offline copy

Extract the browser kit and open `Readme-Replay.html`. It includes the preview and synthetic samples. The CLI is a separate download. From a source checkout, rebuild the ZIP with `python examples/build-inspector.py` or check the committed contents with `python examples/build-inspector.py --check`.

## Boundaries

- The page reads UTF-8 Markdown up to 512 KiB and 30,000 lines per version. Use LF or CRLF. Pasted text follows the browser’s newline handling.
- It mirrors v0.11.0 line selection for backtick and tilde fences. It does not render a documentation site, expand includes, resolve dependencies, interpret a shell or inspect your Git history.
- Only the local CLI can inspect a real commit. **Running** an example executes project code with access to the host and network. Review the entire project and its dependencies first.
- [Tell us about a missed block](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) with a made-up label and expected line number. GitHub issues are public.

## 中文说明

[试试行内命令](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=inline)。文档有文字却没有围栏时，页面会展示固定的改写前后示例。按钮仅修改内置示例，不会把你的正文当作命令执行或改写。

[打开中文版](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh)。示例里的第 4 行是 `npm test`，但它上面的标签写成了 `bash {1}`。复跑工具按完整标签选取，第一条能选中的命令就成了第 8 行的 `npm run docs`。点“试试去掉 {1}”可以看到两条命令都被识别。示例只在网页中变化，原文件保持不变。

[试试文档站代码组](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=group)。当前版本可列出两个选项卡中的直接调用，但只有第 16 行能按行选取。上文用指定版本的两份公开指南核过行号，未运行其中的命令。若要断网试用，请[下载离线包](https://jsksjosk199-lang.github.io/readme-replay/inspect/readme-replay-browser.zip)，解压后打开 Readme-Replay.html。

1. 打开当前版本，点“定位原文”，核对选中的命令。文档站需要保留高亮时，不要为了复跑直接删除展示标记。
2. 添加旧版本，核对相同代码的旧行号。如果有多处匹配，先查看原文，再用 `--base-line` 指定对照位置。
3. 下载检查清单。清单不含源文件名、原始标签和代码。分享前仍应自行检查。
4. 复制的命令默认检查仓库根目录下已提交的 README.md。若文件在别处，请用 `--doc` 指定相对路径。旧版默认假设是 `HEAD~1`，实际提交不同时请修改。

试试[输出像命令](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=console)。示例里只输入了两条命令，第 5 行打印出的第 6 行也有美元符号和空格，工具就识别出了三行。点“定位提示符”依次核对，再点“分开命令和输出”看结果。复制的检查命令定位到第一处提示符，实际检查整块。执行前请仔细核对 `commands` 列出的每一行。

也可以先在“旧版本”里打开文件。另一栏未编辑的内置示例会自动清除，等你打开“当前版本”再比较。已打开或编辑的另一份文档会保留。

长文档可以拖入文件，也可以整段粘贴。页面一次处理大段多行文本时，会显示“撤销粘贴”，可还原原文和选区，也可以重做。这一步记录只在当前页面内存中保留，继续编辑、导入、换示例或清空后会丢弃。超出限制时会保留原文并提示原因。

想只说一条结果，可选中代码块，展开“只分享检查结论”。文字由固定短句组成，不含文件名、代码、原始标签、行号和匹配数量。可自行勾选是否参与维护这份文档，修改输入后会重置。核对结论后可手动复制，粘贴到原讨论或公开反馈表，再说一句预期。页面不会代你发布。

`sh [pnpm]` 这类标签可能出现在命令清单里，却无法直接复跑。带 `--inventory-only` 的命令只列出候选调用。网页选择结果不代表命令执行成功，也不能证明安全。只有在审核过的可信项目中才应复跑。若遇到遗漏，可以[提供虚构的起始标签和预期行号](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)。
