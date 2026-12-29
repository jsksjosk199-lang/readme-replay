# Preview: replay one Python README example

The [v0.10.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.10.0/readme-replay.pyz) and the source CLI both support standalone fenced Python examples.
Use it when a library's API can change independently of its published examples.
For a project's ordinary native unit tests, pytest or unittest may be sufficient.
Readme Replay adds reviewable code selection, pinned Git revisions, before/after
comparison and source-line reporting without making a second copy of an example.

## Run a reviewed example

[Try an offline search result](search-results.md#offline-check) to see how checking for `true` can match the wrong JSON field. The exercise uses only the standard library.

Use the Python 3.10+ interpreter and dependencies you trust, and Git 2.31+.
Replace `TOOL/skills/readme-replay/scripts/replay.py` with the path to `readme-replay.pyz` or the reviewed source script. Replace `PROJECT` with the local Git repository path and `31` with a document line.

```text
python TOOL/skills/readme-replay/scripts/replay.py inspect --repo PROJECT --python-example --line 31 --save-review python-review.json
python TOOL/skills/readme-replay/scripts/replay.py run --repo PROJECT --review python-review.json --exit-only
```

The first command **does not execute** the example. Review the exact source and
its effects before the second command. A saved Python review carries its mode;
do not pass `--python-example` or other selection options together with
`--review`. Alternatively, select with `--python-example --heading "Use" --block 1`:
the ordinal counts only Python fences. Normal shell fence ordinals do not change.
To compare an older code revision, use `--base OLD_COMMIT` during inspection.
For a changed or repeated baseline example selected by line, add `--base-line`.

Each run starts from the selected commit in a fresh local Git checkout. The
same interpreter that launched Readme Replay runs the snippet as a script.
It uses isolated Python mode (ignoring user-site packages and PYTHONPATH), with
the selected checkout's `src/` and root **first** on the import path. Use a
clean virtual environment containing only trusted required dependencies.
[Check for a second copy](#which-copy-did-python-find) before interpreting a pass. Dependencies and
build steps are not automatically installed or pinned. This is **not a sandbox**:
trusted snippet and project code can still access host files and network.

## Pick the right success criterion

- Use `--expect "EXPECTED_TEXT"` instead of `--exit-only` when the example
  prints a stable result. This requires exit 0 **and** matching stdout.
- Use explicit `--exit-only` when it is sufficient to verify that a complete
  script runs without uncaught exceptions. It is available only for opted-in
  Python examples. Write executable `assert` statements inside examples when
  you want to check their return values. Comments describing expected values
  do not become assertions; a silent wrong result can pass an exit-only check.
- The JSON report records `check: "exit-only"` and
  `expected_stdout_matched: null` when stdout is not checked. Nonzero exit
  and timeout still fail. For Python exceptions the report gives a document
  failure line when available; raw traceback and stdout are not published.

Run with `--format markdown --github-repo OWNER/REPO` for a pinned-source
summary, using the repository containing the actual revisions. This checks
one standalone `python`/`py` fence. For interactive `>>>` prompts with expected
results, use the [source preview for Python transcripts](python-prompts.md).
Notebook sessions and examples that depend on earlier fences need their own
test setup.

## The same example before and after a fix

A fresh checkout of [tulip](https://github.com/Canon-Regularis/tulip/issues/114)
lacked a corpus used by the Python example. We tested the original and our
[proposed fix](https://github.com/Canon-Regularis/tulip/pull/186) with
Python 3.12.14 on Ubuntu 26.04 under WSL 2. The check required the output
to include `TokenAttribution(` so a run that printed just a prediction
would fail.

| Revision | README source | Result |
| --- | --- | --- |
| Original `d398db5` | [Lines 110–124](https://github.com/Canon-Regularis/tulip/blob/d398db5065e054cc118934d8c3bb2bdaf7f0d44e/README.md#L110-L124) | Exit 1 at line 115. The Dialektarium manifest was missing. |
| Proposed `0db6a47` | [Lines 111–129](https://github.com/jsksjosk199-lang/tulip/blob/0db6a474574ff1f31527c42dc428b341e891b8c5/README.md#L111-L129) | Exit 0. The example generated its own samples and printed the explanation. |

We used `--python-example --line 111 --base-line 110` during inspection and
`--expect "TokenAttribution("` during replay. These are local results from
the Readme Replay project. The example exercises the prediction pipeline
on synthetic inputs. It makes no claim about dialect accuracy or upstream
adoption.

## Checking an installed release instead of source

This runner gives the pinned checkout priority on the import path. A passing
example cannot prove that the wheel a visitor installs from PyPI works.
For that different check, see the
[optional published-package smoke-test proposal](../examples/zephirum-78/README.md):
inspect the exact committed fence read-only, use a separate fresh virtual
environment outside the checkout, verify the installed package and compare
complete stdout. It is a companion example, not a released CLI/Action feature
or a claim of upstream adoption.

## Recurring checks

Use a reviewed, immutable tool source commit and a trusted target branch.
After an initial successful review, keep the approved digest in CI. The
CLI accepts a full target commit ID and the approved digest.

```text
python TOOL/skills/readme-replay/scripts/replay.py run --repo PROJECT --ref FULL_COMMIT_ID --python-example --heading "Use" --block 1 --digest REVIEWED_DIGEST --exit-only
```

Before updating a digest, review the changed code. This intentionally fails
closed if the excerpt changes. Start on trusted pushes with read-only CI
permissions, no secrets, and no untrusted PR execution. The existing composite
Action and the `workflow` generator still target shell examples only. See the
[labalias proposal](../examples/labalias-6/README.md) for a specific workflow
template. The source runner's unit tests cover pinned imports, syntax and
assertion failures, wrong stdout, timeouts and tampered previews.

## Which copy did Python find?

Removing a source file should break an example that imports it. In a local
test, the example kept printing `count=3` because the interpreter could
still see a copy in its virtual environment. The saved review was unchanged.

**Quick check.** Use the same Python interpreter you use to launch Replay.
Replace `rr_colour_counter_51` with your top-level import name, such as
`my_library`. Run this directly in a terminal outside the checkout.

```text
python -I -c "from importlib.util import find_spec; print('visible' if find_spec('rr_colour_counter_51') else 'absent')"
```

`visible` means this interpreter can find the name before Replay adds the
checkout. For a source test, try a fresh environment with just the required
dependencies. `absent` is normal for a project that exists only in the
checkout. [Python isolated mode](https://docs.python.org/3/using/cmdline.html#cmdoption-I)
ignores `PYTHONPATH` and the user site. A virtual environment's own
`site-packages` can still be on the search path.

**Local comparison.** On Windows with Python 3.12.10 and Replay v0.10.0,
we used two disposable environments and a fictional module. We placed a
copy returning 3 in the second environment to simulate a prior installation.
Both environments ran the same reviewed example with `--expect count=3`.

| File in the selected commit | Clean environment | With the extra copy |
| --- | --- | --- |
| File missing | Import failed | Passed using the extra copy |
| File returns 3 | Passed | Passed |
| File returns 2 | Wrong output | Wrong output |

When you need one particular source file, put a check like this before the
import in the same reviewed example. Adapt the name and path to your project.
The example assumes an ordinary top-level Python file under `src/`.

```text
from importlib.util import find_spec
from pathlib import Path

expected = Path("src/rr_colour_counter_51.py").resolve()
spec = find_spec("rr_colour_counter_51")
if not spec or not spec.origin or Path(spec.origin).resolve() != expected:
    raise RuntimeError("Expected the source file in this checkout")
```

The [origin check](https://docs.python.org/3/library/importlib.html#importlib.util.find_spec)
caught the missing file in both environments. It only covers the named
module. Namespace packages, compiled extensions and tests of installed
wheels need their own checks.

## 核对导入来源

指定了 Git 提交，Python 仍可能找到虚拟环境里装过的同名模块。上面的实验里，提交缺了源码文件，旧副本仍给出正确数字。换成空环境才暴露出导入失败。

先在仓库外用启动 Replay 的同一个 Python 运行[上面的快速检查](#which-copy-did-python-find)。把示例名换成代码里实际导入的顶层模块名。看到 `visible` 说明还没加入仓库路径就能找到它。要验证源码，可换用只装必要依赖的干净环境。对普通的单文件模块，还可以像上面那样核对来源路径。只需在本机查看路径，反馈时提供虚构模块名、预期和结果即可。
