---
paths:
  - "**/*.{py,ts,tsx,js,jsx,go,rs,java,rb,php,c,cpp,h,hpp,cs,kt,swift,scala,sh,sql}"
---

A comment earns its place only by saying something the code cannot. Explain WHY, never WHAT. If a competent reader of this language could derive the comment by reading the line below it, delete the comment.

Two tests before you keep any comment:
- **The redundancy test:** could a basic parser produce this comment by translating the code to English? ("# increment counter" over `counter += 1`) → delete it.
- **The history test:** would this comment still be true and relevant if every previous version of this code had never existed? If it only makes sense as a diff narration → delete it.

## What to delete

**1. Restating the code** (≈30% of AI comments).
```python
# BAD
# loop over users and check if active
for u in users:
    if u.active:        # check if active
# GOOD — no comment; the code says this already
```

**2. Narration-of-change / changelog comments** (≈18%). The code describes the present, not the journey. Your diff and commit message hold the history — not the source.
```python
# BAD
# now using Redis instead of Memcached
# fixed off-by-one here
# updated per PR #456 / John's suggestion
# removed the old validation
# GOOD — none of these. If a non-ideal choice is *current*, state it as current:
#   "Redis here (not Memcached) because we need TTL eviction the cache layer lacks."
```
Never write a comment about what you just changed, what the code used to do, or why you're touching it. That belongs in the commit, not the file.

The same goes for a cross-reference with a line number (`see thread.py:305-316`): it goes stale on the next commit, and it means the comment describes its neighbour, not the code it sits on. Say what this code is; the pointer belongs in the commit message.

**3. Ceremony** (≈24%) — divider banners and trivial docstrings that echo the signature.
```python
# BAD
########################  USER SECTION  ########################
def get_user_id(self) -> str:
    """Gets the user id."""        # adds nothing over the name + type
    return self._id
# GOOD — delete the banner; delete the docstring. Document a property only if it has
# non-obvious behavior, validation, or a side effect.
```

**4. Commented-out code.** Delete it. Version control remembers; the file shouldn't carry corpses.

## What to keep — genuine comments

Keep the comment when it carries rationale the code can't:
```python
# WHY a choice was made over an alternative:
data = sorted(rows, key=by_name)   # name-sorted so the export matches the printed invoice order

# A non-obvious constraint / invariant the type can't express:
# offsets MUST stay byte-aligned — the firmware DMA faults on odd addresses

# A gotcha / warning that saves the next reader from a trap:
# do NOT await here — this runs inside the signal handler, awaiting deadlocks

# A reference that resolves a "why is this weird" question:
# workaround for upstream bug aws/aws-sdk#4521; remove when >=2.40 is pinned
```
If you can kill the comment by renaming a variable or extracting a well-named function, do that instead and drop the comment.

## Three lines, and the ladder when it doesn't fit

A function or class docstring gets **at most three non-blank lines**, and so does a run of
own-line `#` comments. A docstring describes the thing it sits on and nothing else: how to call
it and what you get back. The operational test is the Google Python Style Guide's — it should give
enough to write a call without reading the function's code. The same guide says the Args/Returns/
Raises sections "can be omitted in cases where the function's name and signature are informative
enough that it can be aptly described using a one-line docstring", and PEP 257 ends its list of
contents with "(all if applicable)". Making that true of the function is the work; three lines is
what it costs once it is.

Doesn't fit? In this order:

1. **Name it better.** `_company_wide_shop` needed a paragraph; `shop_for_ad_call` needs a line.
   A precise name documents for free and cannot go stale.
2. **Say it shorter.** Most of an essay is the code restated, the history of how it got here, and
   hedging. None of that is the contract.
3. **Refactor.** A function that still needs more than three lines to explain is doing more than
   one thing. Split it, and each part explains itself in one line.

Module docstrings are exempt — one orientation paragraph per file sits on no signature that could
have carried it instead. `comment-guard-hook` is the enforcement half: it denies the Write/Edit
that would land the essay or a `name.py:N` reference, so those two are the parts of this file you
meet as a `deny` rather than as advice.

## Why this rule exists

What-not-why comments are the single most common AI comment failure — 40-45% of generated comments, vs ~25% for humans — because models describe observable syntax fluently but rarely infer design rationale, and RLHF rewarded "explaining." The damage is measured: codebases heavy in redundant/ceremony comments cost reviewers ~22% longer and slow onboarding ~29%; stale and contradictory comments (which over-specific AI comments become as code evolves) were traced to ~18% more bugs because developers trust the comment over the code. Worse than no comment is a confidently wrong one. Write few; make each one load-bearing.
