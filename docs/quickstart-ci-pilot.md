# One README command checked before release

[中文说明](#中文说明) · [Free setup guide](github-actions.md) · [Public project inquiry](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml)

If a customer copied your first command after an upgrade, what would prove it worked? Pick one command and one result your team can check. Readme Replay is free under the [MIT license](../LICENSE). Hands-on setup is optional.

## What a check catches

Our local Node 24 test project ran `npm test` with three different test counts. The command exited 0 every time. Watching for the text `fail 0` alone missed the empty run.

| Tests passed | Looking for `fail 0` | Requiring at least one pass and no failures or cancellations |
| ---: | --- | --- |
| 47 | Pass | Pass |
| 0 | Pass | **Blocked** |
| 48 | Pass | Pass |

This is a controlled test in our own project. [See the Node check and its limits](github-actions.md#require-passing-node-tests) or [see a CSV example that caught a wrong result](adoption-example.md). If a drop from 47 passes to 1 would also be a problem, choose the higher minimum. A count alone cannot tell you which tests ran.

## What a small paid setup can cover

| Scope | How your team can verify the work |
| --- | --- |
| One repository, one reviewed example, one runner | Agree on the expected output and a safe way to simulate a regression. |
| A proposed GitHub Actions workflow | Review the change and decide whether to merge it. Start on a trusted branch. |
| A passing run and a controlled failure | Repeat both checks and see the command location and outcome in the report. |
| A short handoff note | Rerun, update the approved example or disable the check without our help. |

Use a self-contained shell example or discuss the [Python preview](python-examples.md). If only flags and arguments matter, consider a [parser-only check](command-audit.md) with your existing validator. The runner can access the host and network. Review the project and the commands it calls. Keep secrets, production access, privileged workflows and untrusted contributions out of the pilot.

## Discuss your example

[Open the public collaboration form](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml) and choose **README and CI**. Share a public link to the example or use synthetic data. If you check it by hand, tell us how often and what happens when it breaks.

**Sample request**

> Our Node 24 project runs `npm test` before releases. The check should fail if no tests run and pass when the suite grows and all tests pass. We currently check the output by hand. We'd like to discuss setup for one Ubuntu runner.

Mention whether you need advice or want to discuss paid setup. Scope, price and timing require separate agreement before paid work starts. Keep private source, credentials, contact details and sensitive logs out of public issues. For product feedback, use [the trial discussion](https://github.com/jsksjosk199-lang/readme-replay/issues/2).

## 中文说明

**先选一条客户照着说明书操作时最容易出错的命令。** 比如上面的自测项目，47 项测试全部通过、一个测试也没找到、48 项全部通过，三次运行都显示正常退出。加入“至少一项通过，且没有失败或取消”的条件后，第二次才会报错。这是我们自己做的演示。

工具可以[免费自行接入](github-actions.md)。需要协助时，可先讨论一个仓库、一条命令、一个运行环境。拟交付内容包括可审核的自动检查配置、一次正常运行和一次模拟出错的报告，以及复跑、修改和停用说明。验收时，你的团队应当能独立复现两种结果。

[在公开合作表单里选择“文档和持续集成”](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml)，说明运行环境、预期结果，以及哪种错误最容易漏掉。可用模拟数据，请勿填写私有代码、联系方式、密钥或敏感日志。是否付费、范围、价格和时间另行协商，提交表单不会产生费用。
