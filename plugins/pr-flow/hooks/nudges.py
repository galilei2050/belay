#!/usr/bin/env python3
"""Everything this plugin says to the agent, in one place.

Kept apart from the logic because the wording is the product here: the hook's whole job is to
put one sentence in front of the agent at the moment it would otherwise walk away.

Keyed by `Step.kind` and formatted with the whole step, so a text uses whichever fields it
needs and ignores the rest.
"""

from pathlib import Path

SKILL = "pr-flow:pr-description"

# Absolute, and resolved here: a hook's `additionalContext` is text, so nothing expands
# `${CLAUDE_PLUGIN_ROOT}` after we emit it, and a relative path breaks the moment the agent runs
# from a subdirectory. The agent must be able to paste the line as-is.
CI = f"python3 {Path(__file__).resolve().parent.parent / 'scripts' / 'ci.py'}"

# Each verb's own cap (`DEFAULT_*_S` in `scripts/ci.py`: 900/3600/1800) plus slack. A detached call
# with no bound of its own is capped at 1800s by `acl-hook` — less than the merge wait alone may
# take — so every launch line carries one.
WAIT_CI_BUDGET_S = 1200
WAIT_MERGE_BUDGET_S = 3900
WAIT_DEPLOY_BUDGET_S = 2100

# A push leaves CI as the only wait with an answer to give, so it is the only one launched here: a
# wait that also covered the merge would not return until a human merged. Later steps are named
# so the arc is known; each verb's own verdict names the next launch.
CHAIN = (
    f"`timeout -v {WAIT_CI_BUDGET_S} {CI} wait-ci` blocks on the checks and prints the verdict "
    "(and the failing log when red). Launch it with Bash `run_in_background: true` and carry on "
    "talking: the harness re-invokes you when it exits, so waiting costs the conversation nothing "
    "and there is no reason to sit in a foreground wait or a `sleep` loop. Keep the `timeout -v` "
    "prefix — with `acl-hook` installed, a detached command with no bound of its own gets capped "
    "at 30 minutes. Green CI is not the end: the PR then needs the user's merge (tell them it is "
    f"ready, and launch `timeout -v {WAIT_MERGE_BUDGET_S} {CI} wait-merge`), and once it is merged "
    f"`timeout -v {WAIT_DEPLOY_BUDGET_S} {CI} wait-deploy` blocks on what ships it (GitHub Actions "
    "runs and Cloud Build builds alike). A finished deploy says the deploy ran, not that the "
    "change works: the service's own logs and metrics for real traffic are still unread. Do not "
    "stop before that."
)

NUDGES = {
    "push": (
        "`{branch}` has {unpushed} commit(s) that exist only on this machine. Push it — "
        "`git push -u origin {branch}` — and then make sure the branch has a PR in front of it. "
        "Work that is not on the remote is not reviewable, not deployable, and one disk failure "
        "from gone."
    ),
    "open": (
        "`{branch}` is on the remote and has no open PR. Open one now as a draft "
        "(`gh pr create --draft`) with the `" + SKILL + "` skill — a draft runs no CI, so the "
        "work still in motion costs nothing. The skill produces a description a "
        "reviewer can act on: what was actually broken (with the numbers you measured), a "
        "before/after table or a mermaid diagram of the new flow, the "
        "decisions made, what you verified. A bullet list of commit subjects is not a PR "
        "description; the diff already says that. When the code is done — local checks green — "
        "`gh pr ready <number>` starts the CI run, and then find out what happens to it: " + CHAIN
    ),
    "draft": (
        "PR #{number} for `{branch}` ({url}) is a draft, so this push ran no CI — keep going. "
        "When the code is done and the local checks are green, re-read the body against what the "
        "branch now does (`gh pr edit {number} --body-file <file>` if it drifted), then "
        "`gh pr ready {number}`: that starts the one CI run that decides the merge. Then: " + CHAIN
    ),
    "update": (
        "PR #{number} already covers `{branch}` ({url}), and you just pushed to it. Re-read its "
        "body: if this push changed what the PR does, what you verified, or what it leaves open, "
        "update the description — `gh pr edit {number} --body-file <file>`; the `" + SKILL + "` "
        "skill has the shape. A description that describes the first commit of a five-commit "
        "branch is worse than none. If nothing material changed, say so in one line and move on. "
        "Either way this push started a CI run you have not seen, and a branch is not finished "
        "when the push succeeded — nor when CI goes green: " + CHAIN
    ),
}
