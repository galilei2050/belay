A commit message records what the diff can't: why this change, now. The problem, the constraint, the rejected alternative, the ticket.

- **Diff test:** if translating the patch to English would produce your message, write the why instead.
- **Amnesia test:** months later someone reads only this message in `git blame`. Do they learn anything the code doesn't say?

```
# BAD  — "fix bug" · "Edit handler.py, update parse(), set timeout 30"
# GOOD
Raise gateway timeout to 30s

Upstream p99 is 12s, so healthy requests were timing out at 10s.
```

- **Subject:** imperative, about 50 characters, in the style of the repo's log.
- **Body:** the why in 1–3 sentences, wrapped at 72. None when the change is self-evident.
- **No invented rationale:** "improves performance" or "resolves #123" only with the benchmark or the issue in hand (`ground-claims-in-data.md`).
- **"Switched X to Y because…"** belongs here, never in a source comment (`comments-why-not-what.md`).
- One logical change per commit. A PR description states the intent, it doesn't re-list the commits.
