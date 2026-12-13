# 0012 · How the UI is tested

> **Proposed** 2026-12-07, from discussions on 2026-11-23 and
> 2026-12-05. Nothing of it is built.

## Today

CI checks the UI's code (Prettier, ESLint, `svelte-check`), runs Vitest on
state classes and pure helpers, builds it, and checks that the compose
install answers (`curl`; a blank page would pass). Nothing renders a
component or opens a page in a browser.

[frontend-patterns](../reference/frontend-patterns.md) says components and
pages get no unit tests and are checked by hand in Chrome, at phone and
desktop width. That exempts them from
[review](../reference/review.md)'s "each new behaviour has a test that fails
without it". In practice the browser checks are scripts run by hand, kept
outside the repository.

## Why reopen it

PR #8 (2026-11-24) found by hand or in review what nothing guards against:
the phone overlay hid the progress bar; the bar, once on top, caught taps
meant for the seek slider; the faded fullscreen overlay still took clicks;
keyboard focus was lost around fullscreen. All layout, CSS or focus; jsdom
can't see any of them, only a real browser.

## Proposal: tests

- **End to end** (Playwright), a handful, in CI against the compose install:
  the Feed plays, `j`/`k` move, remove asks then removes; at phone size with
  touch, no key letters, the links show, the progress bar is visible. No
  internet: generate a 2 s video with ffmpeg (in the image) and insert one
  `READY` row; YouTube in CI would be flaky (bot checks, 403). Cost: about
  1-2 min of CI, Playwright as a dev dependency, a cached browser download.
- **Component tests only where a component has behaviour:** `ExternalLink`
  (only `http(s)` becomes a link, new tab, `noreferrer`, else plain text: a
  safety rule), `ConfirmDialog` (Escape cancels, focus starts on cancel),
  `FeedVideo` (a new video doesn't inherit the old one's position). Vitest's
  browser mode runs them in real Chromium with the Vitest already used;
  Testing Library in jsdom is cheaper but blind to layout.
- **Purely visual components** (`VideoTitle`, `StatePanel`): no tests of
  their own; class-name checks test how they are built and break on each
  restyle. The end-to-end tests cover them.

## Proposal: a frontend that can be checked without reading its code

- **Screenshot tests:** every page at phone and desktop size kept as an
  approved picture; a change shows a before and after image to approve.
  Grows from the Playwright tests and the hand-run browser scripts.
- **A kit page:** one page, for development only, with every piece of *Look
  and layout* in frontend-patterns (bars, buttons, fields, chips, messages),
  to judge at a glance that they fit; screenshot-tested too.
- **Rules the tools enforce:** a lint check that fails when a page writes its
  own look (a button style by hand, a width picked for one place, a raw size)
  instead of using the shared pieces (`buttons.ts`, `rows.ts`, `fields.ts`,
  the components).
- **A project skill for coding agents,** `frontend-check`: the review recipe
  (compare each control with the table, use it the ordinary way at phone and
  desktop width, show the screenshots).

Suggested order: the screenshot tests and the lint check first; they guard
every change after them.

## Open

Which of these to adopt, and the new wording of the Tests rule in
frontend-patterns.
