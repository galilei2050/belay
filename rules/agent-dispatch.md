Dispatch subagents in the background, and hand each one a slice it can finish alone.

- **Background by default.** Wait only when you need the result before you can take the *next* action at all. Never poll: the completion notification is the signal.
- **Prompts say WHAT, not HOW.** Goal, constraints, exact paths and symbols, the command that reproduces it. No code blocks to paste, no line-by-line plan.
- **Slice by ownership before dispatching.** If the repo restricts who writes where (a path hook, CODEOWNERS, a per-agent allowlist), one agent per owner. "Fix bug + regression test" is two agents in parallel. An agent that meets a deny halfway starts hacking around it.
- **Blocked agent:** don't re-dispatch it on the same files and don't route around the deny yourself. Dispatch the path's owner with the remainder.

## A short answer is your slicing, not the agent's failure

You knew the budget when you chose the slice. Name what is left, dispatch a right-sized agent for exactly that, and finish; the task is done when the remainder lands, not when the agent reports.

```
# BAD  — "Тесты зелёные. Прогоняю смоук, который агент не успел."
# GOOD — "Тесты зелёные. Смоук остался — нарезал слишком крупно; добиваю."
```
