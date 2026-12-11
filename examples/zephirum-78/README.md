# Zephirum #78: check the README against the published Python package

**Status: an optional reviewable proposal, not an upstream integration or
adoption.** We maintain Readme Replay. We have not executed Zephirum or
installed any of its dependencies. The release-package test below must be
reviewed and tried by the project maintainers.

## Why a separate check?

[Issue #78](https://github.com/SerenaSolutions/zephirum-lang/issues/78) records a
real documentation/output mismatch found after a clean PyPI installation on
November 9, 2026. It requests a check on main pushes and weekly that installs
the published package instead of importing the source checkout. At
[`e00e5c2`](https://github.com/SerenaSolutions/zephirum-lang/commit/e00e5c2123aeb750645a42bfb0e41ed7d1eae4a6),
the [main CI](https://github.com/SerenaSolutions/zephirum-lang/blob/e00e5c2123aeb750645a42bfb0e41ed7d1eae4a6/.github/workflows/ci.yml#L9-L19)
uses `PYTHONPATH: src`; that's useful for source tests, but not evidence that a
visitor's installation works.

The Python mode of Readme Replay's ordinary `run` command also intentionally
prioritizes the selected checkout's source. For this different requirement,
use its read-only **inspect** command and the separate companion script here.
There is no new core CLI mode or change to the currently released Action.

## Reviewed source and intended result

| Item | Evidence |
| --- | --- |
| Target README | [Commit e00e5c2, lines 163–170](https://github.com/SerenaSolutions/zephirum-lang/blob/e00e5c2123aeb750645a42bfb0e41ed7d1eae4a6/README.md#L163-L170) |
| README Git blob | `ebf3444203b69c4cedde0ecce8666582cf619230` |
| Selection | `Quickstart`, first Python fence; contains both calls |
| Reviewed fence digest | `359228514fbeceb60a463fb2f5196d32e3df5b641ef103230fd89d3212b191ab` |
| Inspection | Verified blob and Python syntax on a README-only snapshot, not a checkout of upstream code |
| Published package | [PyPI zephirum 2.5.10](https://pypi.org/project/zephirum/) (registry listed a universal Python wheel, published Dec 1, 2026; metadata checked Dec 9) |
| Actual published-package execution | **Not performed here** |

The two documented stdout lines should be:

```text
0
REFUSED INSIDE_NOISE_BAND
```

These are the README's declared expectations, not a newly measured result.
The reviewed publishing source's `run_quantum` uses a local seeded
[`QCircuit` simulator](https://github.com/SerenaSolutions/zephirum-lang/blob/85ffa53781120dff92de850091983e2b6767c239/src/zquantum.py#L19-L69);
this proposal does not configure or request hardware access.

## Reviewable integration

1. Review [the companion script](check_published_readme.py), the immutable
   [Readme Replay inspector source](https://github.com/jsksjosk199-lang/readme-replay/tree/5bb2fc2475e0c98690dcbac674820115f9ac5db1),
   your package/dependencies, the selected README fence and both exact expected
   output lines. Copy the companion script into
   `tools/check_published_readme.py` in your own trusted checkout.
2. Adapt [the proposed workflow](trusted-published-ci.yml) as
   `.github/workflows/published-readme-smoke.yml`. It uses committed README
   content at the triggering Git SHA, independently checks the reviewed
   digest and performs syntax validation **before** creating the environment
   or installing anything.
3. The workflow creates a new venv and working directory outside the checkout,
   unsets PYTHONPATH/PYTHONHOME, and installs the latest stable `zephirum`
   matching Python 3.11 from the public PyPI index. It records the pip
   installation report. It is deliberately wheel-only (including dependencies);
   if wheels are unavailable it fails rather than building an sdist. For an
   exact release acceptance test, change the install argument to a reviewed
   version specifier. The latest-PyPI check can fail while new docs describe
   an unreleased change; that is the visitor-facing difference being tested.
4. The companion validates the installed distribution's version against
   pip's report, checks the report identifies a wheel from PyPI's file host
   with a SHA-256, and verifies that the requested import resolves to a file
   owned by that distribution in the venv. It rejects a checkout working
   directory or source import path. Then it runs the original reviewed fence
   with the venv interpreter in isolated Python mode, with a small environment
   allowlist, closed stdin and a 60-second timeout. The comparison requires
   exit zero **and** the complete expected UTF-8 stdout, including final
   newline (only CRLF is normalized). Unchanged exit zero with wrong output
   fails. JSON evidence includes commit, fence lines, digest, version, wheel
   hash and first differing stdout line; raw stdout/stderr are omitted.

An edited comment or code statement changes the approved digest, so the first
check fails before installing. The expected output is explicit in the workflow,
not inferred from arbitrary Python comments. If the fence is legitimately
updated, review and update its digest and expected lines together. For the
issue's test-change criterion, rehearse a changed documented output **on a
disposable trusted test revision**, not the production branch: first verify
the old digest rejects it; then deliberately approve the changed expectation
and check that the actual wheel's differing stdout still fails. Revert the
test change before integrating.

This is not a security sandbox, an attestation verifier, or a supply-chain
policy engine. Pip's report is installation evidence, not a guarantee of
package safety. Run only reviewed, finite examples on trusted branches using
ephemeral hosted runners and trusted artifacts. Do not attach production
credentials, enable hardware, or run untrusted pull requests.

## Our offline first-party regression test

From the Readme Replay repository:

```sh
python -m unittest discover -s tests -p test_published_smoke_example.py -v
```

The fixture makes a tiny dependency-free wheel on disk, creates a new venv,
installs that wheel offline with `--no-index --no-deps`, and uses an actual
README selected from a local Git commit. It supplies a similarly named module
on a deliberately polluted source import path; importing that module would
raise an error. The four tests verify:

* exact correct output from the installed local wheel, with matching version
  and wheel SHA-256;
* a changed expected-output comment causes review rejection, and if deliberately
  approved with a changed expected line, the real wheel output is still rejected
  with exit zero and a differing second line;
* a local wheel report is never accepted as a PyPI install;
* running from inside the checkout is rejected.

The four tests passed locally on Linux/Python 3.12.16 on Dec 9, 2026. These are
first-party regression tests, not measurements of Zephirum. The template has
not been enabled in the upstream repository, and no actual upstream CI run
or external usage has been verified. For a single small project, a native
smoke step without this companion may be sufficient.
