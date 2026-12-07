# Real issue: whyshelf's documentation commands

[whyshelf issue #293](https://github.com/ynishi/whyshelf/issues/293) requests a
check of every direct `whyshelf` command shown in shell blocks in the README
and website, using the CLI's own argument parser (without running the example).
The check should prevent a renamed/removed command or flag from reaching a
merge, including a documentation-only change.

This is an **independently prepared integration proposal**, not a contribution
merged by whyshelf or an endorsement by its maintainers.

## Observed inventory

At public commit
[`fa4a04c`](https://github.com/ynishi/whyshelf/tree/fa4a04cc667a3d77cf7e1325faf9aa8bcfa7b5ed),
we read the exact tracked README and nine Markdown website pages under
`site/content/`. Their local snapshot's blobs were checked against the
public commit. The current Readme Replay scanner found 25 direct calls in
six of ten files, with no inventory diagnostics.

| Document | Calls |
| --- | ---: |
| README.md | 7 |
| site/content/_index.md | 6 |
| site/content/docs/adopt.md | 1 |
| site/content/docs/getting-started/install.md | 1 |
| site/content/docs/getting-started/quickstart.md | 6 |
| site/content/docs/upgrading.md | 4 |
| Four other site pages | 0 |
| Total | 25 |

Two calls have a quoted command substitution for a Git revision. The proposed
test feeds the literal representative revision `HEAD` to the parser instead
of evaluating the substitution. Two calls have a pipeline; only whyshelf's
arguments are checked, not the pipeline tail.

[Machine-readable inventory with source line numbers and blob IDs](inventory.json).
No whyshelf code or documented command was executed to collect it. Native
parser acceptance is not yet established.

## Proposed integration for the maintainer

The existing whyshelf binary parses arguments with `args::parse` before
dispatching to `books::run`. The patch adds a Rust unit test that obtains the
committed Markdown inventory from Readme Replay and feeds each argument array
to that exact parser. A rejected case fails with the Markdown file and line.
Normal help/version parser exits are accepted; no CLI command is dispatched.

[Integration patch](integration.patch) also changes two lines in the existing
`changes` recipe to enable the required existing `check` when README.md or
a file under `site/content/` changes. It preserves the site check, and avoids
introducing a separate required workflow or a shadow list of valid flags.
The tradeoff is that documentation-only changes now run the existing code
gate (including the Rust tests).

On a **trusted whyshelf development checkout**, review the proposal in a
branch based on the pinned commit (or review and adapt it for a newer
revision). Python 3.10+ with the `python3` launcher and Git are required
in addition to whyshelf's existing Rust toolchain. Set REPLAY to the absolute
path of a reviewed Readme Replay source checkout.

```sh
REPLAY=/absolute/path/to/readme-replay
mkdir -p tools
cp "$REPLAY/skills/readme-replay/scripts/audit.py" tools/readme_replay_audit.py
git apply --check "$REPLAY/examples/whyshelf-293/integration.patch"
git apply "$REPLAY/examples/whyshelf-293/integration.patch"
cargo test --locked -p whyshelf-cli --bin whyshelf args::readme_replay_docs::documented_commands_parse -- --exact --nocapture
```

Preserve the scanner's MIT license notice with the vendored source (copy the Readme Replay LICENSE alongside it). The patch
touches existing whyshelf files; whyshelf's normal contribution, formatting,
project gate and review requirements still apply; format the new Rust test with the project's toolchain before running its full check. The scanner reads committed
docs, so a documentation regression must be committed to a disposable local
test branch to exercise it. After the baseline passes, add an intentionally
unknown option such as `--readme-replay-invalid-flag` to a single direct
`whyshelf check` example in a site page and commit it locally. Re-run the test:
it should reject that exact line. Restore the test branch after the negative
check; never publish the intentional regression.

## Verification status

- Actual pinned Markdown inventory: **25 calls, 0 diagnostics** in the stated scope.
- Patch context applicability on the two exact pinned source blobs: **passed**
  (`git apply --check`).
- Path-gate behavior in a controlled Git fixture: README-only and site-page-only commits enable the code gate; unrelated docs still skip it.
- Readme Replay's generic parser integration regression tests cover accepted
  inputs, stale flags, pinned revisions, and unsupported syntax.
- Native Rust compile and parser run: **not run here**. The patch is ready for
  maintainer review and testing, not a claim that whyshelf's CI already passes.
- No external repo changed; no maintainer adoption or paid commitment claimed.

For a different CLI, see the [parser-only audit guide](../../docs/command-audit.md).
