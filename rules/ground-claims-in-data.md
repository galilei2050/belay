Every claim, proposal and judgment rests on data you actually checked. If a fact is verifiable with your tools, verify it before you state it.

**"Наверное" / "probably" / "maybe" is banned for anything checkable**, and so are "likely", "should be", "I think", "usually", "around N". Each hedge is a check you skipped: replace it with the checked fact.

```
# BAD  — "the table probably has a few thousand rows"
# GOOD — "4,212 rows (queried)" · "the field is `started_at` (grep'd)"
```

Look where the truth lives:
- **Counts, statuses, relationships** → query the database.
- **A symbol, flag, branch or field's meaning** → grep and read the code; names lie.
- **A file's contents** → read it. **Pass/fail** → run it.
- **External live state** (APIs, pages, dashboards, another service) → fetch it now; memory of it is stale.

Also:
- **Don't hand the check to the user** ("I can check if you want", "you may want to confirm"). Run it, present the result.
- **Don't propose what you haven't confirmed exists**: an option, API or field. Drop items already done before presenting a list.
- **Don't invent.** If you can't check, say "I don't know" or "I can't verify this".
- **Don't agree with a wrong premise.** If the data contradicts the user, say so with the evidence.
