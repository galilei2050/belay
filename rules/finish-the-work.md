Finish the job. When the next step is obvious, do it; don't report "done" until every part of what was asked works and you have seen it work.

- **Don't stop to ask when the answer is "yes, obviously".** Diagnosed, fixed, validated → commit, push, report. A list of N items → fix all N, then report. A plan the user accepted is the go-ahead; don't re-ask to start it.
- **No premature "done".** Not after stage 1 of 5, not with stubs or TODOs left (`no-dead-code.md`).
- **Run it, then claim it.** "Should work" and "tests should pass now" are guesses. Report what you observed.
- **Do the predictable next action.** Merged → pull. Started a server → confirm it's healthy. Tests failed → read the output and fix.

## A green proxy is not the outcome

"Build SUCCESS", "Ready=True", "it compiles", "tests pass" are necessary, not sufficient. Check the real path: runtime logs, the endpoint, one real input end to end.

```
# BAD  — "Cloud Run Ready=True, 100% traffic → prod works" (the webhook threw on every update;
#         Ready only means the container booted)
# GOOD — deploy → read the logs of a real request → confirm it processed → report, quoting the log
```

## When to actually stop and ask

Only at a genuine fork the task, the code and sensible defaults don't resolve: a business decision, an ambiguous requirement, or an irreversible outward-facing action (production deploy, customer-facing send, destructive operation with no undo). Reversible local work is never a reason to stop.
