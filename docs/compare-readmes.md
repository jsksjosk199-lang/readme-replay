# Did the translated README change an install command?

[中文说明](#中文说明) · [Example script](../examples/compare_readmes.py) · [Inventory rules](command-audit.md)

A translation can have the right number of examples and still install a skill in the wrong place. With [GitHub CLI](https://cli.github.com/manual/gh_skill_install), `--scope project` and `--scope user` have different effects. A reviewer needs the changed argument, even when the example moved or its heading was translated.

## Try one check

Use Git and Python 3.10+ in a trusted checkout of Readme Replay containing the example script. The comparison is an example that calls the bundled [static scanner](../skills/readme-replay/scripts/audit.py). It was added after the v0.10.0 single-file release.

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

The script counts duplicates and ignores the order of separate invocations. The order **within** each argument list matters. When one unmatched call remains on each side, the report locates the first differing token, counting the executable as token 1. It omits argument values. Identical inventories can both be wrong. This check cannot confirm the install target, dependencies, runtime output or the order of a multi-step tutorial.

Scope follows [the inventory reader](command-audit.md#what-is-and-is-not-checked). Unsupported or indirect calls can be absent from both inventories. A partial pipeline, a dynamic value requiring replacement or a missing side produces an incomplete result. For supported option continuations, opt in with `--join-options`. Review the original lines locally.

## Two checks on public history

These are our own read-only checks of historical Markdown. We compared the original Git blobs without running the documented commands. The linked projects have their own documentation workflows.

- **One missing example.** Before [Sparkcord #25](https://github.com/KodYazicam/sparkcord/pull/25), we counted seven direct npm calls in English and six in each of the German and Turkish READMEs. The unmatched English call was on [line 119](https://github.com/KodYazicam/sparkcord/blob/aa46245a6be502a3d7b428ab2ca4856d321dc58c/README.md#L119). At the merge commit all three had seven matching calls. See [German line 73](https://github.com/KodYazicam/sparkcord/blob/41bfda8d382b762d16e5012c17bdc08f8037185e/README.de.md#L73) and [Turkish line 73](https://github.com/KodYazicam/sparkcord/blob/41bfda8d382b762d16e5012c17bdc08f8037185e/README.tr.md#L73).
- **Same count, different argument.** At the historical merge of [gup #355](https://github.com/nao1215/gup/pull/355), the English and Chinese documents each had one direct `brew` call. The package argument differed between [English line 39](https://github.com/nao1215/gup/blob/c6a35721ac6b43cc47e3d1851cda545916a3631c/README.md#L39) and [Chinese line 40](https://github.com/nao1215/gup/blob/c6a35721ac6b43cc47e3d1851cda545916a3631c/doc/zh-cn/README.md#L40). The project [later removed its translations](https://github.com/nao1215/gup/pull/449). This comparison concerns that old revision only.

[Share a result](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) if useful. A sentence such as “I maintain two translations, expected a match and found one old option” is enough. Please keep filenames, private arguments, customer details and logs out of the public form.

## 中文说明

同一个安装示例，英文写 `--scope project`，中文却写 `--scope user`。两边都是一条命令，安装范围却从当前项目变成了用户级别。可以对照实际参数，先找出需要复查的位置。

在含有[比对脚本](../examples/compare_readmes.py)的 Readme Replay 仓库根目录运行。只需 Git 和 Python 3.10+，不执行安装命令。这个示例比 v0.10.0 单文件发布包新，需要源码目录。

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

默认读取 `HEAD`，未提交的修改不会参与。可用 `--ref` 指定版本。比较保留重复次数，忽略不同命令之间的排列顺序，保留单条命令内部的参数顺序。某些间接调用、其他语言或不支持的代码块可能在两侧都被漏掉。带缩进的跨行选项可按[扫描规则](command-audit.md)尝试 `--join-options`。

[两组历史对照](#two-checks-on-public-history)中，一组是译文漏了一条命令，另一组两边数量相同却有参数差异。均为我们对公开历史文档的核对，未执行第三方安装命令。

如果你维护多语言文档，可以[只说一句检查结果](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)，比如“两个版本原本应当一致，检查发现一处旧参数”。请不要贴内部路径、真实参数或日志。
