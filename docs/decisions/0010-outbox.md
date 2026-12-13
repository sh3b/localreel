# 0010 · An outbox for reactions after the commit

> **Proposed** 2026-12-07. Holds the design discussed while
> deciding [0004](./0004-files-only-on-remove.md). Waits for its
> first real consumer (notifications when a download ends). Nothing of it is
> built.

## The problem

Some work is a reaction to a fact: a video became ready, failed, was removed.
The reaction is not part of the video's state, so the row cannot tell
whether it was done. It must run after the commit (a rollback cannot undo a
sent notification or a deleted file), and it must not be lost if the worker
dies right after the commit.

## The design

- **Events are written at the commit.** `Video` appends events to its list
  (the mechanism kept by 0004). `PostgresUnitOfWork.commit()` inserts them
  as rows of an `outbox` table in the same transaction. A rollback writes
  none.
- **No event is handled inside the transaction.** The bus's in-process event
  handling goes; the dispatcher below hands stored events to the bus after
  the commit.
- **The worker dispatches.** One worker (0002): after the reset at start,
  its loop dispatches the outbox, then downloads the next video. A reaction waits behind
  a long download, as the purge does today.
- **Table:** `id` (bigserial, the delivery order), `type` (the event's class
  name, read back through a registry), `payload` (jsonb: the event's
  fields), `attempts`, `created_at`.
- **A handled row is deleted.** The table holds only pending work.

## Rules

- **At least once.** A crash after the handler and before the row is
  deleted runs it again: every handler is safe to run twice.
- **A handler checks the current state when the video can move on.** A late
  `VideoFailed` must not act on a video that a retry has since made ready.
  `REMOVED` is final, so a `VideoRemoved` handler needs no check.
- **A handler that keeps failing:** `attempts` grows; after 3 the error is
  logged and the row deleted.
- **One row per event**, while each event has one handler. With a second
  handler (delete files and notify), one failing would rerun the other:
  decide then whether to split into a row per handler.
- **An event class is not renamed while rows of it exist;** an unknown
  `type` is logged and its row left.

## Events

| Event | Raised by | Handler |
|---|---|---|
| `VideoReady` | `mark_ready` | notify |
| `VideoFailed` | `_fail` | notify |
| `VideoRemoved` (optional) | `remove` | delete the files, then the row; replaces the purge poll |

`VideoRemoved`, if taken: `PurgeVideo` and the outbox row's deletion run in
one transaction, so only the file deletion (safe to repeat) can run twice.
The migration adds a `VideoRemoved` row for every video already `REMOVED`.

## What stays status-driven

Downloading, the reset and retry. `PENDING` is the queue: a query finds every
pending video, so none can be forgotten. Driven by events, every way into
`PENDING` (save, retry, reset) would have to raise one, a forgotten one would
leave a video waiting with nothing showing it, and attempts would be counted
twice (the video's and the outbox row's).

## Not part of this

- **A wake-up on save** (Postgres `LISTEN/NOTIFY`) so the worker starts at
  once instead of at its next poll; the poll stays the truth. Optional.
- **yt-dlp behind a process boundary** (cancel, a stalled download, memory):
  its own decision.

## Open questions

1. Where do notifications go (a phone push service, a webhook, browser
   push)? That picks the first handler.
2. Is a duplicate notification acceptable (at least once)?
3. Does `VideoRemoved` move onto the outbox together with the first
   consumer, or later?
