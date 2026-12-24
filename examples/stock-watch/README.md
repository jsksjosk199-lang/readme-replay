# What if one of the three Stock Watch checks stops running?

[Stock Watch's public pilot](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/PILOT.md#L5-L17) promises three checks. I tried the same documented command twice with Node 24, changing just one test declaration to `test.skip` in a disposable copy. Node exited 0 both times.

| Source | Passed | Failed | Skipped | Node exit | Replay with a minimum of 3 |
| --- | ---: | ---: | ---: | ---: | --- |
| SDK `7c738b4` | 3 | 0 | 0 | 0 | Pass |
| Temporary copy with the reordering test skipped | 2 | 0 | 1 | 0 | Reject |

The second row is an intentionally introduced control. The upstream revision passes all three tests. A count can miss a replacement test, so keep the native assertions and review what each test covers.

## Reproduce the comparison

Review [the test](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/pilot.test.mjs), [its implementation](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/check.mjs), and [the control](control.py) before running. The example uses the bundled synthetic CSV files and local mode. Run only trusted code. A fresh checkout has access to the host.

From this Readme Replay revision, with Python 3.12, Bash, Git and Node 24 on PATH, pass the path to an SDK checkout at `7c738b414db59f72e1356e3870a21edcb35861ce`.

```sh
python examples/stock-watch/control.py ../nexusagent-sdk
```

The script checks the original first. It commits one change in a temporary clone, repeats the exact same Markdown block and checks for the specific rejection. It leaves the original checkout alone. The [experiment workflow](../../.github/workflows/stock-watch-validation.yml) runs in the Readme Replay repository and also exercises the pinned Action on the original SDK.

## Review a recurring check

[stock-watch.yml](stock-watch.yml) is an **inactive proposal** for SDK maintainers. It checks only the real pilot on trusted pushes. Its `main` branch is a placeholder pending maintainer confirmation. The demonstration's deliberate skip belongs only in the experiment.

1. Confirm the trusted branch, GitHub-hosted Ubuntu runner, Node 24 and the pinned actions are allowed. Review current changes to the command, tests and imports. The digest covers just the command.
2. If approved, add the file under `.github/workflows/stock-watch.yml` in the SDK using the project's review process. Leave the check optional initially. It requests read access to contents, disables persisted checkout credentials and has no PR trigger.
3. Verify the first push reports three passes. A change to the Markdown command requires fresh review. Remove the workflow through the normal review process to stop future runs.

This is a compatibility experiment by the Readme Replay maintainer, prepared with Codex. Only the SDK maintainers can confirm adoption.
