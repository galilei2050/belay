---
description: Take the current branch's CI to a verdict, then the PR to merged, deployed and measured
---

Launch the verb that matches where the branch is, **in the background** — Bash
`run_in_background: true` — one step at a time:

```
timeout -v 1200 python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ci.py wait-ci      # after a push: block on the checks
timeout -v 3900 python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ci.py wait-merge   # CI green, PR open: block until it leaves OPEN
timeout -v 2100 python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ci.py wait-deploy  # PR merged: block on whatever ships the merge commit
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ci.py status                       # every check, one line each, right now (fast, foreground)
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ci.py logs                         # the failing steps only, tail-trimmed (--lines N)
```

Keep the `timeout -v` prefix: with `acl-hook` installed, a detached command with no bound of its
own is capped at 1800s, and `wait-merge` alone may take twice that — without the prefix the wait
dies mid-poll with no verdict.

Each waiting verb returns when its own step has an answer, and the harness re-invokes you then.
That is why they are separate: a single process that also waited on the merge would hold back the
CI verdict until a human merged, and only the user can merge — agents are denied `gh pr merge`.
When CI is green, tell the user the PR is ready, then launch `wait-merge`.

Exit code: `0` green / merged, `1` red, `2` still pending at a timeout, `3` nothing to report on
(no PR, no checks, `gh` could not answer). `--branch <name>` inspects a branch other than the
checked-out one; pass it when `$ARGUMENTS` names one.

`wait-ci` blocks inside `gh`'s own watch; `wait-merge` re-asks on a reviewer's clock (`--interval`,
5 min); `wait-deploy` re-lists the merge commit's GitHub Actions runs **and** its Cloud Build
builds until none is still running. Cloud Build is regional and `gcloud`'s default is `global`, so
the region comes from `builds/region`, else `compute/region`, else `--region <name>`; the report
always names the region it searched, because an empty list from the wrong region looks exactly like
a change that never deployed.

Never wrap any of this in a `sleep` loop, a `while` loop, or a Monitor poll. The script already
blocks on the other side, every wait caps itself (`--timeout`), and a hand-rolled loop just re-pays
for the same answer. One background launch, one notification.

## What to do with each verdict

On red: read the log the script printed, name the cause in one sentence, fix it, push, launch
`wait-ci` again. If a stage was still pending when its timeout hit, say so plainly rather than
reporting the branch as done — and if a PR has been sitting unmerged for an hour, that is a person
to ask, not a wait to extend.

On green all the way through, one thing is left that this script cannot read: the service itself.
Read its runtime logs and metrics for real traffic on the path you changed. A finished deploy says
the deploy ran; only the metrics say the change works. Report what you actually observed there,
quoting the numbers.
