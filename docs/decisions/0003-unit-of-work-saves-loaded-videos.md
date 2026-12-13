# 0003 · The unit of work saves loaded videos; events are values

> **Accepted** 2026-11-16 · Built in commit 4e89628 ("Save loaded videos in
> the unit of work, not through events"); released in v0.1.0. Records what
> [0002](./0002-single-download-worker.md) left for 0003: the entrypoint owns
> the unit of work, and the message bus, the `dependency_injector` container
> and the abstract repository stay.
>
> **Note 2026-12-07:** `VideoFailed` and its handler are gone: a failure
> deletes no files; only the purge does, on remove
> ([0004](./0004-files-only-on-remove.md)). The event mechanism
> stays, with no event in it. `next_pending` returns a `PendingVideo` (id
> and link, one query) instead of an id; still never a `Video`.
>
> **Note 2026-12-13:** the commit deletes a video `purge()` marked and saves
> the rest; the repository test allows `add`, `get`, `save` and `delete`.
> The entrypoint opens one transaction per command; the batch, retry-failed,
> tags and the worker run several, one per video.

## Decision

- **The unit of work owns saving.** The repository tracks every video that
  goes through `add` or `get` (in `seen`), and the commit saves them all.
  Handlers load, decide and return nothing; none of them saves.
- **Events are values.** An event holds ids and other immutable values, never
  the aggregate. Today there is one, `VideoFailed(video_id)`. An event is
  added only together with a handler that needs it.
- **The bus collects events.** After every handler, command or event, it asks
  the unit of work for the events the tracked videos raised
  (`uow.collect_events()`). `Video.collect_events()` empties the list, so an
  event is delivered once.
- **Only `get` hands out a `Video`.** Finders (`next_pending`, `downloading`)
  return ids. A test fails if any other public repository method takes or
  returns a `Video`.
- **One transaction per entrypoint.** `with uow: bus.handle(cmd)`: the command
  and every event it leads to commit together or roll back together.
  `with uow(commit=False):` marks a read-only block; it rolls back on exit.

## Why

Before this, saving was a side effect of events. `Video` raised
`VideoCreated(self)` and `VideoUpdated(self)`, and `AddVideoHandler` and
`SaveVideoHandler` wrote it. That had two problems:

- **A change that forgot its event was never saved**, silently.
- **Events carried a live, mutable object.** `_transition` raised
  `VideoUpdated` before each method finished changing the video (`attempts`,
  `file_path`, `error` were set after it), so an event's content changed after
  it was raised. It worked only because the save handler read the object later
  in the same transaction; an event ever published would show the wrong state.

Two rules fix both: events are value facts, and the unit of work owns
saving.

## How it works

```python
# repository: the only two doors in and out
def add(self, video):        # INSERT now (flush), then track
    ...
    self.seen[video.id] = video

def get(self, video_id, *, lock):
    row = self._session.get(VideoORM, video_id, with_for_update=lock)
    ...
    if video_id not in self.seen:          # a second get: the same object
        self.seen[video_id] = self._to_domain(row)
    return self.seen[video_id]

# unit of work
def collect_events(self):
    return [e for v in self.videos.seen.values() for e in v.collect_events()]

def commit(self):
    for video in self.videos.seen.values():
        self.videos.save(video)
    self._session.commit()

# bus, after every handler
handler(message)
queue.extend(self._uow.collect_events())
```

- **New object → `add`; existing object → `get`;** the commit saves both.
  `Video.create` is plain Python, so only the handler knows a new video exists.
- **A second `get` returns the tracked object.** A fresh copy would replace the
  changed one, and the commit would save the stale state.
- **`add` writes at once** (flush), so a lost race on `uq_videos_source_key`
  raises `DuplicateVideo` inside the handler.
- **Mappers stay pure.** `_to_domain` / `_to_orm` translate; tracking lives in
  `add` and `get`.
- **The worker** picks an id in `uow(commit=False)` and reads the URL with
  `get(lock=False)`, claims in its own transaction, downloads outside any
  transaction, then records the result
  ([0002](./0002-single-download-worker.md)).

## Rules

- An event holds only immutable values: ids, enums, `str`/`int`/`datetime`,
  `tuple`/`frozenset`, frozen value objects whose fields follow the same rule.
  `SourceMetadata.raw` is a `dict`, so it can't go into an event as it is.
- In a domain method: check, then change, then raise the event last.
- Commands lead to events; events lead only to events, never to commands.
  Handlers return nothing, so an event handler can't send a command.
- Event handlers react; they don't change the aggregate that raised the
  event. Several handlers changing one aggregate would make their order
  matter.
- Anything leaving the process (HTTP, a message broker) goes through an
  outbox table, written in the same transaction. Deleting a failed video's
  files inside the transaction is the accepted exception: a failed commit
  after the delete only costs a re-download.

## Failure modes

| Case | What happens |
|---|---|
| A handler forgets to return its events | Can't happen: handlers return nothing; the bus collects. |
| A new finder returns a `Video` | `tests/unit/adapters/test_repository.py` fails. |
| One handler of a command fails | The whole transaction rolls back: command and events, all or nothing. |
| A query after a change, in the same unit of work | Sees the state before the change: writes reach the database only at commit. No code path does this. |
| `get(lock=False)`, then `get(lock=True)` of the same video, one block | The lock is taken, but the object is the first, unlocked read, which may be stale. Same as any identity map. No code path does this. |
| The commit fails | Nothing is saved, as before. |

## What we give up

- **One redundant `merge` per `add`** at commit, and one SELECT per saved
  video (SQLAlchemy's identity map holds rows weakly).
- **"Impossible" becomes "caught":** forgetting to track fails a test instead
  of being impossible.
- **The bus needs a unit of work** and runs only inside `with uow:`.

## Alternatives

- **Keep the persistence events, fix the ordering.** Small, but
  "events are immutable" stays false for the two events that mattered most.
  Rejected.
- **A deep copy of the aggregate in each event.** Copies it when the event
  is made. A patch over shared mutation, not values by construction. Rejected.
- **Handlers return `video.collect_events()`.** What we had first; a handler
  that forgets the `return` drops its events silently. Rejected for the bus
  collecting events.
- **Track inside `_to_domain`**, so every row turned into a `Video` is
  tracked. Mixes mapping with tracking. Rejected; finders return ids instead.
- **Inject only `collect_events` into the bus** instead of the unit of work.
  Narrower, but an odd shape for one method. Rejected.
- **A transaction per handler**, where events fail independently.
  Partial failure is hard to recover (seven of eight handlers ran: now what?).
  Rejected for all-or-nothing.
- **Imperative mapping** (SQLAlchemy maps `Video` itself). Makes forgetting
  impossible, and drops `save`, the mappers and our identity rule. Costs a
  rewrite of the ORM layer, an instrumented domain class, a composite for
  `SourceMetadata`. **The route if "caught" stops being enough.**
