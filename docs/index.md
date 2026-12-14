# Docs

The docs hold three kinds of document, each with its own rules.

| Kind | Where | What it holds |
|---|---|---|
| **Open work** | [`PROGRESS.md`](./PROGRESS.md) | What's next, ideas for later, known issues and test gaps. It is updated with every change, and nothing else lists open work. |
| **Reference** | [`reference/`](./reference/) | How the code works and how changes are made, as it is on `main`. It changes together with the code it describes. |
| **Decisions** | [`decisions/`](./decisions/) | One numbered record per decision: the context, the choice and why, and the alternatives and failure modes where they matter. |

## How docs are written

- **Short, but complete.** Cut words, never the reason or the context. A
  sentence should make sense on the first read, without the code open.
- **Full sentences in plain words,** using the terms the code already uses.
  No clipped notes such as "None: create it; else: add".
- **A list instead of a long paragraph or a long table cell.**
- **Each fact lives in one place;** other docs point to it.
- **Every claim about the code is checked against it** (see
  [review](./reference/review.md)).
- **Reference docs** name files and functions, but give no line numbers or
  test counts, and show code only as short sketches.
- **Docs are public:** no secrets, no private links, and no links to pull
  requests or issues that may not exist.

## Decision records

- A record is **proposed**, **accepted** or **superseded**.
- Once a record is accepted, its body is frozen. Only fixes that keep its
  meaning are made, such as a typo or a broken link.
- Later facts, such as a correction or a part that was not built, go in a
  dated note in the record's header. When they outgrow the header, they go
  at its end under *Changed after acceptance*, with a pointer in the header.
- A new record takes the next number and is added to the table below. The
  date in its header is when it was proposed or accepted.

## Read in this order

1. [`PROGRESS.md`](./PROGRESS.md): what is open.
2. [`reference/workflow.md`](./reference/workflow.md): how a change is made,
   and the checks it passes.
3. [`reference/conventions.md`](./reference/conventions.md): how code is
   written.
4. [`reference/review.md`](./reference/review.md): how a change is designed
   and checked.
5. [`reference/frontend-patterns.md`](./reference/frontend-patterns.md): where
   frontend code lives and the rules it follows.

Decision records are read when a change touches their subject.

## Decisions

| # | Decision | Status |
|---|---|---|
| [0001](./decisions/0001-gui-design.md) | GUI design | Accepted |
| [0002](./decisions/0002-single-download-worker.md) | One download worker: no jobs table, no leases | Accepted |
| [0003](./decisions/0003-unit-of-work-saves-loaded-videos.md) | The unit of work saves loaded videos; events are values | Accepted |
| [0004](./decisions/0004-files-only-on-remove.md) | Files only on remove; no domain event raised | Accepted |
| [0005](./decisions/0005-a-link-per-feed-video.md) | A link per Feed video | Accepted |
| [0006](./decisions/0006-tags.md) | Tags | Accepted |
| [0007](./decisions/0007-filter-by-uploader.md) | Filter by uploader | Accepted |
| [0008](./decisions/0008-look-alike-tags.md) | Look-alike tags | Proposed |
| [0009](./decisions/0009-facts-before-download.md) | The site's facts before a download: the aggregate decides | Proposed |
| [0010](./decisions/0010-outbox.md) | An outbox for reactions after the commit | Proposed |
| [0011](./decisions/0011-posts-with-several-videos.md) | Posts with several videos | Proposed |
| [0012](./decisions/0012-how-the-ui-is-tested.md) | How the UI is tested | Proposed |
| [0013](./decisions/0013-shorts-and-videos.md) | Shorts and Videos | Accepted |
