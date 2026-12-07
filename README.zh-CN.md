# Readme Replay

**软件更新之后，自动检查使用说明是否还能照着跑。**

软件改版后，README 里的安装或上手命令可能悄悄失效，甚至命令正常退出但输出却不正确。Readme Replay 在可信的本地 Git 项目中运行一段经过审核的 Bash 或 PowerShell 示例，对比指定版本的实际退出码和预期输出是否匹配，并生成可以放在 PR 中的验证报告。可以在 Codex、Claude Code、命令行或 GitHub Actions 中使用。

**你也在维护项目文档吗？** [欢迎用真实的 README 示例试跑，并告诉我们哪里有用、哪里不好用](https://github.com/jsksjosk199-lang/readme-replay/issues/2)。

[English](README.md) · [看 17 秒实跑演示](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-zh.mp4) · [单文件试跑](#单文件试跑) · [公开 CI](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions 接入](docs/github-actions.md)

![同一条快速开始命令在旧提交退出码为 2，修复后的提交通过，匹配预期输出 total=3。](docs/replay-result.png)

Bash Handbook 的两版示例都退出 0。Readme Replay 识别出旧版输出有误，并验证了只改一个字符的修复。 [对照两组真实结果](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh#case-results) · [复跑步骤](docs/field-test.md#a-one-character-documentation-fix)

**外部测试记录：** 一位开源开发者报告，在 Ubuntu 24.04（WSL2）的 Codex CLI 中成功安装并发现 Skill，对 Bash Handbook 的两个指定历史版本均复跑通过。[查看测试原文](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220)。

## 安装

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

也可以用 GitHub CLI 2.90+ 把指定版本装到当前 Codex 项目。

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.8.0 --agent codex --scope project
```

在支持 Agent Skills 的工具中打开一个本地 Git 项目，可以这样说。

> 用 readme-replay 检查 HEAD 中 `README.md` 第 60 行的示例，并和上一个发布标签比较。预期标准输出包含 `total=3`。请给出两版的源文件行号和实际结果。

换成自己的行号，也可以直接贴 GitHub 行链接。把 `total=3` 换成该命令的预期输出。旧版里有唯一相同的代码块时会自动匹配。示例改过或重复出现时，可以同时给出旧版的行号。工具支持 Bash、PowerShell，以及带 `$ ` 提示符的 `console` 或 `shell-session` 终端示例。需要 Git 2.31+、Python 3.10+ 和 Bash 或 PowerShell 7.4+。Windows 的 Bash 和终端示例使用 Git Bash。

平时用 Codex 或 Claude Code 管理插件的话，可以直接添加这个仓库作为插件源。 [原生插件安装命令](docs/plugins.md)

## 单文件试跑

下载 [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/latest/download/readme-replay.pyz)，在下载目录运行以下命令。试跑可以离线完成，需要上文列出的 Python、Git 和 Shell。

```sh
python readme-replay.pyz demo
```

也可用这个文件对可信的本地项目运行 `inspect` 和 `run`。用 `python readme-replay.pyz inspect --help` 查看参数。

## 试跑样例

检出本仓库，或下载并解压[源码 ZIP](https://github.com/jsksjosk199-lang/readme-replay/archive/refs/tags/v0.8.0.zip)，然后在项目目录运行。

```sh
python examples/demo.py
```

如果本机用 `python3` 启动 Python，请替换命令里的 `python`。脚本会创建一个临时的小项目。旧提交不支持文档里的参数，修复后的提交支持。样例以同一个代码块分别运行，验证旧版报错、新版命中 `total=3`。完成后自动清理临时目录。

另一组 Bash Handbook 的算术示例在两个提交里行号不同，两次都通过。 [算术示例复跑记录](docs/field-test.md#an-unchanged-example-moved-to-new-lines)

用自己的仓库时，可以用 `inspect --save-review replay-review.json` 保存待执行命令和对应提交，审核后把文件交给 `run --review replay-review.json`。运行前会重新从 Git 核对两份命令。 [完整命令示例](README.md#run-without-an-agent)

需要把结果贴进 PR 时，给 `run` 加 `--format markdown`。指定包含提交的 `--github-repo OWNER/REPO` 后，可以从表格点到对应提交里的 README 原文。 [导出命令](README.md#share-the-result-in-a-pr) · [真实报告示例](docs/field-test.md#a-one-character-documentation-fix)

执行前检查选中的代码块、依赖和副作用。终端示例会列出每一条待执行命令的文档行号。每条 `$ ` 命令需要在单行内写完，多行命令使用 Bash 代码块。每次测试从仓库根目录和临时 Home 开始，仍可访问本机文件和网络。 [命令行用法和报告字段](README.md#run-without-an-agent)

开源许可为 [MIT](LICENSE)。
