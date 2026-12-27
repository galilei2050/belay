# belay

A Claude Code plugin marketplace. Small Python plugins that, composed together,
keep the agent on the **plan → implement → verify** rails via lifecycle hooks.

The name is a climbing term: a belay is the rope-and-anchor system that catches
a climber when they fall. These plugins are the belay for the agent.

## Install

```
/plugin marketplace add galilei2050/belay
/plugin install <plugin-name>@belay
```

## Plugins

| Name | Type | What it does |
|------|------|--------------|
| [acl-hook](plugins/acl-hook) | PreToolUse | Gates Bash commands against a project ACL |
| [fs-acl-hook](plugins/fs-acl-hook) | PreToolUse | Gates Write/Edit/Read by path: `.git` off-limits, scratch allowed, no out-of-project writes |
| [branch-guard-hook](plugins/branch-guard-hook) | PreToolUse | Denies file edits while `main`/`master` is checked out — branch first |
| [comment-guard-hook](plugins/comment-guard-hook) | PreToolUse | Caps a Python function or class docstring at 3 lines — it says how to call the thing and what you get back, the essay goes elsewhere; denies `file.py:N` references in comments and docstrings |
| [no-shirk-hook](plugins/no-shirk-hook) | Stop | Blocks ending a turn with an ask-instead-of-do question |
| [delegation-hook](plugins/delegation-hook) | PreToolUse, UserPromptSubmit | Subagents run in the background only, so the session is never frozen waiting for one, never on Fable (an explicit cheaper `model` is required), and each gets a 350k-token context / 10-minute budget before its tools are cut off; the caller is told when an agent was cut off and why |
| [review-panel](plugins/review-panel) | Agents + PreToolUse | Dispatches eight read-only reviewer subagents (correctness, integration, test integrity, explicitness, DRY, bloat, SOLID, comments) over every commit of 64+ changed lines |
| [deep-investigation](plugins/deep-investigation) | Skill + agents | Answers a why-question by building the whole hypothesis tree first, then falsifying branches until the verified mechanisms add up to the observed effect |
| [usable-ui](plugins/usable-ui) | Skill + agents + PreToolUse | Decides UI wording, control, placement and states while UI is written, then dispatches five read-only UI reviewers (copy, control, layout, state, a11y) over the commit |
| [second-opinion](plugins/second-opinion) | Skill + script | Puts a question to Gemini through Vertex AI — a model that has not read this session — and brings back an argument to check rather than an authority to follow |
| [pr-flow](plugins/pr-flow) | Skill + PostToolUse + PreToolUse | Nudges after every commit/push toward a pushed branch, an open PR, a green CI and a change that is actually live; writes the PR description (measured failure, before/after table or mermaid, checks) and denies one that narrates the diff, lacks both, or carries a title only the code can decode; ships a CI script that waits to a verdict, then to the merge, then to the deploy (Actions or Cloud Build) — denied unless it is launched in the background, so the wait never freezes the session; a hand-rolled `gh pr checks` poll (Monitor or Bash loop) is denied and pointed at that script |
| [agent-knowledge](plugins/agent-knowledge) | Skill + PostToolUse | Keeps the knowledge an agent loads lean and current, starting with CLAUDE.md: holds every one to a single skeleton — stamps the `Updated:` date on each edit and blocks on a missing Business/Technical decisions section, over 200 lines, a dead path, or a decision duplicated from a parent file; the same script audits a repo and flags files the code has left behind |
| [fable-guard-hook](plugins/fable-guard-hook) | PreToolUse | Denies file edits from the main thread — Fable, the most expensive tier — pushing real code edits to a subagent or another session; `.scratch/` stays writable |

More plugins will land here as the harness is decomposed.

## Rules

[`rules/`](rules) holds a language-agnostic set of code-smell and agent-behavior
rules (the soft, context layer that complements the enforcement hooks above).
Symlink them into the user-level dir so they load in every project on the
machine:

```
ln -s ~/Projects/belay/rules ~/.claude/rules
```

Rules can't be shipped as a plugin (plugin components are skills/agents/hooks/
MCP/LSP/monitors), so they live here as a plain versioned directory. See
[rules/README.md](rules/README.md).

## Concept

See [docs/PHILOSOPHY.md](docs/PHILOSOPHY.md).

## Authoring a new plugin

See [docs/AUTHORING.md](docs/AUTHORING.md).

## License

[AGPL-3.0](LICENSE). If you run a modified version on a network-accessible
server, you must offer the source to its users.
