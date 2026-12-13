# Conventions

How code in localreel is written. Read this before changing code; a change
is checked against this page in [review](./review.md).

## Every change follows a pattern

First find how the codebase already does this kind of thing, and mirror it.
The first instance sets the pattern for the rest. A deliberate deviation is
named, never left to be found.

## Code

- **One look per kind of control** in the frontend: see *Look and layout* in
  [frontend-patterns](./frontend-patterns.md).
- **Use the words that already exist.** Name things with the terms the
  codebase, the domain or the underlying tool already uses. Invent a term
  only when none fits, and say so.
- **Plain Python.** No dunder tricks in app code, and no clever one-liners
  where a loop reads more clearly.
- **Typed returns.** Never pass raw dicts across module boundaries.
- **A little duplication beats a small helper.** A helper with one caller is
  part of that caller.
- **No speculative code:** no flag, option or guard for a case that no code
  path produces, and no method without a caller.
- **Fix tooling friction at the source.** When a linter or type checker
  fights an idiom, use a local shim or a per-module override rather than
  rewriting the call sites. Ask first if many lines would change.
- **Versions live in two places; change both,** so that what CI tests is
  what the image runs:
  - Python: `.python-version` and the Dockerfile;
  - Node: `frontend/.nvmrc` and the Dockerfile;
  - uv: the Dockerfile and `ci.yml`;
  - Postgres: `docker-compose.yml` and `ci.yml` (`make db` takes the newest
    18).
- **Comments** keep only what the code can't show: the why. A test is
  explained by its name.

## Transactions

- **One video per transaction.** A handler loads and changes one video, and
  never loops over several. An action on many videos loops in the entrypoint
  or the service instead, with one `with uow:` per video. The loop handles
  the races it expects in one of three ways:
  - it skips them (`retry_failed_videos`, `change_tags`);
  - it logs the failure and tries again on its next pass (`purge_removed`);
  - it reports them (`submit_urls`). A link saved already gets the paste's
    tags in its own transaction; a link saved meanwhile by a racing request
    raises `DuplicateVideo`; each link is answered by what its video is now.

  A transaction then holds at most one row lock, so two transactions can
  never deadlock, and one video that fails never undoes the others.
