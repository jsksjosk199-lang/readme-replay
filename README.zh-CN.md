# Readme Replay

**换一份干净的检出，你的 README 还能照着跑吗？**

Readme Replay 从两个 Git 提交各自的 README 中取出选定的快速开始代码块，在独立的临时检出中运行，记录实际退出码、是否匹配预期输出，以及故障所在的文档行。

[English](README.md) · [样例报告](examples/sample-report.json)

![同一条快速开始命令在旧提交退出码为 2，修复后的提交通过，匹配预期输出 total=3。](docs/replay-result.png)

## 安装

```sh
npx skills add jsksjosk199-lang/readme-replay --skill readme-replay
```

在支持 Agent Skills 的工具中打开一个本地 Git 项目，然后说：

> 用 readme-replay 检查上一个发布标签和 HEAD 中 README 的「Quick start」。预期 stdout 含有 `total=3`，请告诉我示例命令是否变化，以及旧版出错的位置。

把 `total=3` 换成你项目里可以观察到的成功输出。需要 Git 2.31+、Python 3.10+ 和 Bash 或 PowerShell 7.4+。Windows 的 Bash 代码块使用 Git Bash。

## 试跑样例

检出本仓库后运行：

```sh
python examples/demo.py
```

如果本机用 `python3` 启动 Python，请替换命令里的 `python`。脚本会创建一个临时的小项目。旧提交不支持文档里的参数，修复后的提交支持。样例以同一个代码块分别运行，验证旧版报错、新版命中 `total=3`。完成后自动清理临时目录。

执行前检查选中的代码块、依赖和副作用。每次测试从仓库根目录和临时 Home 开始，仍可访问本机文件和网络。适合可信本地项目中可以独立结束的 Bash 或 PowerShell 示例。命令行用法和报告字段见英文说明。 [查看英文说明](README.md#run-without-an-agent)

开源许可为 [MIT](LICENSE)。
