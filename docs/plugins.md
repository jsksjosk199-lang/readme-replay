# Install Readme Replay as a plugin

Add this repository as a plugin source if you manage skills through Codex or Claude Code. Choose one installation method per client so the skill appears once.

## Codex

```sh
codex plugin marketplace add jsksjosk199-lang/readme-replay
codex plugin add readme-replay@readme-replay-tools
codex plugin list --marketplace readme-replay-tools
```

In a new session, ask Codex to use Readme Replay with a GitHub README line link or a local file and line number.

## Claude Code

```sh
claude plugin marketplace add jsksjosk199-lang/readme-replay
claude plugin install readme-replay@readme-replay-tools
claude plugin list
```

In a new session, use `/readme-replay:readme-replay` with a README example to check. Both clients use the same [Skill](../skills/readme-replay/SKILL.md) and runner. The first run requires Git, Python and the shell used by the example.
