# Three passing tests can hide a skipped Stock Watch case

This experiment runs in the Readme Replay repository. It exercises the
[Stock Watch proposal](https://github.com/zorsimovic/nexusagent-sdk/pull/2)
against a fixed public SDK revision, using only its synthetic fixtures.
The SDK maintainers decide whether to enable their own workflow.

## What the two steps catch

| Change in the disposable checkout | Node passes | Replay | Required cases completed | SDK |
| --- | ---: | --- | ---: | --- |
| [SDK at 1049681](https://github.com/zorsimovic/nexusagent-sdk/tree/1049681a73025caf9e827b195e29ef9bbb721439/examples/stock-watch) | 3 | Pass | 3/3 | Pass |
| Skip reordering and add one unrelated pass | 3 | Pass | 2/3 | Hold |
| Skip two required tests and add two unrelated passes | 3 | Pass | 1/3 | Hold |
| Keep all three and add one unrelated skip | 3 | Pass | 3/3 | Hold |
| Change only the command in the guide | — | Digest mismatch before execution | 3/3 | Pass |

1. The [pinned Replay action](https://github.com/jsksjosk199-lang/readme-replay/tree/7f14c41b935c367214a11dfcf3aeaae3a51633a9) locates the command in [PILOT.md](https://github.com/zorsimovic/nexusagent-sdk/blob/1049681a73025caf9e827b195e29ef9bbb721439/examples/stock-watch/PILOT.md#L14-L17), checks its reviewed digest and requires three passing Node tests.
2. The [SDK verifier](https://github.com/zorsimovic/nexusagent-sdk/blob/1049681a73025caf9e827b195e29ef9bbb721439/examples/stock-watch/verify-pilot.mjs) checks the three specific cases. The [receipt fix](https://github.com/zorsimovic/nexusagent-sdk/pull/8) keeps skipped and TODO cases out of the completed count. An unrelated skip still holds the pilot, even when all three named cases completed.

The [experiment](../../.github/workflows/stock-watch-validation.yml) runs
the pinned Action and the SDK verifier on the original fixture. The
[control script](control.py) checks both outcomes independently on 17
inputs, using the runner from that same Action revision. The script
evaluates the verifier even when Replay stops so both columns are visible.
The proposed workflow stops when the first step fails.

The command digest does not cover the implementation. Review changes to
the fixtures, assertions and imports as well. The SDK's native tests
remain the authority for its inventory rules.

## Reproduce locally

Review the files before running them. Use full Git checkouts of this
experiment and the SDK, Python 3.12, Git, Bash and Node 24. Check out
the SDK at `1049681a73025caf9e827b195e29ef9bbb721439`. Run from the
root of the Readme Replay experiment checkout.

```sh
python examples/stock-watch/control.py ../nexusagent-sdk
```

Only the unmodified SDK and the case with all three required tests plus
an extra passing test should pass both checks. Temporary commits stay
inside the disposable clone. No account, API key or live report is needed.

[stock-watch.yml](stock-watch.yml) is a copy of the file under review in
[the draft at c1c173a](https://github.com/jsksjosk199-lang/nexusagent-sdk/blob/c1c173aa5c1d15d8370a42c45db4841d0b154c08/.github/workflows/stock-watch.yml).
Its review comment records an earlier revision. The documented command
and digest are unchanged. The experiment additionally checks out the
SDK and runs the controls. The [earlier seven-case comparison](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/51620522219)
predates the native verifier.

Prepared and tested by the Readme Replay maintainer with OpenAI Codex.
