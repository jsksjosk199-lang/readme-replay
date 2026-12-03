# Check a quickstart in GitHub Actions

The Action uses the same runner as the Agent Skill. Use it on reviewed commits in your own repository.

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
      - uses: jsksjosk199-lang/readme-replay@v0.7.0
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
