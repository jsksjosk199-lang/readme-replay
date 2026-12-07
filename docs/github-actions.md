# Check a quickstart in GitHub Actions

The Action uses the same runner as the Agent Skill. Use it on reviewed commits in your own repository.

## Keep a reviewed example working on every trusted update

Instead of typing the commit ID and digest for every run, generate a proposed workflow once. Use the current source from `main` for the `workflow` command; the released v0.8.0 runner and Action are still used for execution and the existing v0.8.0 single-file download does not include the generator.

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
| The program still produces the expected text | Passes the selected example. |
| The program fails or produces the wrong output, even though the README did not change | Fails the check and records a report. |
| A documented command changes, or the selector no longer identifies the reviewed block | Refuses to execute the unapproved block. Inspect again and update the reviewed digest/selector deliberately. |

The expectation is a public literal substring, not an assertion about all of stdout. The digest only covers the reviewed fence; scripts and dependencies it calls can change too. A reviewed branch is not a sandbox. Review changes to the whole project, use no secrets, and never add `pull_request_target` or other privileged/untrusted contribution triggers. Do not publish sensitive expectations. The generated workflow assumes GitHub.com, the ordinary hosted runner tools, and a self-contained example.

See [a real project example and observed results](adoption-example.md), with a complete [generated Table Delta workflow](../examples/table-delta-workflow.yml). The sample is a proposal, not an active workflow in Table Delta.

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
      - uses: jsksjosk199-lang/readme-replay@111227bdb82e4e386d86abdf18fc03c756b3526d # v0.8.0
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
