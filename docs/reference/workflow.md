# Workflow

How a change is made and checked before it reaches `main`.

## Making a change

- **Branch, pull request, green CI, then `main`.** Never rewrite what is
  already pushed, so no force push. A fix found in a pull request is a new
  commit on its branch.
- **Apply changes consistently.** If a fix applies to one place, find and fix
  every place of that kind, not just the first.

## Checks

Before a commit, run `make format`, then:

- `make test` (it loads `.env`), `make lint` and `make typecheck` for the
  backend. The tests use their own database, named after `DB_NAME` with
  `_test` added. `make db` creates it, and `make db-test` adds it to a
  `localreel-db` container started earlier; with another Postgres, create
  it by hand;
- `make fe-check`, `make fe-test` and `make fe-build` for the frontend;
- `make audit` and `make fe-audit`, which look up known vulnerabilities in
  the packages the image ships;
- `make openapi` after an API change, to regenerate the API client.

CI runs all of these except `make format`, on every pull request, every
push to `main`, and once a week, since a vulnerability can be published for
code nobody changed. It runs the tests as `make cov`, which adds coverage.
It also installs the app with compose and checks that it answers, and it
fails if the API client is out of date.

## Working with a coding agent

Rules for an AI agent that makes changes in this repository.

- **Commit and push only when asked.** Stage only the files the change
  touches; never `git add -A` or `git add .`.
- **Ask before acting.** In a design discussion, agree on the approach before
  editing files. Once told to implement or fix something, go ahead.
- **Do only what was asked.** No extra refactors, renames or "while I'm here"
  changes; mention them instead.
