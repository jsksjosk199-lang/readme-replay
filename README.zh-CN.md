# Readme Replay

**README 命令显示成功，结果错了也能查出来。**

Bash Handbook 有条真实示例，修复前后退出码都是 0。旧版只打印单词 `now`，加上一个 `$` 后才输出时间。Readme Replay 拦住了旧版，放行了修复版。

| 同一条文档示例 | 退出码 | 输出 | 检查结果 |
| --- | ---: | --- | --- |
| 修复前 | 0 | `now` | 不通过：输出缺少 `:` |
| 修复后 | 0 | 包含 `:` 的时间 | 通过 |

[**看真实检查报告**](docs/field-test.md#a-one-character-documentation-fix) · [离线试跑](#单文件试跑) · [安装技能](#安装) · [English](README.md)

Readme Replay 会在指定的 Git 提交上运行一条审核过的可信文档示例，并核对输出。可以在命令行、智能体或 GitHub Actions 中使用。项目采用 [MIT 许可](LICENSE)。

## 安装

[看 17 秒实跑演示](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-zh.mp4) · [公开 CI](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions 接入](docs/github-actions.md)

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

也可以用 GitHub CLI 2.90+ 把指定版本装到当前 Codex 项目。

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.8.0 --agent codex --scope project
```

在支持 Agent Skills 的工具中打开一个本地 Git 项目，可以这样说。

> 用 readme-replay 从这个 README 中找一条可独立运行的 Bash 或 PowerShell 示例。先列出确切命令、源文件行号和预期输出，等我同意再运行。然后对比 HEAD 和上一个发布标签，分别报告实际结果。

你也可以直接给出具体示例的 GitHub 行链接和预期输出。旧版里有唯一相同的代码块时会自动匹配。示例改过或重复出现时，可以同时给出旧版的行号。工具支持 Bash、PowerShell，以及带 `$ ` 提示符的 `console` 或 `shell-session` 终端示例。需要 Git 2.31+、Python 3.10+ 和 Bash 或 PowerShell 7.4+。Windows 的 Bash 和终端示例使用 Git Bash。

平时用 Codex 或 Claude Code 管理插件的话，可以直接添加这个仓库作为插件源。 [原生插件安装命令](docs/plugins.md)

## 不只是体验：让自己的项目持续检查文档

**外部测试记录** · 测试者在 Ubuntu 24.04（WSL2）的 Codex CLI 中安装插件，复跑了 Bash Handbook 两个版本的同一段示例，输出均为预期的 `9`。[测试报告](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220) · [测试者在 Medium 上的分享（英文）](https://medium.com/@loga2480.g/exploring-readme-replay-through-interactive-testing-a8b5b8f0a87d)

**自己试用** · 工具按 [MIT 许可](LICENSE)免费使用。[分享真实示例或试用反馈](https://github.com/jsksjosk199-lang/readme-replay/issues/2)。

**需要协助接入？** [查看验收样例](docs/quickstart-ci-pilot.md#中文说明)，或[咨询一条 README 命令的付费接入服务](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml)。表单公开，请只用公开链接或模拟数据。

在你维护的项目中，选一条能本地运行、预期结果明确的 README 示例。审核并成功试跑后，当前 `main` 源码的新命令 `workflow` 可以生成自动检查配置：以后可信分支每次更新时，自动复跑该示例；输出不符合预期就判定失败，命令内容改变则需要重新审核。不必每次手填提交号。

> 用 readme-replay 检查我自己项目 README 中的一条自包含示例，先向我展示待运行的命令。经审核后试跑并检查预期结果，再生成可信 main 分支的持续检查配置。没有我的批准，不要写入工作流。

[接入步骤（英文）](docs/github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update) · [真实 Table Delta 项目接入试验（英文）](docs/adoption-example.md) · [提交实际使用需求和集成反馈](https://github.com/jsksjosk199-lang/readme-replay/issues/2)

**README 里写了 `npm test`？** Node 即使没找到任何测试，也可能正常退出。用当前源码的 [`--min-node-passes 1`](docs/github-actions.md#require-passing-node-tests) 要求至少一项通过、没有失败或取消。以后测试从 47 项增加到 48 项，也不用改配置。生成的工作流会使用 Node 24 和固定版本的 Action。

仓库所有者的 AI 助手在 [gated-mcp 本地试跑记录](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7658764973)中报告，三次运行 `npm test` 都有 47 项通过，退出码均为 0。将最低通过数设为 1 或 47 时，Readme Replay 放行。故意调到 48 时，工具按预期报出 `node_check_failed`，退出码为 1。

配置生成只输出 YAML，不会执行命令或安装工作流。使用前需审核整个项目及其依赖，运行不是安全沙箱。已发布的 v0.8.0 单文件包仍仅支持 `inspect` 和 `run`，目前请通过 `main` 源码使用新命令。

## 批量检查文档命令和参数是否过时（不执行命令）

如果维护的是包含大量命令示例的 CLI 项目，新命令 `audit`（当前源码）
可从指定 Git 提交的 README 和网站 Markdown 中提取多条命令的参数，
再接入项目自己的命令解析器。参数失效时让 CI 检查失败，文档单独变更
也应触发该检查。整个过程不会执行说明书里的命令。

如果一条命令用行尾反斜杠把选项拆到多行，可以用
`audit --command curl --join-options --inventory-only` 提取缩进的选项，查看完整起止行号。
网址里遗漏引号、导致 `&` 拆开命令时，也会提示给整个网址加引号。

[使用方式与参数解析器接入规范（英文）](docs/command-audit.md) ·
[真实需求 whyshelf #293：已提取 25 条命令并提供专用接入补丁（英文）](examples/whyshelf-293/README.md)

单纯提取命令并不代表解析已通过；真实运行效果仍需另行审核和复跑。
当前发布的 v0.8.0 单文件包还未包含 `audit` 和 `workflow`，请使用新版源码。

## 预览功能：检查 README 中的独立 Python 示例

当前源码新增可选的 `--python-example` 模式。先审核一段独立的
`python` 或 `py` 代码块，再用指定提交中的项目代码运行它。
可以检查预期 stdout；没有输出的示例可明确选择 `--exit-only`，
只检查是否正常退出（示例内的断言也会实际执行）。它不会自动验证
代码注释中的预期值。已有 Shell 示例的选择与输出检查逻辑不变。

[Python 示例接入指南（英文）](docs/python-examples.md) ·
[针对 labalias #6 公开需求准备的接入方案（英文）](examples/labalias-6/README.md)。
这是供项目维护者审核的方案，并非对方已经采用。预览功能目前使用源码命令行，
旧版 v0.8.0 发行包及现有工作流生成器/Action 暂不支持。

## 单文件试跑

![同一条快速开始命令在旧提交退出码为 2，修复后的提交通过，匹配预期输出 total=3。](docs/replay-result.png)

下载 [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/latest/download/readme-replay.pyz)，在下载目录运行以下命令。试跑可以离线完成，需要上文列出的 Python、Git 和 Shell。

```sh
python readme-replay.pyz demo
```

也可用这个文件对可信的本地项目运行 `inspect` 和 `run`。用 `python readme-replay.pyz inspect --help` 查看参数。

想在新版发布前试用 `workflow`、`audit` 或 Node 测试数量检查，可以从[已通过检查的源码提交](https://github.com/jsksjosk199-lang/readme-replay/commit/a67c976c836a8b464702d608ac4b8aa6b115bae0)单独打包。请在可信的仓库 Git 克隆中运行（不是源码 ZIP），并使用尚不存在的输出文件名：

```text
python examples/build-demo-bundle.py a67c976c836a8b464702d608ac4b8aa6b115bae0 readme-replay-preview.pyz
python readme-replay-preview.pyz demo
```

每次调用 `run` 或 `workflow` 只能传一个 `--expect`。此版本会在执行示例或生成工作流前拒绝重复参数，退出码为 `2`。如果要核对多段文本，请确认示例可以安全地重复执行，再用同一份审核记录分别运行 `run`。

这是本地构建，不是 GitHub 正式发布版。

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
