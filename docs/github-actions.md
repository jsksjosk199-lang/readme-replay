# Check a quickstart in GitHub Actions

The Action uses the same runner as the Agent Skill. Use it on reviewed commits in your own repository.

## Keep a reviewed example working on every trusted update

Generate a proposed workflow with the [v0.12.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.12.0/readme-replay.pyz) or the source CLI. For the download, replace `PATH_TO_REPLAY/replay.py` or `skills/readme-replay/scripts/replay.py` below with the path to `readme-replay.pyz`. The v0.12.0 generator pins the v0.8.0 Action for single-literal checks and a [separate revision for Node tests](#require-passing-node-tests).

1. Choose one short, deterministic example with no secrets, privileged steps, services, or network requirements. Identify a real success string from its documentation or expected behavior.
2. Inspect a single commit of your trusted local project. Review the commands, the project files they invoke, and their side effects. Run the reviewed example and confirm the result before setting up a recurring check.

```text
python PATH_TO_REPLAY/replay.py inspect --repo PROJECT --line 12 --save-review replay-review.json
python PATH_TO_REPLAY/replay.py run --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT"
```

Replace the paths, line number, and expected text. You can use an exact heading and `--block` instead of a line. Keep the review file local. Where possible, the generator converts the line selection to a unique enclosing heading and a fence ordinal, so adding unrelated lines before the example does not require changing the workflow.

3. Choose one branch that contains only project changes you trust and review. Generate the proposal to a new file (do not overwrite an existing workflow).

```text
python PATH_TO_REPLAY/replay.py workflow --repo PROJECT --review replay-review.json --expect "EXPECTED_TEXT" --branch main > readme-replay-proposed.yml
```

The command only prints YAML. Review it, then add it as a new `.github/workflows/readme-replay.yml` in the project if you approve. It pins the existing Action and setup steps by immutable commits, uses a hosted Ubuntu runner with read-only repository permissions, disables persisted checkout credentials, and runs on pushes to the one explicitly chosen branch. GitHub supplies the new commit ID on each push.

| What changes? | What the check does |
| --- | --- |
| The command exits 0 and stdout contains the required text | The literal check passes, even if other fields are wrong. |
| The command exits nonzero or omits the required text, even though the README did not change | Fails the check and records a report. |
| A documented command changes, or the selector no longer identifies the reviewed block | Refuses to execute the unapproved block. Inspect again and update the reviewed digest/selector deliberately. |

The expectation is a public literal substring, not an assertion about all of stdout. The digest only covers the reviewed fence; scripts and dependencies it calls can change too. A reviewed branch is not a sandbox. Review changes to the whole project, use no secrets, and never add `pull_request_target` or other privileged/untrusted contribution triggers. Do not publish sensitive expectations. The generated workflow assumes GitHub.com, the ordinary hosted runner tools, and a self-contained example.

See [a real project example and observed results](adoption-example.md), with a complete [generated Table Delta workflow](../examples/table-delta-workflow.yml). The sample is a proposal, not an active workflow in Table Delta.

## One saved review, three expectations

`inspect --save-review` records the selected example and the Git revision. If the branch advances, that review still points to the original commit. To check the new tip locally, inspect it again. Each `run --review` takes its own output check. The single-literal JSON run report records the expected text's digest in `expected_stdout_sha256`.

In this [regression test](../tests/test_review.py) the reviewed command prints the synthetic JSON `{"version":"0.3.40"}`. The command always exits 0. We reuse the same review file and change only the literal passed to `--expect`.

| Expected text | Replay exit | Why |
| --- | ---: | --- |
| `0.3.4` | 0 | The shorter string occurs inside the version. |
| `0.3.5` | 1 | That string is absent. |
| `0.3.40` | 0 | That string is present. |

For an exact version check, compare the parsed value in the project's own test. For example, if `record` is the parsed object, `record["version"] == expected_version` should be true. Treat a missing field or a different value as a failed test. A text match alone cannot establish which field produced the value.

For a recurring check, keep the public expectation and reviewed block digest together in the workflow. Review changes to both. The generated workflow checks the **new push commit** each time, while a local saved review continues to refer to the **inspected commit**.

[Which field was true?](search-results.md) shows a real GitHub CLI query that missed a known workflow, with an offline check for the exact field.

## Check several literals in one run

[Compare the three results from issue #2](https://jsksjosk199-lang.github.io/readme-replay/?case=links#try-output).
The link review example promises one possible section move and zero new problems.
Keeping the move and adding a broken link still satisfied the first condition.
Restoring the guide satisfied only the second. The command exited 0 in all three runs.
The [tested Bash commands and local controls](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-8175451254)
show how to check both summary fields together.

If a command retries, the matches may come from different attempts. [Check the final record for one attempt ID](retries.md) when the fields must belong together.

[Try the text comparison in your browser](https://jsksjosk199-lang.github.io/readme-replay/#try-output). Add `total=3` to the sample output, then copy the JSON value for `--expect-all`. The preview checks pasted text only. It cannot confirm a command's exit status or the contents of a repository.

An export command can print `ready` and still omit the final count. With a reviewed example, check both messages from the **same execution** at each commit. In Bash or PowerShell 7.4+, pass a JSON array as one argument.

```sh
python readme-replay.pyz run --repo PROJECT --review replay-review.json --expect-all '["ready","total=3"]'
python readme-replay.pyz workflow --repo PROJECT --review replay-review.json --expect-all '["ready","total=3"]' --branch main
```

The first command runs the example. The second prints YAML for a single-target shell review. The generator [pins an Action with multi-check support](https://github.com/jsksjosk199-lang/readme-replay/blob/09bdf9a863784debd87510b4067bf8ef1bece609/action.yml). For a hand-written workflow using that revision or v0.12.0, set `expect-all: '["ready","total=3"]'` instead of `expect`.

| Stdout from an example that exits 0 | Result | Missing positions |
| --- | --- | --- |
| `ready` | Fail | `[2]` |
| `total=3` | Fail | `[1]` |
| `total=3 ready` | Pass | `[]` |

Supply 2–32 distinct nonblank UTF-8 strings in at most 16 KiB of JSON. Matching uses case-sensitive substrings in any order. A substring can also match part of a longer number. Use complete markers when boundaries matter. A nonzero exit still fails. JSON reports include `expected_stdout_sha256s` and each run's one-based `missing_expectation_indices`. Markdown lists the missing numbers. The reports omit the literal strings and raw command output. Workflows include the expected text, so use only public, printable, single-line values without GitHub expressions.

Use one check mode per call. Duplicate `--expect`, `--expect-all`, or `--min-node-passes` options exit 2 before execution or workflow generation.

## Require passing Node tests

[Try a real Node 24 summary](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/) · [中文](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh)

In the [Stock Watch pilot](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7999193597), one test expects an inner check to return 2. The assertion succeeds, so the outer test command exits 0. Replay checks the outer result. The same three passes meet a minimum of 3 and fall short at 4.

Switch between spec and TAP, then choose **No tests**. The command still exits 0. A minimum of 1 catches the empty run. The browser compares the text and the exit you select locally. It cannot confirm what ran. Use a redacted footer and review the actual assertions to verify which cases passed.

`node --test` can report zero failures and exit 0 when it discovers zero tests. For a trusted, self-contained shell example that ends with one Node test run, choose a minimum number of passes. A minimum of 1 catches a summary with zero passes. A minimum of 47 also catches a drop from 47 to 46, while allowing 48 or more. [Name filters need an extra check](#when-a-name-filter-misses).

Use Python 3.10+, Git, Bash and Node 24 with npm. These commands use the [source CLI](../skills/readme-replay/scripts/replay.py) from a Readme Replay checkout. The single-file CLI works with the same options. Replace `PROJECT` with a trusted local Git checkout and `Tests` with the exact heading above the example.

```sh
python skills/readme-replay/scripts/replay.py inspect --repo PROJECT --heading Tests --save-review node-review.json
```

Read the inspection and review the project at the printed commit, including npm hooks, scripts, dependencies and side effects. The runner uses a fresh checkout with no dependency install. It can access the host and network. Proceed only if you trust the whole project.

```sh
python skills/readme-replay/scripts/replay.py run --repo PROJECT --review node-review.json --min-node-passes 1
```

After a successful run, generate a proposal for a trusted branch. Review the YAML before adding it to that project's workflows. Use the same minimum in both commands.

```sh
python skills/readme-replay/scripts/replay.py workflow --repo PROJECT --review node-review.json --min-node-passes 1 --branch main
```

The proposal sets up Node 24 with package caching disabled and uses [this pinned Action](https://github.com/jsksjosk199-lang/readme-replay/blob/7f14c41b935c367214a11dfcf3aeaae3a51633a9/action.yml) with `min-node-passes: "1"`. Use `min-node-passes` on its own. The old v0.8.0 Action only accepts literal checks. A changed example still needs fresh approval. Review every commit and keep secrets and untrusted pull requests out of the workflow.

| Result with a minimum of 1 | Outcome |
| --- | --- |
| 47 or 48 passed, none failed or cancelled, exit 0 | Pass |
| Zero passed, all skipped, below the minimum, failures or cancellations | `node_check_failed` on exit 0 |
| No complete summary, multiple summaries or inconsistent totals | `invalid_node_summary` on exit 0 |
| Command failed or timed out | `nonzero_exit` or `timeout` takes precedence |

The reader expects a single uncolored Node 24 `spec` or `tap` footer at the end of stdout, from `tests` through `duration_ms`. Skipped and TODO tests do not count as passes. Custom reporters, Jest, extra output after the footer and multi-package runs are outside this check. A pass count cannot establish which specific tests ran.

### Three passes, one missing case

[Compare the two recorded runs](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=pilot) · [中文对照](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=pilot)

A product disappears, yet the inventory still totals 100. The [Stock Watch pilot](https://github.com/zorsimovic/nexusagent-sdk/blob/1049681a73025caf9e827b195e29ef9bbb721439/examples/stock-watch/PILOT.md#L5-L29) requires one test that catches this at the tighter limits. That test passes when the example correctly calls for review.

In a temporary copy, we skipped that test and added an unrelated passing test. The total still met the threshold. The SDK’s own verifier held the run because it checks specific cases. Changing only the command in the Markdown file had the opposite effect.

| Local fixture | Node passes | Replay with the reviewed command and minimum 3 | SDK verifier |
| --- | ---: | --- | --- |
| Published example | 3 | Pass | Pass |
| Skip the 10/0 case, add an unrelated pass | 3 | Pass | Hold (2/3 required cases) |
| Add an unrelated pass, keep all three required tests | 4 | Pass | Pass |
| Add `--test-reporter=tap` only in the Markdown command | — | Stop before execution | Pass |

We checked these cases locally with Node 24.24.0 on Windows and Ubuntu under WSL2. The [hosted Ubuntu run](https://github.com/jsksjosk199-lang/readme-replay/actions/runs/52868858780) in this repository checks the unmodified fixture, then compares [17 scenarios in disposable clones](https://github.com/jsksjosk199-lang/readme-replay/tree/7504086f70cf99b0e86e7014fcfca7f8686c6f4d/examples/stock-watch). The last row is a review prompt for an edited command. In the browser, the SDK decisions are recorded examples. Pasting a footer only checks the supplied counts and exit status.

**Reproduce the comparison.** Use a disposable checkout of [SDK revision `1049681`](https://github.com/zorsimovic/nexusagent-sdk/tree/1049681a73025caf9e827b195e29ef9bbb721439) and review the tests, imports and bundled CSVs first. From the SDK root, these commands use local sample data and require no account.

```sh
node --test examples/stock-watch/pilot.test.mjs
node examples/stock-watch/verify-pilot.mjs
```

To reproduce the second row, find the [loop over the two limits](https://github.com/zorsimovic/nexusagent-sdk/blob/1049681a73025caf9e827b195e29ef9bbb721439/examples/stock-watch/pilot.test.mjs#L32-L41) in the temporary copy. Replace the loop’s `test(` with `(gross === '10' ? test.skip : test)(` and add `test('unrelated passing control', () => {});` after the loop. Run each command again. The first exits 0 with one skip. The second exits 1. The receipt should say `hold` with `passed: 2` and `required: 3`. The [previous verifier](https://github.com/zorsimovic/nexusagent-sdk/issues/1#issuecomment-8195113782) could count a skipped case as a pass while still holding the pilot.

When using Replay, commit the temporary change locally before inspecting it. Replay reads committed files. The [workflow proposal](https://github.com/zorsimovic/nexusagent-sdk/pull/2) shows how the two checks fit together. The [SDK maintainer reported 17 local checks](https://github.com/zorsimovic/nexusagent-sdk/pull/8) using the draft commands, the pinned digest and the Replay summary parser. The proposal remains under review. The SDK owns its acceptance rules.

### When a name filter misses

[Compare the two summaries](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?case=filter) · [中文对照](https://jsksjosk199-lang.github.io/readme-replay/node-test-summary/?lang=zh&case=filter)

Both runs reported one pass. Only one ran the assertion. [Node filters test names independently of file selection](https://nodejs.org/docs/latest-v24.x/api/test.html#filtering-tests-by-name). On Windows with Node 24.24.0 and default process isolation, the unmatched run counted the file itself.

To reproduce, save this as `app.test.cjs` in an empty directory.

```js
const { test, after } = require('node:test')
const assert = require('node:assert/strict')
let completed = 0

test('ready', () => {
  assert.equal(1 + 2, 3)
  completed++
  console.log('ready-body-ok')
})
```

Run each command separately.

```sh
node --test --test-reporter=spec --test-name-pattern=missing app.test.cjs
```

```sh
node --test --test-reporter=spec --test-name-pattern=ready app.test.cjs
```

| Filter | Item Node marked as passed | Printed ready-body-ok | Exit | Replay with a minimum of 1 |
| --- | --- | --- | --- | --- |
| missing | app.test.cjs | No | 0 | Pass |
| ready | ready | Yes | 0 | Pass |

For a dedicated smoke check that **must** run `ready` once, append this line to the file and run both commands again.

```js
after(() => assert.equal(completed, 1, 'expected ready exactly once'))
```

With this guard the first command exits 1 and Replay reports `nonzero_exit`. The second still passes. The hook only runs if Node loads the file. Keep it out of suites that intentionally select subsets, and keep the minimum for reports with zero passes. The preview uses saved results. Pasted summaries alone cannot tell you which callback ran.

两次命令的汇总都是 1 项通过。只有筛选 `ready` 的那次执行了断言。对必须执行一次的独立冒烟测试，可以在文件末尾加上上面的 `after` 检查。筛错名称时，退出码会变成 1。若整个文件都没加载，钩子也不会运行。允许开发者只跑部分测试的套件不适合加这个限制。

### Runfilm example

[Runfilm](https://github.com/jsksjosk199-lang/runfilm) is another project maintained by this account. Its [README command](https://github.com/jsksjosk199-lang/runfilm/blob/b98dfca7ad244e32f318e48872e02892f3bd6bb3/README.md#L82) runs three tests on synthetic logs. One checks whether the parser spots two edits after `cd packages/web && npm test`. The parser reads the command as text.

The [first passing job](https://github.com/jsksjosk199-lang/runfilm/actions/runs/51595479585/job/159471003586) used the [reviewed workflow](https://github.com/jsksjosk199-lang/runfilm/blob/b98dfca7ad244e32f318e48872e02892f3bd6bb3/.github/workflows/readme-workspace.yml). It runs on pushes to `main` that touch the example or its inputs. The project's [full test suite](https://github.com/jsksjosk199-lang/runfilm/actions/runs/51595479621) runs separately.

To reproduce the check, use a clone of Runfilm containing commit `b98dfca`, Python 3.10+, Git, Bash and Node 24. Save [Readme Replay v0.11.0](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.11.0/readme-replay.pyz) in the parent directory of the clone. From the Runfilm root, inspect the example first.

```sh
python ../readme-replay.pyz inspect --repo . --ref b98dfca7ad244e32f318e48872e02892f3bd6bb3 --heading "Tests in a subdirectory" --save-review ../runfilm-review.json
```

Confirm the command is `node --test test/workspace.test.cjs`. Review [the tests and their imports](https://github.com/jsksjosk199-lang/runfilm/blob/b98dfca7ad244e32f318e48872e02892f3bd6bb3/test/workspace.test.cjs) before running any code. No package installation is needed.

```sh
python ../readme-replay.pyz run --repo . --review ../runfilm-review.json --min-node-passes 3
```

The local control changes only the minimum. Run it separately and expect Replay to exit 1.

```sh
python ../readme-replay.pyz run --repo . --review ../runfilm-review.json --min-node-passes 4
```

| Minimum | Node exit | Tests passed | Replay result | Replay exit |
| --- | --- | --- | --- | --- |
| 3 | 0 | 3 | `pass` | 0 |
| 4 | 0 | 3 | `node_check_failed` | 1 |

Generate the proposal from the successful configuration. It prints YAML for review. The checked-in version limits the paths that trigger the job and sets a five-minute job timeout. Keep your own branch policy, review changes to the code behind the command, and leave existing tests in place.

```sh
python ../readme-replay.pyz workflow --repo . --review ../runfilm-review.json --min-node-passes 3 --branch main
```

### Example from a maintainer report

The [request in issue 2](https://github.com/jsksjosk199-lang/readme-replay/issues/2#issuecomment-7644254891) points to a [reviewable README block](https://github.com/mthburnsbarber-web/gated-mcp/blob/155cb939458b97818a77a5220ae64bc76fabb82e/README.md#L198-L200). Its [original CI job](https://github.com/mthburnsbarber-web/gated-mcp/actions/runs/40070820955/job/120803656404) reported 47 passes. For that checkout, add `--ref 155cb939458b97818a77a5220ae64bc76fabb82e` to the inspection above. The `Tests` heading selects `npm test` on line 199. The reporter suggested `--expect "pass 47"` for that snapshot. This is a substring check. For recurring runs use the minimum instead.

We inspected the pinned README, parsed the published summary and replayed our own local Node fixtures with 0, 47 and 48 tests. We did not execute the external project's code. The linked job ran the project's own tests and does not demonstrate Readme Replay adoption.

## Compare manually reviewed commits

1. Run `replay.py inspect` locally. Review the selected fence and keep its full commit ID and digest. Choose a public success string that should appear in stdout.
2. Add the example below as `.github/workflows/readme-replay.yml`. Set `heading` and `expect` for your quickstart.
3. Start the workflow manually. Supply the inspected commit ID and digest.

```yaml
name: Check the README quickstart

on:
  workflow_dispatch:
    inputs:
      commit:
        description: Full reviewed Git commit ID
        type: string
        required: true
      digest:
        description: Reviewed digest from replay.py inspect
        type: string
        required: true

permissions:
  contents: read

jobs:
  quickstart:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ inputs.commit }}
          persist-credentials: false
          fetch-depth: 0
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.12"
      - uses: jsksjosk199-lang/readme-replay@09bdf9a863784debd87510b4067bf8ef1bece609 # multi-literal support
        id: replay
        with:
          ref: ${{ inputs.commit }}
          digest: ${{ inputs.digest }}
          heading: Quick start
          expect: "Example passed"
          github-repo: ${{ github.repository }}
```

To compare two reviewed commits, provide both `base` and `base-digest`. A baseline failure is recorded in the report. The target determines the step result. The report is available as `steps.replay.outputs.report` when the replay produces one. Later steps can read it with `if: always()`, passing the value through an environment variable.

The run summary shows the commit, line span, exit code, and stdout check for each replay, including a failed expectation. Set `github-repo` to the GitHub.com repository containing the commits for pinned source links. Omit it for plain line numbers, including on GitHub Enterprise Server.

The workflow example uses a GitHub-hosted runner, read-only permissions, and no project secrets. Run only trusted project content and reviewed fences. The checked commands can reach the runner filesystem and network. Keep this step out of privileged workflows triggered by contributions from forks.
