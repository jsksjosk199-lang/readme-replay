# Quickstart CI integration pilot

For maintainers of a CLI, SDK, or developer tool: turn **one trusted, reproducible setup example** into a check your team can run on future changes. Readme Replay remains open source under [MIT](../LICENSE). This page describes optional hands-on integration, not a paid requirement to use the tool.

## Start with one example

Share the public link to one README code block, the supported runner or operating system, and a non-sensitive success signal (for example, output containing `rows=3`). Tell us what has broken before, or what would be costly to find out after a release. Use [the existing feedback issue](https://github.com/jsksjosk199-lang/readme-replay/issues/2) for public examples. Please don't post private repository access, tokens, credentials, or customer data there.

Best fit: a self-contained Bash or PowerShell example you already trust, with a clear expected result. A Python library can also try the optional [standalone Python example check](python-examples.md) using the current source CLI. For silent Python examples, exit-only checks establish that they run without uncaught errors, not that every documented return value is correct. If your project only needs to check documented CLI flags, we can instead scope a parser-only check with your existing validator. Cloud credentials, production access, cross-platform rollout, and full documentation coverage are outside the initial scope.

## What the small pilot delivers

1. **A short diagnosis:** what to check, where the example runs, and what counts as a real failure.
2. **A reviewable GitHub Actions change:** one repository, one example, one agreed runner. Start in advisory mode, on trusted revisions, before asking you to make the check required. A change to the approved command should trigger review, not automatic execution of unfamiliar code.
3. **Two pieces of acceptance evidence:** the working example passes, and a controlled failing example is reported with a useful diagnostic. For parser-only checks, use a valid example and one deliberately invalid flag.
4. **A handoff note:** how to run or disable the check and what to change when the example moves.

Accept or decline the proposed change in your own repository; no admin access or production secrets needed for the initial assessment. Readme Replay is not a security sandbox. Do not run commands taken from untrusted contributions.

[See a worked example with a controlled failure](adoption-example.md). It is a local demonstration, not a customer deployment. If the example fits, we can discuss a fixed-scope paid integration before any billable work begins. There is no obligation to purchase.

For a scoped integration inquiry rather than a public bug report, [use the project collaboration form](https://github.com/jsksjosk199-lang/jsksjosk199-lang/issues/new?template=collaboration.yml) and describe the intended check and acceptance criteria with public or synthetic information only. This starts a conversation; any paid scope, pricing and timeline must be agreed separately.
