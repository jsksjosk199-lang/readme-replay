# Check one attempt when an example retries

[Try three outputs in your browser](https://jsksjosk199-lang.github.io/readme-replay/?case=attempts#try-output) · [中文示例](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=attempts#try-output)

Suppose the README promises that retry B finished ready with 3 items. The command exits 0 and prints two final records.

```text
A status=ready total=30 items
B status=failed total=3 items
```

Readme Replay v0.10.0 finds both strings in `--expect-all '["status=ready","total=3 items"]'`. A supplied the status, B supplied the count. Even adding the literal `B` would leave the other matches free to come from A.

| Final records, in order | Whole output contains both strings | Some attempt qualifies | B qualifies |
| --- | --- | --- | --- |
| A ready with 30, B failed with 3 | Yes | No | No |
| A ready with 3, B failed with 30 | Yes | Yes | No |
| A ready with 30, B ready with 3 | Yes | Yes | Yes |

## Put the assertion in the project test

Choose the ID from the operation you are testing. If several jobs share a log, select the run first. For each attempt, use its final structured record. If the program emits multiple events, identify the terminal event according to its protocol. Interleaved lines can arrive out of order.

Here is a Python check for a list of already parsed final records from one run. It requires exactly one record for the requested ID and an integer count.

```python
def ready_with_three(final_records, attempt_id):
    matches = [r for r in final_records if r["attempt"] == attempt_id]
    if len(matches) != 1:
        return False
    record = matches[0]
    return (
        record["status"] == "ready"
        and type(record["total"]) is int
        and record["total"] == 3
    )


rows = [
    {"attempt": "A", "status": "ready", "total": 30},
    {"attempt": "B", "status": "failed", "total": 3},
]
assert not ready_with_three(rows, "B")
assert ready_with_three([{"attempt": "B", "status": "ready", "total": 3}], "B")
```

In a real check, exit nonzero if the selected record is missing, ambiguous or wrong. Print a stable public marker such as `attempt-check-ok` only after the check succeeds. Replay can then run the reviewed test command and look for that marker with `--expect attempt-check-ok`. If any completed attempt is acceptable, apply the same rule to each ID and accept when one qualifies.

The browser illustrates these three fixed cases. Pasting custom text returns to whole-output matching. The CLI does not parse attempt IDs or automatically group log records.

## 中文说明

如果要求重试 B 成功，就要先按本次运行和尝试 ID 找出 B 唯一的最终记录，再检查状态和数量。A 的状态与 B 的数量不能拼成一次成功。如果只要求任意一次成功，也要在同一条最终记录里同时检查两项。

示例中的两段文字都能在整份输出里找到。即便再加上字符串 `B`，也无法限制其他文字来自哪一次尝试。建议让项目测试负责解析和判断，失败时返回非零退出码，通过后再输出固定标记。网页只对三组内置数据演示逐次判断。命令行的 `--expect-all` 仍按整份标准输出匹配。

[Original question from DeepNeuron](https://github.com/agentskills/agentskills/discussions/739#discussioncomment-20747285) · [How Replay checks multiple strings](github-actions.md#check-several-literals-in-one-run)
