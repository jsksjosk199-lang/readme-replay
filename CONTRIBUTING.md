# Contributing to Readme Replay

## Report a confusing example

[Share a result](https://github.com/jsksjosk199-lang/readme-replay/issues/2) or
[open a focused issue](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml).
A few lines of invented Markdown are enough. Include the result you expected,
what happened, and whether you used the browser or the CLI. For a CLI report,
include your operating system, shell and Python version. Leave out secrets,
personal details, private paths and raw logs.

For instance, the sentence ``Run `node --test`.`` should produce
no selectable blocks. In the [interactive example](https://jsksjosk199-lang.github.io/readme-replay/inspect/?case=inline),
putting the command in its own `sh` block makes it selectable. The page never
runs the example.

## Test a change

Use a fresh Git checkout and a topic branch. From the repository root, run
the standard-library tests with Python 3.10+, Git 2.31+ and Bash. Use Git Bash
on Windows. Install Node 24 for the browser and Node-specific tests. Check the
test summary for skips.

```sh
python -m unittest discover -s tests
```

If you edit the inspector, open `docs/inspect/index.html` in a browser.
Check English and Chinese at a narrow width, including a blank file, an
inline command and a fenced example. Rebuild the offline copy before testing
and include it with the source change.

```sh
python examples/build-inspector.py
python examples/build-inspector.py --check
python -m unittest discover -s tests -p "test_fence_preview.py"
```

For runner changes, use trusted local fixtures. Include an example that passes
and a deliberately broken one that fails for the expected reason. The CLI
runs project code on your machine with access to files and the network.

## Open a pull request

Keep the patch focused. Explain what changed for the reader, link the issue,
and list the commands you ran with results and any skipped checks. For a UI
change, a small screenshot with invented input helps. If an assistant helped,
say what it did and how you verified the result.
