# labalias #6: an optional README Python-example check

**Status: historical proposal, not adopted or endorsed by labalias.**
On December 8, 2026, labalias merged
[its native pytest solution in PR #7](https://github.com/adityasinghnx/labalias/pull/7)
and closed the request. For one simple execution check, that is a smaller
solution. We stopped pursuing this integration and made no changes to the
upstream repository. The following is retained as an example of Python-mode
review and comparison, not a customer case.

## The actual public request

[labalias issue #6](https://github.com/adityasinghnx/labalias/issues/6) requests
a test or CI doctest step that executes the README Python examples. The
[README at b4ce09b](https://github.com/adityasinghnx/labalias/blob/b4ce09bd83bbeaeeef966200fe102c2211cd2144/README.md#L30-L47)
has one standalone Python fence in the **Use** section. The example is silent:
its comments describe results, rather than printing or asserting them.

That request motivated the optional Python mode in Readme Replay. It can check
the exact fenced example against the code in each selected Git commit, rather
than a separately maintained copy of the documentation.

## What was checked

| Evidence | Result |
| --- | --- |
| Upstream commit | `b4ce09bd83bbeaeeef966200fe102c2211cd2144` |
| README Git blob | `a23eb3febde24328010139ff913393b3077ee00e` |
| Selected source lines | 31–46, heading `Use`, Python block 1 |
| Review digest | `6919dc2bf1824032e774bd1686bac9d264306f01d0c1ae89039a674679c4c590` |
| Inspection and Python syntax compilation | Passed, without running the example |
| Runtime regression tests of Python mode | Passed using our own dependency-free fixture; the broken revision fails and fixed revision passes |
| Execution inside the actual labalias project | **Not performed**; the project adopted its own native test |

We verified a read-only copy of the README against the upstream blob ID. The
inspection was performed on a local Markdown-only snapshot; it was **not** a
checkout of the complete upstream code. We did not execute labalias, install
packages or access patient data. No codes, unit factors or clinical claims are
added or assessed by this integration.

## Try it in a trusted checkout

The preview requires the new Python-capable Readme Replay **source** CLI,
checked out at a reviewed commit, and the host Python interpreter. Labalias
uses the standard `src/` layout and declares no runtime dependencies at the
reviewed upstream revision. Use your normal trusted Python environment.

Replace TOOL with the path to that Readme Replay checkout and LABALIAS with
the path to your own labalias checkout.

```text
python TOOL/skills/readme-replay/scripts/replay.py inspect --repo LABALIAS --ref b4ce09bd83bbeaeeef966200fe102c2211cd2144 --python-example --heading Use --block 1 --save-review labalias-review.json
python TOOL/skills/readme-replay/scripts/replay.py run --repo LABALIAS --review labalias-review.json --exit-only --format markdown --github-repo adityasinghnx/labalias
```

Review the saved example and trusted project first; this runs real code
without a sandbox. The first command only inspects. The second checks exit 0
and reports exceptions, including the README line when available. It does
not validate medical data or the expected values in comments. For value
checks, keep labalias's native tests or add explicit assertions to the docs.

If useful, adapt [the proposed CI workflow](trusted-branch-ci.yml) after
verifying the result. It pins the Python-capable source to
[`da14d14`](https://github.com/jsksjosk199-lang/readme-replay/commit/da14d14cba368243cb9b7644289834eb3ab5e604);
review that commit before enabling it. The [feature PR #5's tests](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/47974550117)
passed on Linux, macOS and Windows. Review the digest again
if the documented example changes; do not automatically accept new text.
Use a trusted branch, no secrets, and read-only permissions. No dependencies
are fetched or installed by the runner.

## Scope for other projects

Use the [Python-mode guide](../../docs/python-examples.md) when pinned
before/after evidence is useful. Ordinary native unit tests may be the best
choice otherwise. No external adoption, payment, or endorsement is assumed
from this example.
