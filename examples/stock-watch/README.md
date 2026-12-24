# What if one of the three Stock Watch checks stops running?

[Stock Watch's public pilot](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/PILOT.md#L5-L17) requires three specific checks. The [maintainer asked](https://github.com/zorsimovic/nexusagent-sdk/issues/1#issuecomment-8038604275) what happens if an unrelated pass takes the place of a required case. Node 24 exited 0 for every row below.

| Source | Passed | Skipped | Replay minimum 3 | Named cases |
| --- | ---: | ---: | --- | --- |
| SDK `7c738b4` | 3 | 0 | Pass | Pass |
| Skip reordering | 2 | 1 | Reject | Reject |
| Skip reordering + unrelated pass | 3 | 1 | Pass | Reject |
| Skip the 10/0 case + unrelated pass | 3 | 1 | Pass | Reject |
| Skip the 70/1 case + unrelated pass | 3 | 1 | Pass | Reject |
| Rename one required test | 3 | 0 | Pass | Reject |
| Keep all three + unrelated pass | 4 | 0 | Pass | Pass |

The first row uses the published SDK. The other six rows are deliberate changes in a disposable clone.

The proposed job runs the deterministic pilot twice at the same Git revision. First, Readme Replay checks the reviewed Markdown command and its minimum pass count. Then a short independent check uses [Node test events](https://nodejs.org/docs/latest-v24.x/api/test.html#event-testpass) to require exactly one completed, non-skipped, non-todo pass for each top-level name in the pilot file. This second check is specific to this workflow. The CLI still checks counts.

The native assertions verify the decisions. Reordering yields `pass`. Missing C05 at limits 10/0 yields `review` with an inner code of 2, which is a successful test. At 70/1 the same change yields `pass`. Review the test bodies on updates because a name can survive a weakened assertion. Update the required names when intentionally renaming tests.

## Reproduce the comparison

Review [the test](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/pilot.test.mjs), [its implementation](https://github.com/zorsimovic/nexusagent-sdk/blob/7c738b414db59f72e1356e3870a21edcb35861ce/examples/stock-watch/check.mjs), and [the control](control.py) before running. The example uses the bundled synthetic CSV files and local mode. Run only trusted code. A fresh checkout has access to the host.

From this Readme Replay revision, with Python 3.12, Bash, Git and Node 24 on PATH, pass the path to an SDK checkout at `7c738b414db59f72e1356e3870a21edcb35861ce`.

```sh
python examples/stock-watch/control.py ../nexusagent-sdk
```

The script checks both rules independently on every row and leaves the original checkout alone. The [experiment workflow](../../.github/workflows/stock-watch-validation.yml) runs in the Readme Replay repository and also exercises the pinned Action and named check on the original SDK.

## Review a recurring check

[stock-watch.yml](stock-watch.yml) is an **inactive proposal** for SDK maintainers. It checks only the real pilot on trusted pushes. Its `main` branch is a placeholder pending maintainer confirmation. The demonstration's deliberate skip belongs only in the experiment.

1. Confirm the trusted branch, GitHub-hosted Ubuntu runner, Node 24 and the pinned actions are allowed. Review current changes to the command, tests and imports. The digest covers just the command.
2. If approved, add the file under `.github/workflows/stock-watch.yml` in the SDK using the project's review process. Leave the check optional initially. It requests read access to contents, disables persisted checkout credentials and has no PR trigger.
3. Verify the first push reports three passes. A change to the Markdown command requires fresh review. Remove the workflow through the normal review process to stop future runs.

This is a compatibility experiment by the Readme Replay maintainer, prepared with Codex. Only the SDK maintainers can confirm adoption.
