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

## When two runs both have a B

[Try the two-run example](https://jsksjosk199-lang.github.io/readme-replay/?case=runs#try-output). One command prints two final records. Does retry B in **run R2** pass?

```text
R1/B status=ready total=3 items
R2/B status=failed total=3 items
```

Only R1/B passes. Adding the text `R2/B` to the list of required strings would still pass the whole-output check. Use the pair of IDs to pick the record before checking its fields.

## Put the assertion in the project test

Choose the ID from the operation you are testing. If several jobs share a log, select the run first. For each attempt, use its final structured record. If the program emits multiple events, identify the terminal event according to its protocol. Interleaved lines can arrive out of order.

This Python example expects parsed final records with string IDs. It requires exactly one record for the requested pair and an integer count.

```python
def ready_with_three(final_records, run_id, attempt_id):
    matches = [
        r for r in final_records
        if (r["run"], r["attempt"]) == (run_id, attempt_id)
    ]
    if len(matches) != 1:
        return False
    record = matches[0]
    return (
        record["status"] == "ready"
        and type(record["total"]) is int
        and record["total"] == 3
    )


rows = [
    {"run": "R1", "attempt": "B", "status": "ready", "total": 3},
    {"run": "R2", "attempt": "B", "status": "failed", "total": 3},
]
assert ready_with_three(rows, "R1", "B")
assert not ready_with_three(rows, "R2", "B")
assert not ready_with_three(rows[:1], "R2", "B")  # Missing
assert not ready_with_three(rows + rows, "R1", "B")  # Duplicate
```

In a real check, use an explicit exit code. Python can skip `assert` under optimization. With the records above this check should **exit 1** without printing a marker.

```python
if not ready_with_three(rows, "R2", "B"):
    raise SystemExit(1)
print("attempt-check-ok")
```

For a passing control, insert `rows[1]["status"] = "ready"` immediately before the `if` line. Run the reviewed test command with `--expect attempt-check-ok`. If any completed attempt in R2 is acceptable, apply the same rule to each attempt ID in R2 and accept when one qualifies.

The browser compares records only for the built-in cases. Pasting custom text returns to whole-output matching. The CLI does not parse IDs or group log records.

## 中文说明

如果要求重试 B 成功，就要先按本次运行和尝试 ID 找出 B 唯一的最终记录，再检查状态和数量。A 的状态与 B 的数量不能拼成一次成功。如果只要求任意一次成功，也要在同一条最终记录里同时检查两项。

[试试两轮都叫 B 的例子](https://jsksjosk199-lang.github.io/readme-replay/?lang=zh&case=runs#try-output)。第一轮的 B 成功，第二轮的 B 失败。即便加上字符串 `R2/B`，整份日志里仍能找到全部文字。上面的 Python 示例先用运行 ID 和尝试 ID 选出唯一记录，再核对状态和数量。顺序运行两段代码应返回 1。在第二段的 `if` 前加上 `rows[1]["status"] = "ready"`，才会输出 `attempt-check-ok`。网页只对内置数据演示逐条判断。命令行的 `--expect-all` 仍按整份标准输出匹配。

## Where the examples came from

DeepNeuron [described the reused ID case](https://github.com/agentskills/agentskills/discussions/739#discussioncomment-20750681). Open Recursion turned the three original cases into [regression tests for its own checker](https://github.com/DeepNeuron/open-recursion/blob/bad18ee004057616d916562af5ca0a5006717220/tests/test_evidence_binding_skill.py#L50-L86).

[Original question from DeepNeuron](https://github.com/agentskills/agentskills/discussions/739#discussioncomment-20747285) · [How Replay checks multiple strings](github-actions.md#check-several-literals-in-one-run)
