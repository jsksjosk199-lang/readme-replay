# Readme Replay

**在两个 Git 提交里复跑同一段 README 示例，检查程序到底输出了什么。**

[**免安装试一次 →**](https://jsksjosk199-lang.github.io/readme-replay/try/?lang=zh) · [检查自己的 README](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=blank) · [安装 v0.12.0](#安装) · [English](README.md)

文档要求输出 `ready`，程序却打印 `already`。退出码是 0，查找 `ready` 也能通过。点下面的示例，换成正确输出，看看两种检查有什么区别。

[![already 包含 ready，所以包含检查通过。整行检查能发现多出的两个字母。](docs/try/preview-zh.png)](https://jsksjosk199-lang.github.io/readme-replay/try/?lang=zh)

网页只在本机比较文字，不上传、不执行。**正式版 v0.12.0** 支持包含匹配。整行匹配可在网页和[源码预览](https://github.com/jsksjosk199-lang/readme-replay/blob/71c24dd38a282facfeb5679249f4116133a48381/docs/exact-output.md#中文)中试用。

## 退出码相同，输出却错了

[Bash Handbook 的真实改动](docs/field-test.md#a-one-character-documentation-fix)只多了一个 `$`。旧版 `echo now` 打印单词 `now`，修复后 `echo $now` 输出时间。两次退出码都是 0。要求结果中包含时间里的冒号，就能拦住旧版。

| 你想核对什么 | 从哪里开始 |
| --- | --- |
| 能否选到文档里的命令 | [打开 Markdown](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=blank) 或[下载离线检查器](https://jsksjosk199-lang.github.io/readme-replay/inspect/readme-replay-browser.zip) |
| 同样退出 0，怎么判断结果 | [试试同时出错的两项检查](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=links&report=both#try-output) |
| 测试有没有空跑 | [看一份零测试报告](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=empty) |
| 中英文步骤是否一致 | [对照 Stashpad 修复前后的第 2 步](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh#translations) |
| 如何在发版前再查一次 | [受信分支的 GitHub Actions 检查](docs/github-actions.md) |

<details>
<summary>更多演示：高亮标记、重复示例与重试记录</summary>

[![带高亮标记的 bash 代码块被跳过，普通 sh 代码块可选中。](docs/inspect/preview-zh.png)](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh)

示例中第一条能选中的命令在第 8 行。[试着去掉 {1}](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=labels)，第 4 行也会出现。还可以[查看旧版有两段相同代码时的结果](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=duplicates)。[查看选取规则](docs/inspect-guide.md#中文说明)

[核对输出](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh#try-output) · [区分不同重试](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=attempts#try-output) · [识别 Node 测试空跑](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=empty) · [离线试跑](#单文件试跑)

</details>

[用一句话说说试用结果或卡住的地方](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)。可以用虚构示例。如果帮你发现了问题，欢迎点个 Star，方便其他维护者找到它。

命令行复跑会执行可信仓库中的示例，仍能访问本机文件和网络。请先审核命令、项目和依赖。 项目采用 [MIT 许可](LICENSE)。

## 安装

**先在本机试跑。** [下载 v0.12.0 单文件包](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz)，在下载目录运行 `python readme-replay.pyz demo`。正常演示会先显示旧提交退出码 2，再显示修复后退出码 0。需要 Python 3.10+、Git 2.31+ 和 Bash 或 PowerShell 7.4+。[查看输出示例](#单文件试跑)

[看 17 秒实跑演示](https://jsksjosk199-lang.github.io/readme-replay/readme-replay-demo-zh.mp4) · [公开 CI](https://github.com/jsksjosk199-lang/readme-replay/actions/workflows/replay.yml) · [GitHub Actions 接入](docs/github-actions.md)

**安装到智能体。** 需要在智能体中使用时，下面两条安装命令任选一条。

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

也可以用 GitHub CLI 2.90+ 把指定版本装到当前 Codex 项目。

```sh
gh skill install jsksjosk199-lang/readme-replay readme-replay@v0.12.0 --agent codex --scope project
```

在支持 Agent Skills 的工具中打开一个本地 Git 项目，可以这样说。

> 用 readme-replay 从这个 README 中找一条可独立运行的 Bash 或 PowerShell 示例。先列出确切命令、源文件行号和预期输出，等我同意再运行。然后对比 HEAD 和上一个发布标签，分别报告实际结果。

你也可以直接给出具体示例的 GitHub 行链接和预期输出。旧版里有唯一相同的代码块时会自动匹配。示例改过或重复出现时，可以同时给出旧版的行号。工具支持 Bash、PowerShell，以及带 `$ ` 提示符的 `console` 或 `shell-session` 终端示例。Windows 的 Bash 和终端示例使用 Git Bash。

使用 GitHub Copilot CLI、Codex 或 Claude Code 时，可以[加载插件并检查本机副本](docs/plugins.md#中文自检)。示例中两次命令都返回 0，安装自检还要识别哪次总数错了。

## 不只是体验：让自己的项目持续检查文档

**外部测试记录** · 测试者在 Ubuntu 24.04（WSL2）的 Codex CLI 中安装插件，复跑了 Bash Handbook 两个版本的同一段示例，输出均为预期的 `9`。[测试报告](https://github.com/jsksjosk199-lang/readme-replay/issues/1#issuecomment-7475410220) · [测试者在 Medium 上的分享（英文）](https://medium.com/@loga2480.g/exploring-readme-replay-through-interactive-testing-a8b5b8f0a87d)

**通过 3 项，测对了吗？** [切换两份实测结果](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=pilot)。两次都通过 3 项，[NEXUS 的验证器](https://github.com/zorsimovic/nexusagent-sdk/blob/9a571fc2a902c142bd3f97b3a5d5fd572dc39843/examples/stock-watch/PILOT.md#L19-L29)拦下了漏测的那一次。[维护者报告的 17 组本地验证](https://github.com/zorsimovic/nexusagent-sdk/pull/8)用到了提案中的命令、Replay 固定的命令摘要和测试汇总解析器。[托管对照](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/52868858780)在本仓库运行，[SDK 工作流](https://github.com/zorsimovic/nexusagent-sdk/pull/2)仍是草稿。

**真实项目对照** · 我们用 Readme Replay 复验了 [tulip 的 Python 示例](docs/python-examples.md#the-same-example-before-and-after-a-fix)。原版在 README 第 115 行找不到语料，补丁版用自带的合成数据成功输出了预测解释。

**自己试用** · 工具按 [MIT 许可](LICENSE)免费使用。[分享真实示例或试用反馈](https://github.com/jsksjosk199-lang/readme-replay/issues/2)。[贡献与本地测试指南](CONTRIBUTING.md)。

**需要协助接入？** [查看验收样例](docs/quickstart-ci-pilot.md#中文说明)，或[咨询一条 README 命令的付费接入服务](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml)。表单公开，请只用公开链接或模拟数据。

在你维护的项目中，选一条能本地运行、预期结果明确的 README 示例。审核并成功试跑后，用 v0.12.0 的 `workflow` 命令生成自动检查配置。将配置加入可信分支后，每次更新都会复跑示例。输出不符合预期时检查会失败，命令内容改变时需要重新审核。

> 用 readme-replay 检查我自己项目 README 中的一条自包含示例，先向我展示待运行的命令。经审核后试跑并检查预期结果，再生成可信 main 分支的持续检查配置。没有我的批准，不要写入工作流。

[接入步骤（英文）](docs/github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update) · [真实 Table Delta 项目接入试验（英文）](docs/adoption-example.md) · [提交实际使用需求和集成反馈](https://github.com/jsksjosk199-lang/readme-replay/issues/2)

**README 里写了 `npm test`？** [`--min-node-passes 1`](docs/github-actions.md#require-passing-node-tests) 能拦住汇总显示 0 项通过的情况。按名称筛选时，即使没选中任何测试，Node 也可能把文件算成 1 项通过。[对比两份都显示通过 1 项的报告](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=filter)。

**通过了 1 项，跑的是哪个包？** [切换两个 pnpm 筛选条件](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=pnpm)。两次都选中了包，但只有一次测了座位预订。[本地复验](docs/pnpm-filters.md#本地复验)。

仓库所有者的 AI 助手在 [gated-mcp 本地试跑记录](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7658764973)中报告，三次运行 `npm test` 都有 47 项通过，退出码均为 0。将最低通过数设为 1 或 47 时，Readme Replay 放行。故意调到 48 时，工具按预期报出 `node_check_failed`，退出码为 1。

生成配置时只输出 YAML，是否安装工作流由你决定。复跑没有沙箱隔离，运行前请审核项目改动和依赖。

## 批量检查文档命令和参数是否过时（不执行命令）

**中英文各有一条安装命令，参数也一样吗？** 把 `--scope project` 改成 `--scope user`，技能的安装范围就变了。在本仓库根目录用 Git 和 Python 3.10+ 核对已提交的中英文 README。

```sh
python examples/compare_readmes.py --command gh
```

这条命令核对参数和出现次数。担心“先预览再确认”被翻成“先确认再预览”，可以[在网页里试试三步示例](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=steps)，或用 `--steps` [按顺序核对已提交的文档](docs/compare-readmes.md#按顺序核对快速入门)。两种检查都能定位差异，不打印参数原文。

如果维护的是包含大量命令示例的 CLI 项目，可以用 `audit` 命令
从指定 Git 提交的 README 和网站 Markdown 中提取多条命令的参数，
再接入项目自己的命令解析器。参数失效时让 CI 检查失败，文档单独变更
也应触发该检查。整个过程不会执行说明书里的命令。

如果一条命令用行尾反斜杠把选项拆到多行，可以用
`audit --command curl --join-options --inventory-only` 提取缩进的选项，查看完整起止行号。
网址里遗漏引号、导致 `&` 拆开命令时，也会提示给整个网址加引号。

[找出前面带环境变量赋值的命令](docs/command-audit.md#仅看命令位置)。v0.12.0 源码和单文件包均支持 `locations`，按文件列出行号，省略命令参数和变量赋值。

在源码仓库里运行 `python examples/check_cli_docs.py`，用真实解析器核对三份指南。参数写错时会报告文件和行号。[看 15 条命令的实测结果](docs/command-audit.md#一条命令检查文档参数)。

[使用方式与参数解析器接入规范（英文）](docs/command-audit.md) ·
[whyshelf #293 的本机实测与补丁](examples/whyshelf-293/README.md#中文说明)。原生 Rust 解析器接受了 26 条命令，也拦住了故意写错的参数。

清单会列出工具识别到的参数。要判断参数是否有效，需接入解析器。要检查实际输出，请先审核示例，再用 `run` 复跑。

## 预览功能：检查 README 中的独立 Python 示例

v0.12.0 提供可选的 `--python-example` 模式。先审核一段独立的
`python` 或 `py` 代码块，再从指定提交的新副本里运行。提交缺少模块时，
环境中的旧版也可能让示例通过。可先[核对导入来源](docs/python-examples.md#核对导入来源)。
有输出时检查预期文字。没有输出时可选 `--exit-only`，只检查是否正常退出。
示例内的断言会执行，写在注释里的预期值不会自动参与检查。

**doctest 把代码块末尾的反引号当成输出了？** [试跑两条 `>>>` 提示符](docs/python-prompts.md#中文试跑)。用 `--min-doctests 2` 检查是否漏跑或输出有误。

[Python 示例接入指南（英文）](docs/python-examples.md) ·
[针对 labalias #6 公开需求准备的接入方案（英文）](examples/labalias-6/README.md)。
这份方案供维护者审核，尚未确认对方采用。v0.12.0 单文件包和源码命令行都支持 Python 示例。工作流生成器和 Action 仍只支持 Shell 示例。

## 单文件试跑

![同一条快速开始命令在旧提交退出码为 2，修复后的提交通过，匹配预期输出 total=3。](docs/replay-result.png)

下载 [readme-replay.pyz](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz)，在下载目录运行以下命令。试跑可以离线完成，需要上文列出的 Python、Git 和 Shell。

```sh
python readme-replay.pyz demo
```

[v0.12.0 单文件包](https://github.com/jsksjosk199-lang/readme-replay/releases/tag/v0.12.0) 包含 `inspect`、`run`、`workflow`、`audit` 和 `locations`。用 `python readme-replay.pyz audit --help` 查看参数。部分系统需要把 `python` 换成 `python3`。

v0.12.0 下载文件的 SHA-256 为 `e72a7428473416cb1bbb1a57e2d17323645cdae6474be82002d62110a3d0b39f`。

**一次运行想查两段输出？** 用 `--expect-all '["ready","total=3"]'` 替换原来的 `--expect`。如果命令只打印了 `ready`，即便退出码为 0，报告也会指出缺少第 2 项。两段文字出现的先后顺序不限。[命令行和 GitHub Actions 示例](docs/github-actions.md#check-several-literals-in-one-run)

[切换四份链接报告](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=links#try-output)。四次都退出 0，只有一份同时满足两项预期。选择[还原指南并保留断链](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=links&report=both#try-output)，看两项为什么都失败。[查看 Starter 的四组测试](https://github.com/DioExodus99/codex-oss-starter/blob/e68bce716c635698994bc65468dae89a8faa60ce/test_bundle.py#L171-L199)。

每次只选一种检查方式。重复传入 `--expect`、`--expect-all` 或 `--min-node-passes`，工具会在运行命令或生成 YAML 前报错，退出码为 2。

如果想自行构建，可在包含发行标签的可信 Git 克隆中运行 `python examples/build-demo-bundle.py v0.12.0 readme-replay-local.pyz`。请使用尚不存在的输出文件名。

## 试跑样例

检出本仓库，或下载并解压[源码 ZIP](https://github.com/jsksjosk199-lang/readme-replay/archive/refs/tags/v0.12.0.zip)，然后在项目目录运行。

```sh
python examples/demo.py
```

如果本机用 `python3` 启动 Python，请替换命令里的 `python`。脚本会创建一个临时的小项目。旧提交不支持文档里的参数，修复后的提交支持。样例以同一个代码块分别运行，验证旧版报错、新版命中 `total=3`。完成后自动清理临时目录。

另一组 Bash Handbook 的算术示例在两个提交里行号不同，两次都通过。 [算术示例复跑记录](docs/field-test.md#an-unchanged-example-moved-to-new-lines)

用自己的仓库时，可以用 `inspect --save-review replay-review.json` 保存待执行命令和对应提交，审核后把文件交给 `run --review replay-review.json`。运行前会重新从 Git 核对两份命令。 [完整命令示例](README.md#run-without-an-agent)

**预期输出什么时候确定？** 审核记录固定提交和命令，预期文字在复跑时另传。`--expect 0.3.4` 也会匹配 `0.3.40`。核对发布版本时，应当解析版本字段并比较是否相等。要固定团队的验收条件，可以把公开的期望值随工作流提交审查。[同一份记录的三次对照](docs/github-actions.md#one-saved-review-three-expectations)

需要把结果贴进 PR 时，给 `run` 加 `--format markdown`。指定包含提交的 `--github-repo OWNER/REPO` 后，可以从表格点到对应提交里的 README 原文。 [导出命令](README.md#share-the-result-in-a-pr) · [真实报告示例](docs/field-test.md#a-one-character-documentation-fix)

执行前检查选中的代码块、依赖和副作用。终端示例会列出每一条待执行命令的文档行号。每条 `$ ` 命令需要在单行内写完，多行命令使用 Bash 代码块。每次测试从仓库根目录和临时 Home 开始，仍可访问本机文件和网络。 [命令行用法和报告字段](README.md#run-without-an-agent)

RepoReady 维护者用项目里的行内命令试了网页，建议增加[改写前后对照](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh&case=inline)，并[回来确认了效果](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-8194658274)。对方说明两次试用都有 AI 辅助，未执行命令。

开源许可为 [MIT](LICENSE)。
