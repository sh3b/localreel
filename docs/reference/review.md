# Design and review

How a change is designed before code, and checked before it is committed.

## Before code

- **Failure modes first.** Before any code, a design walks through a process
  killed mid-step, timeouts, retries, two instances at once, late or
  duplicate messages, and shutdown. Never call something redundant without
  checking it against those cases.
- **Claims are checked, each one.** Every changed sentence that says
  something about the code is checked against the code, and the review
  report gives the file and line that shows it. A claim without one is not
  verified. A large docs change is also checked by a reviewer that did not
  write it.

## Before the commit

When the change works and the checks pass, review the finished work once
more, as a whole. Read the full diff again (generated files aside) as a
reviewer seeing it for the first time, and check that:

- **Every fix holds against the failure modes above,** since a fix can add
  one of its own. For example, a poll that waits for the last request needs
  that request to time out.
- **Every guarantee made earlier still holds after the later edits.** For
  example, ordering the queue by status breaks paging that relied on ids
  never moving.
- **Leftovers of a replaced approach are gone:** exports, props, helpers,
  test fakes and stale comments.
- **The commit message, comments, `docs/` and the API client describe the
  final code** (see [workflow](./workflow.md) for the client).
- **The docs follow the rules in the [index](../index.md),** including how
  docs are written, and agree with each other. Every link works; the index
  lists every record once, in order, with its own title and status;
  `AGENTS.md` only points; each fact lives in one place.
- **The docs agree with the code.** Every file, function and class a
  reference doc names still exists, and every record number a code comment
  cites exists.
- **Each new behaviour has a test that fails without it.** Break the line,
  run the tests, and restore it.
- **Test fixtures still isolate.** A test that commits for real or changes
  the connection outlives its rollback and leaves rows in the database.
- **The change follows [conventions](./conventions.md).**
- **A frontend change passes *Before a frontend commit*** in
  [frontend-patterns](./frontend-patterns.md).

Report what the review found, including what was left unfixed and why.
