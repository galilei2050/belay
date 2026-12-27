#!/usr/bin/env python3
"""Delegation gate for Claude Code subagents — background only, under hard context and time budgets.

Two ways handing work to a subagent goes wrong, one plugin:

* **Blocking.** A foreground subagent freezes the caller for its whole run — minutes during which
  the session can do nothing else, including the parts of the task that never needed the subagent's
  answer. The harness re-invokes the caller when a background agent finishes, so the result arrives
  without anyone waiting for it, and several agents can run at once. Denied at the `Agent` call,
  where dropping `run_in_background: false` fixes it.
* **Oversized.** An open-ended slice makes the subagent grind: it keeps exploring, its window fills
  with its own tool output, and it answers from that. Bounded on both axes — `CONTEXT_BUDGET` tokens and
  `TIME_BUDGET_SECONDS` of wall-clock — with tools cut off at either limit, which forces an answer
  from what it already has and names what it missed.

The spawning agent is handed the budgets at spawn time, so it can size the slice to fit rather than
discover the ceiling by hitting it — and with them, who owns a truncated result. The caller knew the
ceiling before it chose the slice, so an agent that comes back half-done is a slicing miss; a caller
that files it as the agent's failure cuts the next slice the same size. The spawn-time rule is long
gone from the caller's attention when the report lands, so `UserPromptSubmit`, which also fires when a
background agent reports back, repeats it there: what was spent, and whether size or a stall ate it.

Only ever emits `deny` or a bare `additionalContext` — never `allow`, so this hook can't override a
sibling hook's verdict on the same call (same discipline as branch-guard-hook).
"""

from __future__ import annotations

import json
import re
import sys
import time
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

# 350k tokens comes from the user. Of 989 subagents (Sep to Oct 2026) the old 30-call cap stopped 44,
# at a median 124k context and none above 250k; startup alone is ~67k. Context, not calls, is
# what degrades an answer — 30 cheap Greps and 30 full-file Reads are not the same spend.
CONTEXT_BUDGET = 350_000

# Warn with ~50k left: enough room to stop reading and write, too late to start another sweep.
CONTEXT_WARN_FROM = 300_000

# 10 minutes comes from the user. Measured against 727 real subagent runs on this machine
# (2026-08-22): median 3.7 min, p90 14.2 min — so it cuts the slow tail: slow calls that grow
# the context little but still keep the caller waiting. Wall-clock, so
# a machine suspend mid-run spends it; an agent resumed hours later is told to wrap up, not to
# resume grinding.
TIME_BUDGET_MINUTES = 10
TIME_BUDGET_SECONDS = TIME_BUDGET_MINUTES * 60

TIME_WARN_FROM_SECONDS = 8 * 60

STATE_DIR = Path.home() / ".claude" / "state" / "delegation-hook"

# Counters outlive the agent that wrote them (there is no end-of-agent hook to clean up), so a run
# older than this is finished by definition and gets swept on the next agent's first call.
STALE_AFTER_SECONDS = 24 * 60 * 60

# The two frames a background agent's report arrives in: its hand-back, and the task notification.
_REPORTING_AGENT = re.compile(r'<agent-message from="([^"]+)"|<task-id>([^<]+)</task-id>')

_UNSAFE_IN_NAME = re.compile(r"[^A-Za-z0-9_-]")

CHEAPER_MODELS = ("opus", "sonnet", "haiku")

# Where Claude Code records each installed plugin's `installPath` — the only way from a
# `plugin:agent` subagent_type to the agent's definition file.
INSTALLED_PLUGINS = Path.home() / ".claude" / "plugins" / "installed_plugins.json"

_MODEL_LINE = re.compile(r"^model:\s*(\S+)", re.MULTILINE)

_FOREGROUND_DENIED = (
    "Subagents run in the background — drop `run_in_background: false` and call it again. A "
    "foreground agent freezes this session for its entire run, and nothing about waiting makes its "
    "answer better. Detached, the harness re-invokes you the moment it finishes, several agents can "
    "run at once, and you keep working on the parts of the task that never needed its answer. Do "
    "not poll its output file — the notification is the signal, and a wait loop is the one thing "
    "that turns a background agent back into a blocking one."
)

_SLICE_THE_TASK = (
    f"This subagent gets {CONTEXT_BUDGET // 1000}k tokens of context and {TIME_BUDGET_MINUTES} "
    "minutes. Its startup (system prompt, rules) already takes ~70k, so ~180k is left for what it "
    "reads. At either limit its tools are blocked and it has to answer from whatever it has by "
    "then, so the slice has to fit the budget:\n"
    '- One named deliverable per agent. "Investigate X" has no end; "read A, B and C, answer Q" does.\n'
    "- Hand over what you already know — exact paths, symbols, commands — so its budget goes on "
    "reading, not on re-discovering what you could have told it.\n"
    "- Scout yourself, delegate the reading: locating the files costs you a few calls and costs it "
    "most of its budget.\n"
    "- Work that reads more than ~180k tokens is several agents with one slice each, not one agent "
    "told to hurry. Point it at line ranges and grep hits, not whole large files.\n"
    "You own what comes back. An agent that answers only part of its slice hit a budget you were "
    "handed before you sized the work, so a short answer is your slicing, not the agent falling "
    "short — never report it as the agent's. Name the remainder, dispatch a right-sized agent for "
    "exactly that, and don't call the task done until the remainder lands."
)

# Grounded in Anthropic's model guidance and subagent-routing consensus (2026-08): route by task
# shape, don't default upward. Marketplace agents pin `model: opus`; the spawner overrides per call.
_PICK_THE_MODEL = (
    "Pick the model for the slice — the `model` param overrides the agent's default:\n"
    "- `opus`: review, hypothesis falsification, hard debugging, cross-file synthesis. Weak spot: "
    "overkill for routine work — you pay opus rates for reading files.\n"
    "- `sonnet`: writing code and tests, ordinary analysis, at ~half the opus cost. Weak spot: "
    "misses subtle cross-cutting bugs.\n"
    "- `haiku`: search, file discovery, mechanical checks, ~5x cheaper than opus. Weak spot: "
    "shallow on anything needing judgment."
)

_MODEL_DENIED = (
    "Name the subagent's model — pass `model` as `opus`, `sonnet` or `haiku` and call it again. "
    "This agent's definition pins none of them, so without it the agent runs on the session model, "
    "which here is Fable, the most expensive tier; `fable` itself is not for subagents.\n" + _PICK_THE_MODEL
)

# The harness shows the caller only what goes through this tool; a final text message is dropped
# with "no report was delivered". Blocking it hides both the partial answer and the reason for it.
HANDBACK_TOOL = "SubagentHandback"

_WRAP_UP = (
    f"every tool except `{HANDBACK_TOOL}` is now blocked, and retrying will not unblock it. Report "
    f"now, through `{HANDBACK_TOOL}` if you have it, otherwise as your final message: give the answer "
    "from what you already have, and list exactly which parts you did not get to, so the caller can "
    "send a follow-up agent for those."
)

_CONTEXT_SPENT = f"Your context budget is spent ({CONTEXT_BUDGET // 1000}k tokens) — {_WRAP_UP}"

_TIME_SPENT = f"Your wall-clock budget is spent ({TIME_BUDGET_MINUTES} minutes) — {_WRAP_UP}"


def _counter_path(agent_id: str) -> Path:
    """Counter file for `agent_id`, with the id reduced to characters that can only be a filename."""
    return STATE_DIR / f"{_UNSAFE_IN_NAME.sub('_', agent_id)}.calls"


def _cutoff_path(agent_id: str) -> Path:
    """Where the verdict on a cut-off agent waits for its report."""
    return _counter_path(agent_id).with_suffix(".cutoff")


def _sweep_stale() -> None:
    cutoff = time.time() - STALE_AFTER_SECONDS
    for state in STATE_DIR.iterdir():
        if state.stat().st_mtime < cutoff:
            state.unlink(missing_ok=True)  # another agent sweeping the same dir may have won


def _record(timestamp: float) -> bytes:
    """One counter record — fixed width, so file size // _RECORD_SIZE is the call count."""
    return b"%017.6f\n" % timestamp


_RECORD_SIZE = len(_record(0.0))


class Spend(NamedTuple):
    """One agent's spend so far: tool calls made, and seconds since its first."""

    used: int
    elapsed_seconds: float


def record_call(agent_id: str) -> Spend:
    """Count one tool call for `agent_id`; returns its running spend, `used == 1` for the first.

    One fixed-width timestamp appended per call rather than a read-modify-write: parallel tool
    calls in a single turn run as concurrent hook processes, and an O_APPEND write is the only
    shape that can't lose one of them to a lost update. The first record doubles as the agent's
    start time — that is what the wall-clock budget measures against.
    """
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    counter = _counter_path(agent_id)
    record = _record(time.time())
    with counter.open("ab") as handle:
        handle.write(record)
    with counter.open("rb") as handle:
        first = handle.read(_RECORD_SIZE)
    try:
        started = float(first.decode("ascii"))
    except ValueError:
        # A counter written by v1 of this hook (one bare "." per call) — restart it. Costs one
        # running agent one budget reset during the migration; v1 files sweep out within 24h.
        counter.unlink(missing_ok=True)
        return record_call(agent_id)
    used = counter.stat().st_size // _RECORD_SIZE
    if used == 1:
        _sweep_stale()  # first call of a fresh agent: the cheapest moment to pay for the cleanup
    # Elapsed is stored-minus-stored, not raw-minus-stored: %017.6f rounds to the microsecond, so
    # a raw `now` can land just below its own record and make a first call's elapsed negative.
    return Spend(used, float(record.decode("ascii")) - started)


def longest_gap_seconds(agent_id: str) -> float:
    """Longest pause between two consecutive tool calls of `agent_id`."""
    # Sorted: concurrent hook processes can append their timestamps out of order.
    stamps = sorted(float(stamp) for stamp in _counter_path(agent_id).read_text(encoding="ascii").split())
    return max((after - before for before, after in pairwise(stamps)), default=0.0)


def cutoff_notice(agent_id: str, spend: Spend, tokens: int, gap_seconds: float) -> str:
    """The verdict on a cut-off agent, addressed to the agent that spawned it."""
    stalled = tokens <= CONTEXT_BUDGET and gap_seconds > spend.elapsed_seconds / 2
    if stalled:
        cause = (
            f"{gap_seconds / 60:.1f} of those minutes were one pause between two tool calls — a hung step, "
            "or the agent sitting idle before a resume — so the size of the slice is not what ended it. "
            "Send the unfinished part to a new agent, and have it avoid the step that hung."
        )
    else:
        cause = (
            "The slice you cut was too big for one agent: this is your slicing, not a failure of the agent "
            "or the network. Split the unfinished part into smaller slices, one deliverable each, and "
            "dispatch a new agent per slice — the same slice again ends the same way."
        )
    return (
        f"Budget stop: agent {agent_id}, whose report just arrived, had its tools cut off at "
        f"{tokens // 1000}k/{CONTEXT_BUDGET // 1000}k tokens of context and {spend.elapsed_seconds / 60:.1f}/"
        f"{TIME_BUDGET_MINUTES} minutes, after {spend.used} tool calls, so its report may be partial. "
        f"{cause} Don't resume this agent for more work: its budget stays spent and every tool but the "
        "report is blocked. If the report leaves nothing undone, carry on."
    )


def record_cutoff(agent_id: str, spend: Spend, tokens: int) -> None:
    """Keep the verdict from the first blocked call; retries and resumes would distort its numbers."""
    path = _cutoff_path(agent_id)
    if not path.exists():
        path.write_text(cutoff_notice(agent_id, spend, tokens, longest_gap_seconds(agent_id)), encoding="utf-8")


def take_cutoff_notices(prompt: str) -> list[str]:
    """Verdicts on the cut-off agents reporting back in `prompt`, each returned once."""
    notices = []
    for agent_id in dict.fromkeys(m[1] or m[2] for m in _REPORTING_AGENT.finditer(prompt)):
        path = _cutoff_path(agent_id)
        if path.exists() and (notice := path.read_text(encoding="utf-8")):
            notices.append(notice)
            # Emptied, not deleted: the harness announces one report twice (the hand-back, then the
            # task notification), and a deleted file would let a resumed agent record a second verdict.
            path.write_text("", encoding="utf-8")
    return notices


def agent_transcript(data: dict[str, object], agent_id: str) -> Path:
    """The subagent's own transcript, which sits beside the parent session's `transcript_path`."""
    parent = Path(str(data["transcript_path"]))
    return parent.parent / parent.stem / "subagents" / f"agent-{agent_id}.jsonl"


def context_tokens(transcript: Path) -> int:
    """Tokens the agent's latest model call carried; 0 before its first call is written."""
    # Not splitlines(): it also breaks on U+2028 and U+0085, which JSON leaves raw inside strings.
    for line in reversed(transcript.read_text(encoding="utf-8").rstrip("\n").split("\n")):
        entry = json.loads(line)
        usage = entry["message"].get("usage") if entry.get("type") == "assistant" else None
        if usage:
            return int(
                usage["input_tokens"]
                + usage.get("cache_read_input_tokens", 0)
                + usage.get("cache_creation_input_tokens", 0)
            )
    return 0


def pinned_model(subagent_type: str) -> str | None:
    """The `model:` a plugin agent's definition pins, e.g. `sonnet` for `codex:codex-rescue`.

    None for built-in and non-plugin agents, and for a definition without `model:` — both run on
    the session model.
    """
    plugin, _, agent = subagent_type.partition(":")
    if not agent or not INSTALLED_PLUGINS.exists():
        return None
    installs = json.loads(INSTALLED_PLUGINS.read_text(encoding="utf-8"))["plugins"]
    for key, entries in installs.items():
        if key.partition("@")[0] != plugin:
            continue
        for entry in entries:
            definition = Path(entry["installPath"]) / "agents" / f"{agent}.md"
            if definition.exists():
                match = _MODEL_LINE.search(definition.read_text(encoding="utf-8").split("\n---", 1)[0])
                return match.group(1) if match else None
    return None


class Verdict(NamedTuple):
    """What this hook has to say about one tool call: at most one deny, any number of nudges."""

    deny: str | None
    context: list[str]


def judge_spawn(tool_input: dict[str, object]) -> Verdict:
    """Decide one `Agent` call: foreground and Fable-priced spawns are denied, the rest are briefed."""
    # Absent means background: the Agent tool detaches by default, so only an explicit false
    # counts as foreground — and that is the one shape denied.
    if tool_input.get("run_in_background") is False:
        return Verdict(_FOREGROUND_DENIED, [])
    model = tool_input.get("model")
    if model is None:
        model = pinned_model(str(tool_input.get("subagent_type", "")))
    if model not in CHEAPER_MODELS:
        return Verdict(_MODEL_DENIED, [])
    return Verdict(None, [_SLICE_THE_TASK, _PICK_THE_MODEL])


def judge(data: dict[str, object]) -> Verdict:
    """Decide one PreToolUse payload.

    Both rules are evaluated on every call because they can fire together — a subagent that spawns
    its own subagent is spending budget *and* delegating.
    """
    deny: str | None = None
    context: list[str] = []

    tool_input = data.get("tool_input")
    if data.get("tool_name") == "Agent" and isinstance(tool_input, dict):
        deny, context = judge_spawn(tool_input)

    agent_id = data.get("agent_id")
    if isinstance(agent_id, str):  # absent in the main thread — the budgets are a subagent rule
        if data.get("tool_name") == HANDBACK_TOOL:
            return Verdict(None, [])
        spend = record_call(agent_id)
        elapsed = spend.elapsed_seconds
        tokens = context_tokens(agent_transcript(data, agent_id))
        if tokens > CONTEXT_BUDGET:
            deny = _CONTEXT_SPENT
        elif elapsed > TIME_BUDGET_SECONDS:
            deny = _TIME_SPENT
        elif tokens >= CONTEXT_WARN_FROM or elapsed >= TIME_WARN_FROM_SECONDS:
            context.append(
                f"Budget: {tokens // 1000}k/{CONTEXT_BUDGET // 1000}k tokens of context and "
                f"{elapsed / 60:.1f}/{TIME_BUDGET_MINUTES} minutes used. At either limit every tool "
                "is blocked and you answer from what you have — stop widening the search, start writing."
            )
        if deny in (_CONTEXT_SPENT, _TIME_SPENT):
            record_cutoff(agent_id, spend, tokens)
    return Verdict(deny, context)


def _emit(event: str, verdict: Verdict) -> None:
    output: dict[str, object] = {"hookEventName": event}
    if verdict.deny is not None:
        output["permissionDecision"] = "deny"
        output["permissionDecisionReason"] = verdict.deny
    elif verdict.context:
        output["additionalContext"] = "\n\n".join(verdict.context)
    else:
        return
    sys.stdout.write(json.dumps({"hookSpecificOutput": output}) + "\n")


def main() -> None:
    """Read the stdin payload; emit a deny, a context nudge, or nothing."""
    data = json.loads(sys.stdin.read())
    event = data["hook_event_name"]
    if event == "UserPromptSubmit":
        _emit(event, Verdict(None, take_cutoff_notices(data["prompt"])))
    else:
        _emit(event, judge(data))


if __name__ == "__main__":
    main()
