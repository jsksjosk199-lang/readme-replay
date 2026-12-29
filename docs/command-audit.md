# Check documented CLI arguments without executing examples

Use `audit` when the main risk is a renamed command or option in a README or
documentation website. It finds direct invocations of a named CLI in committed
Markdown shell fences, turns them into argument arrays, and hands those arrays
to a maintainer-selected parser. This complements `run`, which executes one
reviewed example to verify actual behavior and expected output.

The [v0.11.0 single-file CLI](https://github.com/jsksjosk199-lang/readme-replay/releases/download/v0.11.0/readme-replay.pyz) includes `audit`.
To use it with the commands below, replace `skills/readme-replay/scripts/replay.py`
with the path to `readme-replay.pyz`.

To compare the argument lists in two translations, use the separate [README comparison example](compare-readmes.md) in a source checkout.

## Inventory committed examples

From your local Readme Replay checkout:

```sh
python skills/readme-replay/scripts/replay.py audit --repo /path/to/project --scan README.md --scan docs --command mycli --inventory-only
```

Use `--scan` once per literal Markdown path or directory. A directory
includes its tracked `.md`, `.markdown` and `.mdx` descendants; overlapping
paths are deduplicated. The optional `--ref` pins the scan to a Git commit or
tag (default: HEAD). Uncommitted changes are intentionally not scanned.
All selected files must exist in that commit.

The JSON contains the commit, document blob hashes, and one case per supported
direct invocation with a case ID, file, one-based source line and `argv`.
It is an inventory, **not** a passing CLI parser test:
`validation.status` is `not_run` until a parser checks the cases.

## Audit options split across lines

Use `--join-options` for unprompted Bash, sh, zsh or shell examples like this one.

```bash
curl 'https://example.invalid/items?sort=date&limit=5' \
  -H 'Accept: application/json' \
  --max-time 5
```

To inspect a trusted project's committed README without sending the request, run

```sh
python skills/readme-replay/scripts/replay.py audit --repo /path/to/project --command curl --join-options --inventory-only
```

The inventory keeps the complete URL as one argument. It reports the first `line`
and adds `end_line` for a joined command. Quote URLs containing `&` so the shell
passes all query parameters to the same command. The scanner flags an unquoted
`&` in a direct URL even without `--join-options`.

By default, a trailing continuation backslash still blocks the audit. With this
option, it must be unquoted, separated from the previous argument by whitespace
and immediately followed by a newline. The next line in the same fence must
start with indentation and a short or long option such as `-H` or `--data`.
Prompts, split words, multiline quoted strings and blank continuations are
unsupported. Dynamic tokens still require explicit replacements. No HTTP request
or parser validation occurs in inventory-only mode.

## Check with the actual CLI parser

Use either:

- `--validator /absolute/path/to/trusted-parser-adapter`, plus repeated
  `--validator-arg` values if needed. The adapter receives the JSON inventory
  on stdin and returns the JSON response described below. It must invoke only
  the real argument parser, not CLI dispatch.
- `--inventory-only` inside the CLI's existing tests, followed by a test that
  parses all returned argument arrays and fails on any rejection.

The second approach is useful in Rust projects where the parser is private to
the application binary. In our local [whyshelf #293 trial](../examples/whyshelf-293/README.md),
the project's own `args::parse` accepted all 26 documented calls. The test then
rejected an unknown flag on README line 24 and a removed command on a site page.
The proposed patch also puts README-only changes through the existing check.
Upstream adoption has not been confirmed.

### Adapter contract

The scanner sends one UTF-8 JSON object (schema
`readme-replay/command-inventory-v1`). The trusted adapter reads
`cases[].argv` and uses the same parser as the CLI. Its stdout must contain
exactly one UTF-8 JSON object:

```json
{
  "schema": "readme-replay/parser-results-v1",
  "results": [
    {"id": 1, "accepted": true},
    {"id": 2, "accepted": false, "message": "unrecognized option"}
  ]
}
```

Return exactly one result for every input case ID, even if it is rejected.
Only parser errors are rejections. Treat help/version as accepted if the
actual CLI considers them successful exits. Keep unrelated output off stdout.
Exit zero when the adapter successfully reports all verdicts (including
rejections); a nonzero adapter exit, timeout, malformed output, or missing
verdict is an audit error rather than a parser pass.

For Python CLIs, import the actual parser from a trusted module and call
`parse_args(argv[1:])` without calling the application. See the
[regression test using argparse](../tests/test_audit.py). Do not compare against
a copied list of options: it can become stale for the same reason the docs do.

| Exit | Meaning |
| --- | --- |
| 0 | Complete inventory in inventory-only mode; all cases accepted in validator mode. |
| 1 | The parser rejected at least one case. |
| 2 | Inventory diagnostics, invalid input, or adapter/check error. Acceptance was not established. |

Use the reported path/line and per-case verdict to find invalid commands.
CI must run the check for both code changes and changes in the selected
documentation, otherwise a documentation-only PR can bypass validation.

## What is and is not checked

- Supported scope: direct lines starting with the named executable inside
  ordinary top-level Bash, sh, shell, zsh, console or shell-session fences.
  Console/transcript examples must use a `$ ` prompt. Blank lines, comments,
  other programs, and non-shell fences are not checked. This is not a
  general Markdown or shell parser: nested fences, environment prefixes,
  wrappers such as `sudo`, commands on subsequent pipeline stages,
  embedded commands and multiline shell programs are outside its scope.
- The scanner handles literal shell words, single/double quotes, escaped
  characters and inline comments. It extracts the first named command before
  a pipeline and marks the tail as not validated. Unsupported syntax encountered
  in matching lines (such as chaining, redirections or multiline quotes),
  unclosed shell fences, and empty inventories fail visibly.
- A dynamic token that the shell would evaluate requires explicit, exact
  `--replace-token RAW_TOKEN LITERAL_ARG` arguments, e.g. in a POSIX shell
  `--replace-token '"$(git merge-base origin/main HEAD)"' HEAD`.
  Only the representative literal reaches the parser; the expansion is never
  evaluated. An unused substitution also blocks the audit until reviewed.
- Neither a successful inventory nor parser acceptance proves that the
  program, its files, dependencies, pipes, network or output work at runtime.
  Use an independently reviewed runtime replay when that is the question.
- The scanner only reads committed ordinary Markdown Git blobs. No documented
  command or expansion runs; no checkout or shell execution of those examples
  is needed. A chosen validator is additional trusted code: it is run with
  argv, not a shell, in a temporary working directory/home and with a reduced
  environment, **not** a security sandbox. Review the adapter, parser and their
  dependencies. For PR CI, use a trusted check with minimal permissions and
  no secrets; do not execute an unreviewed adapter or parser.

The standalone scanner at
[`skills/readme-replay/scripts/audit.py`](../skills/readme-replay/scripts/audit.py)
requires only Git and Python 3.10+. It can also be vendored into a project under
the repository's [MIT license](../LICENSE).
