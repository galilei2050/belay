Change only what the task requires, in the smallest diff that does the job, and leave everything else exactly as you found it.

- **Files you weren't asked to touch:** another file is fine only when the change *requires* it, not because you were in there.
- **Working code:** don't rewrite or remove it to "simplify"; that undoes other people's fixes. If it has a real problem, name it (`surface-the-smell.md`).
- **Whole-file rewrites:** to change one function, edit that function. Reordering and reformatting hide the real change.
- **Smuggled extras:** reformatting, renames, dependency bumps and drive-by refactors go separately.

Before finishing, read your own diff: for every changed line ask "does the task require this?" If not, revert that line.
