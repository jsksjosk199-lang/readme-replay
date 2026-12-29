# Install Readme Replay as a plugin

[中文自检](#中文自检) · [Check an installed copy](#check-an-installed-copy)

Choose one method per client so the skill appears once. Review the source before running it. The check below uses Git 2.31+, Python 3.10+ and Bash or PowerShell 7.4+. It needs no model, API key or existing project data.

## GitHub Copilot CLI

From a checkout of this repository containing [plugin.json](../plugin.json), test discovery for one invocation at a time. The `--plugin-dir` option is temporary.

```sh
copilot --plugin-dir . plugin list --json
copilot --plugin-dir . skill list --json
python examples/check_install.py skills/readme-replay
```

Look for one enabled `readme-replay` plugin and one skill from that plugin. For a session with the skill, start `copilot --plugin-dir .` in the checkout. The helper uses the same [skill directory](../skills/readme-replay/) as the preview.

For a project-scoped copy instead, run the following from a **separate Git project**, with this checkout next to it under the name `readme-replay`. Review the local source first. [GitHub CLI](https://cli.github.com/manual/gh_skill_install) 2.101.0 wrote the skill under `.agents/skills` in our test.

```sh
gh skill install --from-local ../readme-replay readme-replay --agent github-copilot --scope project
copilot skill list --json
python ../readme-replay/examples/check_install.py .agents/skills/readme-replay
```

If your client shows another path, inspect that folder and use the one containing `SKILL.md` and `scripts/`. [GitHub documents the project skill directories](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-skills).

## Codex

```sh
codex plugin marketplace add jsksjosk199-lang/readme-replay
codex plugin add readme-replay@readme-replay-tools
codex plugin list --marketplace readme-replay-tools
```

In a new session, ask Codex to use Readme Replay with a GitHub README line link or a local file and line number.

## Claude Code

```sh
claude plugin marketplace add jsksjosk199-lang/readme-replay
claude plugin install readme-replay@readme-replay-tools
claude plugin list
```

In a new session, use `/readme-replay:readme-replay` with a README example to check. The clients use the same [skill](../skills/readme-replay/SKILL.md) and runner.

## Check an installed copy

In a trusted checkout of the matching version, pass the installed skill directory to [check_install.py](../examples/check_install.py). The script checks both Python helpers against that checkout before using the installed runner. It builds a temporary repository with a README and a result file. The same command moves from line 4 to line 6 while the total changes from `total=0` to `total=3`. Both commands exit 0.

```text
fix: line 4 -> 6, command exits 0/0, Replay exits 0
regression: line 6 -> 4, command exits 0/0, Replay exits 1
```

The reverse run must reject the old total. The **check script itself exits 0** only when both comparisons behave as shown. This tests the runner and its files. Model selection of a skill is a separate question. [Share a result or a blocker](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml) using only your client version and the two result lines. Omit local paths.

## 中文自检

先核实仓库来源，查看[自检脚本](../examples/check_install.py)和[执行器](../skills/readme-replay/scripts/replay.py)。在含有 `plugin.json` 的仓库根目录，按上面的 [Copilot CLI 步骤](#github-copilot-cli)临时加载，也可以用下列命令检查仓库中的副本。

```sh
python examples/check_install.py skills/readme-replay
```

检查已安装副本时，把最后一个参数换成包含 `SKILL.md` 与 `scripts/` 的目录。脚本会先与当前仓库对照两个 Python 文件。请使用同版本的可信副本。

脚本会新建临时 Git 仓库，只读取虚构总数。正向测试从第 4 行追到第 6 行，预期返回 0。反向测试应拦住旧总数，预期返回 1。两组都符合预期时，自检脚本最终返回 0。无需启动模型或提供个人项目。检查自己的实际命令时，先审阅代码和依赖，执行环境可以访问本机文件与网络。

## Verified installations

We tested the 0.11.0 runner on Windows with a local checkout and temporary client settings. In each row the check ran the **installed** scripts and verified both the fix and the regression. The two-prompt transcript also passed in each installed copy. These installation checks did not call a model.

| Client | Local installation checked | Fix / regression exit codes |
| --- | --- | --- |
| GitHub Copilot CLI 1.0.129 | Plugin copied to a temporary client home | 0 / 1 |
| GitHub CLI 2.101.0 | Project skill discovered by Copilot CLI | 0 / 1 |
| Codex CLI 0.155.1 | Local marketplace plugin | 0 / 1 |
| Claude Code 2.1.261 | Local marketplace plugin | 0 / 1 |

The v0.11.0 tag includes the standard manifest and installation check. Copilot CLI 1.0.129 warns that direct plugin installs are deprecated, so the instructions above use temporary discovery or a project skill.

### Earlier public release check

Codex CLI 0.155.1 and Claude Code 2.1.261 both installed v0.8.0 from the public GitHub repository on Windows, Ubuntu, and Intel macOS. The installed scripts replayed the Bash Handbook example. [Ubuntu and Intel macOS run](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/47024454474)

For a hands-on check inside an interactive agent session, see [issue #1](https://github.com/jsksjosk199-lang/readme-replay/issues/1).
