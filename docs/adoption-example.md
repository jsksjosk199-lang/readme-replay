# From a one-off demo to a real project's recurring check

An independent user reported that Readme Replay ran successfully in Codex, but that trial did not yet use the tool on their own project. This example shows how a maintainer can turn an existing README command into an ongoing, narrowly scoped check. It is an internal engineering trial, not an external adoption or a customer testimonial.

## A real CLI example: Table Delta

[Table Delta](https://github.com/jsksjosk199-lang/table-delta) compares two CSV snapshots. Its existing [README line 8 at the public commit](https://github.com/jsksjosk199-lang/table-delta/blob/f35a8b42e8d47d5e0a2532e7ef6a5c83459f1e4e/README.md#L8) documents this command using bundled sample data:

```text
python -m table_delta examples/before.csv examples/after.csv --key store --key sku
```

The documented result has one inserted row, one removed row, one changed row, and one unchanged row (three rows in each input). We used the exact summary row `| 3 | 3 | 1 | 1 | 1 | 1 |` as the public expected stdout substring.

1. Inspect line 8 of the trusted local project at its published commit and review the selected command and the Python code it invokes.
2. Run the reviewed example using that expectation.
3. Generate a recurring check using the same reviewed example and expectation. The generator resolves the line selection to heading `Table Delta`, supported fence `1`, and its digest. The target ref comes from each trusted branch push, not a manually typed commit ID.

The generated [workflow proposal](../examples/table-delta-workflow.yml) is complete enough to review and use in a clone of Table Delta. It is a reference file, not a workflow installed in that repository. For your project, generate a fresh one using [the setup guide](github-actions.md#keep-a-reviewed-example-working-on-every-trusted-update).

## Observed results (local verification)

On Linux with Python 3.12.16, we reconstructed the exact published Table Delta Git commit from its public objects and checked that its commit ID, tree and every file blob matched. We parsed the generated YAML, passed its inputs to the runner from the pinned Readme Replay v0.8.0 Action revision, and checked both cases below.

| Scenario | Process exit code | Readme Replay check | Expected row |
| --- | ---: | --- | --- |
| Actual public Table Delta commit `f35a8b4` | 0 | Pass | Matched |
| Controlled local regression: temporarily report zero inserted rows, without editing README or its command | 0 | Missing expected stdout / failed check | Did not match |

The second row is a deliberately introduced, local-only change, **not** a bug observed in the upstream project. The published Table Delta source was not changed. The example shows why checking actual output matters even if the command exits normally and the documentation text has not changed. See [the recorded runner results](../examples/table-delta-trial.json).

This validates the generated workflow's inputs against the published runner locally. The proposed workflow has not been installed or executed in Table Delta's hosted GitHub Actions environment. Project dependencies and the chosen runner still require a real integration check before relying on it.

## Where this helps in a team's workflow

- After one reviewed successful quickstart, retain the check in a trusted branch so developers notice output regressions without remembering to rerun the README manually.
- When a documented command changes, inspect it and review its effects again; the old approved digest does not silently permit the new command.
- For a historical fix or a release comparison, use the existing two-revision `run` mode and Markdown report rather than the single-target recurring check.

Only run finite examples from trusted projects; transient checkouts are not a security sandbox. The check establishes the selected command's exit status and expected substring on that host, not the correctness of the whole README or project.

If you have a real documentation workflow like this, share one non-sensitive use case and the outcome in [the real-world trial issue](https://github.com/jsksjosk199-lang/readme-replay/issues/2). Even feedback about setup difficulty is useful.
