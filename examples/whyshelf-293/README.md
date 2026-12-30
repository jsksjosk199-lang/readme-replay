# Check a CLI's documentation with its own parser

[whyshelf #293](https://github.com/ynishi/whyshelf/issues/293) · [Single patch](integration.patch) · [Inventory](inventory.json) · [Local results](verification.json) · [中文说明](#中文说明)

The question in #293 is whether a renamed command or flag can reach a reader
through a documentation-only change. This proposal places a test beside
[whyshelf's argument parser](https://github.com/ynishi/whyshelf/blob/07513084f11324b49cb64f01625100d2dfd84811/crates/whyshelf/src/args.rs#L354).
In our local check the parser accepted all 26 documented calls. We then
changed a flag in the README. The test failed at `README.md:24` with the
unknown flag. Restoring the original documents made the check pass again.

**Verified locally on December 29, 2026.** The patch targets
[`0751308`](https://github.com/ynishi/whyshelf/tree/07513084f11324b49cb64f01625100d2dfd84811).
This is an independent integration proposal. The upstream project has its
own review, approval and CI process. No upstream change or adoption is claimed.

## What the test checks

1. The [standalone scanner at `ceef9e3`](https://github.com/jsksjosk199-lang/readme-replay/blob/ceef9e31899d0567068ff8131ca0b6ff8f7fed93/skills/readme-replay/scripts/audit.py)
   reads the committed README and all ten Markdown pages under `site/content`.
   It extracts the argument lists of direct `whyshelf` calls in supported shell
   fences. It requires a complete inventory and at least one call in each scope.
2. The test calls the same `args::parse` as the binary, stopping before
   dispatch. Parser requests to display help or the version are accepted.
   Rejected arguments are reported with the source file and line.
3. The patch removes `README.md` from the code-check skip list.
   At this revision, [site changes already trigger both checks](https://github.com/ynishi/whyshelf/blob/07513084f11324b49cb64f01625100d2dfd84811/Justfile#L268-L293).
   No additional workflow or permissions are needed.

| Local fixture | Code check selected | Site check selected | Parser test run separately |
| --- | --- | --- | --- |
| Unchanged public documents | — | — | Passed, 26 calls |
| Unknown README flag | Yes | No | Rejected, line 24 |
| Unknown command in the quickstart | Yes | Yes | Rejected, line 31 |
| Bad option on a new site page | Yes | Yes | Rejected, line 4 |
| Removed option on a continuation line | Yes | Yes | Rejected, command starts on line 31 |
| Unreviewed dynamic argument | Yes | No | Inventory stopped before parsing |
| Valid README edit | Yes | No | Passed |
| Unrelated note under `docs/` | No | No | Passed |
| Restored documents | — | — | Passed, 26 calls |

The middle columns report the actual output of `just changes`. They tell
which jobs the existing workflow would select. The last column comes from
running the test locally for each case, including the unrelated note.

## Reproduce from a reviewed checkout

Use a disposable checkout at the pinned commit. Review the patch, Rust
sources, dependencies and Justfile before testing. The patch contains the
test, the path filter change, a prerequisites note and the scanner with its
MIT license and origin. The [earlier proposal](https://github.com/jsksjosk199-lang/readme-replay/tree/85165b0d17b16c2ef22cff21c8817bfcb5fc35cc/examples/whyshelf-293)
targeted a different crate layout.

We used Linux under WSL2, Rust 1.95.0 with rustfmt and Clippy, Git 2.53.0,
Python 3.14.4 and just 1.59.0. The scanner needs Python 3.10+ as `python3`
and Git. Use the project's locked dependencies. With those dependencies
already cached, the following commands run offline. Set `CASE` to the
absolute path of this example directory. Run from the whyshelf root.

```sh
git apply --check "$CASE/integration.patch"
git apply "$CASE/integration.patch"
cargo test --frozen -p whyshelf --bin whyshelf args::documented::documented_commands_parse -- --exact --nocapture
```

Require **one passing test** and the line `Parser accepted 26 documented calls`.
An empty test filter can report success without exercising anything.
The scanner reads HEAD, so commit document edits on a disposable local
branch to test them. Use a separate Cargo target directory for each checkout.

To exercise all seven changes automatically, run the following from a trusted
whyshelf checkout containing the pinned commit. It uses disposable local Git
commits and a separate build directory. It does not push, alter your checkout
or run any of the documented commands. Building the Rust project runs its
normal build tools and dependencies.

```sh
python3 "$CASE/verify.py" .
```

The runner checks the patch digest, target revision, changed paths, selected
jobs, parser verdicts, failure locations and restored state. It rejects a
zero-test run. For a cold cache, fetch the locked dependencies separately
with `cargo fetch --locked` after reviewing the project.

## Limits

Two quoted Git substitutions use the representative literal `HEAD`.
Three pipeline tails are outside the check. The scanner never evaluates
substitutions or pipes. The [supported syntax](../../docs/command-audit.md#what-is-and-is-not-checked)
covers direct invocations, including supported indented option continuations.
The check cannot establish runtime behavior, file contents or command output.
We verified the parser tests, formatting, Clippy and Rust documentation
locally. We did not run the upstream full project gate, publish to its
branches or approve its project records.

## 中文说明

这份补丁针对 whyshelf 的 [#293](https://github.com/ynishi/whyshelf/issues/293)。
README 单独改动时，原来的筛选规则会跳过代码检查。补丁把它纳入检查，
并把文档里的参数交给 whyshelf 自己的 Rust 解析器。网站页面在这个版本里本来就会触发检查。

本机验证了 11 份文档的 26 条调用。只在临时副本里加入错误，确认无效参数、
错误子命令、新页面和续行参数都能被拦住。还原文档后再次通过。
[验证脚本](verify.py)会在独立的临时目录运行，不执行文档里的命令。
目前没有上游合并或启用的记录。
