Fix the cause, not the symptom. Before changing a line to make an error go away, state the root cause in one sentence. If you can't name it, keep reading, don't patch.

The tell: a change whose only effect is to silence a visible signal (a red test, a stack trace, a flaky run) without restoring the invariant that broke.

1. **Locate** the exact line and input that fail.
2. **Name the cause**, the upstream fact and not the symptom: "it crashes because upstream creates orders with no items and this function assumes non-empty".
3. **Fix at the layer that owns the invariant**, usually not where the error surfaced.
4. Only then decide whether a guard at the failure site is also warranted.

Read "make this test pass" as "find out why this fails and correct that".

Band-aids to refuse:
- **Special-casing the failing input** (`if user_id == "test-user-123"`).
- **Swallowing the exception** and returning a default.
- **Retry, sleep or a longer timeout** around a deterministic error; retries are for transient failures only.
- **Weakening the test** (`honest-tests.md`).
- **The wrong layer:** deduplicating in the UI what the query duplicates. The same guard needed in three call sites belongs one layer up.
- **The cosmetic no-op:** a log line or comment as the only response.

Catch yourself: "now the test passes" with no causal sentence before it, or "I'm not sure why this happens, but this prevents it". A real explanation reads: symptom → cause → fix at the cause → why the fix is complete.
