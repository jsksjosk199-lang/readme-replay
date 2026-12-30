# Did the translated README change an install command?

[中文说明](#中文说明) · [Example script](../examples/compare_readmes.py) · [Inventory rules](command-audit.md)

A translation can have the right number of examples and still install a skill in the wrong place. With [GitHub CLI](https://cli.github.com/manual/gh_skill_install), `--scope project` and `--scope user` have different effects. A reviewer needs the changed argument, even when the example moved or its heading was translated.

## Try one check

Use Git and Python 3.10+ in a trusted checkout of Readme Replay v0.12.0. The example uses the bundled [static scanner](../skills/readme-replay/scripts/audit.py). The v0.12.0 single-file download does not include this script.

```sh
python examples/compare_readmes.py --command gh
```

This checks the direct `gh` invocations in `README.md` and `README.zh-CN.md` at the same committed revision. It prints a short commit ID, counts and the outcome. It never runs `gh` or the documented examples.

To check a different local Git project, stay in the Readme Replay checkout and point `--repo` at the other repository. Pick the program you want to compare. Both file paths are relative to that repository's root. Change the paths below to match your project.

```sh
python examples/compare_readmes.py --repo ../my-project --command npm --source README.md --translation docs/zh/README.md
```

Use `--ref REVISION` for a particular commit. The default is `HEAD`. Uncommitted edits are outside this check.

| Exit | Result | What to do |
| --- | --- | --- |
| 0 | MATCH | Both files have the same nonempty collection of extracted argument lists. Review the actual commands before running them. |
| 1 | DIFFER | Compare the unmatched lines. A difference can be intentional, such as a region-specific package mirror. |
| 2 | INCOMPLETE | Check paths, missing direct calls, ambiguous syntax and pipelines before relying on the result. |

The `--command` check counts duplicates and ignores the order of separate invocations. The order **within** each argument list matters. When one unmatched call remains on each side, the report locates the first differing token, counting the executable as token 1. It omits argument values. Identical inventories can both be wrong. This check cannot confirm the install target, dependencies, runtime output or the order of a multi-step tutorial.

Scope follows [the inventory reader](command-audit.md#what-is-and-is-not-checked). Unsupported or indirect calls can be absent from both inventories. A partial pipeline, a dynamic value requiring replacement or a missing side produces an incomplete result. For supported option continuations, opt in with `--join-options`. Review the original lines locally.

## Compare steps in order

[Try it in the browser](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=steps). Select **Current L5** and **Earlier L7**, then swap the sample steps. You can also paste your own blocks. [See what the browser compares](inspect-guide.md#check-the-order-when-a-command-block-changed).

A translation can say “apply” before “preview” and still contain every command. Use `--steps` with the exact heading texts to compare an ordered sequence. In a checkout of Readme Replay v0.12.0, try this one-step pair first.

```sh
python examples/compare_readmes.py --steps "Try it" "安装"
```

For a longer example, put a local Stashpad checkout next to Readme Replay. From Readme Replay, choose a commit available in the other checkout.

```sh
python examples/compare_readmes.py --repo ../Stashpad --translation docs/README.zh-CN.md --steps Quickstart 快速上手
```

A local, Codex-assisted check of the translation covered two historical revisions. At `f6ab4e3`, the [English guide](https://github.com/laaielichter/Stashpad/blob/f6ab4e37d36da51ba65ea10fa4bb53cfab8861f0/README.md#L23-L25) and the [Chinese guide](https://github.com/laaielichter/Stashpad/blob/f6ab4e37d36da51ba65ea10fa4bb53cfab8861f0/docs/README.zh-CN.md#L16-L18) both had three steps. The English guide previewed a change in step 2. The Chinese guide printed setup instructions. The report located the first difference without echoing the arguments.

```text
DIFFER. First differing step: 2 (Source L24, Translation L17). No commands ran.
First differing token: 2 (the program is token 1).
```

The [revised block](https://github.com/laaielichter/Stashpad/blob/923820b420fd135792bafe3261d0e3403923e405/docs/README.zh-CN.md#L18-L20) at `923820b` matched all three steps. [Stashpad #299](https://github.com/laaielichter/Stashpad/pull/299) shipped in [v0.9.1](https://github.com/laaielichter/Stashpad/releases/tag/v0.9.1). The [released translation](https://github.com/laaielichter/Stashpad/blob/1503842f93ab4137de0ad7aae6c5dea19d54f047/docs/README.zh-CN.md#L18-L20) still matches. [Compare the commands side by side](https://jsksjosk199-lang.github.io/readme-replay/#translations) or choose **Try my own** and paste two redacted lists. Use one simple command per line. We compared these public files locally. The browser checks command order and arguments without executing the commands.

[![Two older Stashpad guides each list three steps. Step 2 runs stashpad connect in English and stashpad setup in Chinese. Open the comparison and select v0.9.1 to see the fix.](quickstarts-en.png)](https://jsksjosk199-lang.github.io/readme-replay/#translations)

**Check the printed line ranges.** Each heading must be unique. As with `inspect`, the selector takes the first supported shell block under that heading. It can skip other languages and fences with extra metadata. This mode accepts `sh`, `bash` or `shell` with one simple, literal invocation per line. It ignores blank lines and shell comments. Quoted `#` characters remain part of an argument. Pipelines, variables, multiline commands, console prompts and unsupported syntax return 2. Use `--join-options` only with `--command`. Both modes read committed files and leave the examples unexecuted.

## Two checks on public history

These are our own read-only checks of historical Markdown. We compared the original Git blobs without running the documented commands. The linked projects have their own documentation workflows.

- **One missing example.** Before [Sparkcord #25](https://github.com/KodYazicam/sparkcord/pull/25), we counted seven direct npm calls in English and six in each of the German and Turkish READMEs. The unmatched English call was on [line 119](https://github.com/KodYazicam/sparkcord/blob/aa46245a6be502a3d7b428ab2ca4856d321dc58c/README.md#L119). At the merge commit all three had seven matching calls. See [German line 73](https://github.com/KodYazicam/sparkcord/blob/41bfda8d382b762d16e5012c17bdc08f8037185e/README.de.md#L73) and [Turkish line 73](https://github.com/KodYazicam/sparkcord/blob/41bfda8d382b762d16e5012c17bdc08f8037185e/README.tr.md#L73).
- **Same count, different argument.** At the historical merge of [gup #355](https://github.com/nao1215/gup/pull/355), the English and Chinese documents each had one direct `brew` call. The package argument differed between [English line 39](https://github.com/nao1215/gup/blob/c6a35721ac6b43cc47e3d1851cda545916a3631c/README.md#L39) and [Chinese line 40](https://github.com/nao1215/gup/blob/c6a35721ac6b43cc47e3d1851cda545916a3631c/doc/zh-cn/README.md#L40). The project [later removed its translations](https://github.com/nao1215/gup/pull/449). This comparison concerns that old revision only.

[Share a result](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) if useful. A sentence such as “I maintain two translations, expected a match and found one old option” is enough. Please keep filenames, private arguments, customer details and logs out of the public form.

## 中文说明

同一个安装示例，英文写 `--scope project`，中文却写 `--scope user`。两边都是一条命令，安装范围却从当前项目变成了用户级别。可以对照实际参数，先找出需要复查的位置。

在含有[比对脚本](../examples/compare_readmes.py)的 Readme Replay 仓库根目录运行。只需 Git 和 Python 3.10+，不执行安装命令。请使用 v0.12.0 源码，v0.12.0 单文件下载包不包含这个脚本。

```sh
python examples/compare_readmes.py --command gh
```

默认核对同一 Git 提交中的 `README.md` 和 `README.zh-CN.md`。要查自己的项目，切换为下面这条命令，把项目路径、程序名和译文路径换成实际值。

```sh
python examples/compare_readmes.py --repo ../my-project --command npm --source README.md --translation docs/zh/README.md
```

- **0 表示提取到的参数组和次数一致。** 两份文档都得有可识别的直接调用。两边也可能一起写错，实际能否安装还需核对。
- **1 表示发现差异。** 先看报告里的行号。若两边各剩一条未匹配的调用，还会显示首个不同参数的位置，程序名算第 1 项。参数原文不会出现在摘要里。区域镜像不同等情况可能是有意安排。
- **2 表示信息不够。** 文件缺失、某一侧没有直接调用、命令含动态值或只看到了管道前半段时，先回到原文检查。

默认读取 `HEAD`，未提交的修改不会参与。可用 `--ref` 指定版本。`--command` 保留重复次数，忽略不同命令之间的排列顺序，保留单条命令内部的参数顺序。某些间接调用、其他语言或不支持的代码块可能在两侧都被漏掉。带缩进的跨行选项可按[扫描规则](command-audit.md)尝试 `--join-options`。

### 按顺序核对快速入门

[免安装试试命令顺序](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=steps)。点行号对照两份示例，调换顺序后再看结果。也可以粘贴自己的代码块。[网页的比较规则](inspect-guide.md#对照步骤顺序)。

“先预览再确认”被翻成“先确认再预览”，两边可能一条命令都没少。要查步骤的先后顺序，在 v0.12.0 源码目录用两个标题运行 `--steps`。先用本仓库的单步示例试一下。

```sh
python examples/compare_readmes.py --steps "Try it" "安装"
```

如果旁边有一份 Stashpad 的本地 Git 仓库，可以直接对照它的中英文快速入门。

```sh
python examples/compare_readmes.py --repo ../Stashpad --translation docs/README.zh-CN.md --steps Quickstart 快速上手
```

更新译文时，用 Codex 辅助在本机核对了两个提交。在 `f6ab4e3`，[英文](https://github.com/laaielichter/Stashpad/blob/f6ab4e37d36da51ba65ea10fa4bb53cfab8861f0/README.md#L23-L25)与[中文](https://github.com/laaielichter/Stashpad/blob/f6ab4e37d36da51ba65ea10fa4bb53cfab8861f0/docs/README.zh-CN.md#L16-L18)各有三步。第 2 步英文预览改动，中文打印配置说明，报告指向英文第 24 行和中文第 17 行。[修订版](https://github.com/laaielichter/Stashpad/blob/923820b420fd135792bafe3261d0e3403923e405/docs/README.zh-CN.md#L18-L20)在 `923820b` 的三步顺序和参数均一致。[修订 #299](https://github.com/laaielichter/Stashpad/pull/299) 随 [v0.9.1](https://github.com/laaielichter/Stashpad/releases/tag/v0.9.1) 发布，[正式版译文](https://github.com/laaielichter/Stashpad/blob/1503842f93ab4137de0ad7aae6c5dea19d54f047/docs/README.zh-CN.md#L18-L20)的三步也一致。可以[并排查看改动](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh#translations)，或点“对照我的命令”，每行粘贴一条已脱敏的简单命令。这次对照使用公开文档，在本地完成。浏览器只比较命令顺序和参数，不执行命令。

[![两份旧版快速入门各有三步，第 2 步分别是 stashpad connect 和 stashpad setup。打开对照，切换到 v0.9.1 查看修订。](quickstarts-zh.png)](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh#translations)

**先看报告给出的行号范围。** 标题必须唯一。它和 `inspect` 一样，选取标题下第一个能识别的 Shell 代码块，可能跳过其他语言或带额外标记的代码块。顺序检查支持 `sh`、`bash`、`shell`，每行一条简单命令。忽略空行和注释，保留引号里的 `#`。管道、动态变量、跨行命令、终端提示符或无法解析的语句返回 2。`--join-options` 只适用于 `--command`。这两种检查均不执行示例。

[两组历史对照](#two-checks-on-public-history)中，一组是译文漏了一条命令，另一组两边数量相同却有参数差异。均为我们对公开历史文档的核对，未执行第三方安装命令。

如果你维护多语言文档，可以[只说一句检查结果](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)，比如“两个版本原本应当一致，检查发现一处旧参数”。请不要贴内部路径、真实参数或日志。
