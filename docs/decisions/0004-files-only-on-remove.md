# 0004 · Files only on remove; no domain event raised

> **Accepted** 2026-12-07 (proposed 2026-11-17) · Built in PR #26. Both
> proposals were changed in the deciding; see "Decided instead" in each.
> Updates [0003](./0003-unit-of-work-saves-loaded-videos.md).

## Before this decision

Removing a video only marks it `REMOVED`; the worker deletes its files, then
the row, outside any transaction. One file deletion still runs inside a
transaction: when a download fails for good (`MarkFailed`, or `ResetDownload`
with its attempts used up), `Video` raises `VideoFailed`, and
`DiscardFilesHandler` deletes the partial files before the commit.

If that commit fails, the files are gone but the video is still
`DOWNLOADING`. The reset at the next worker start puts it back to `PENDING`,
and it downloads again from scratch. Only a partial download is lost.

## Proposal 1: the worker deletes partial files after the commit

The draft proposed this:

```python
with uow:
    bus.handle(MarkFailed(video_id=video_id, reason=reason))
downloader.discard(video_id=video_id)
```

Built and dropped: the reset at startup then had to read the status back to
learn whether it had failed the video, guessing a fact the aggregate had
already stated, and file work was woven through every worker step.

**Decided instead: a failure deletes nothing.** A video's files are deleted
when, and only when, it is removed: the purge is the one place that deletes
them.

- **Retry** resumes from the partial files rather than starting over.
- **Remove** deletes them in the purge, as for any video.
- **Cost:** a failed video holds its partial files until it is retried or
  removed; it shows as failed on the Add page.
- **Videos failed before this:** their files were already deleted.
- **A bad partial file** (a retry resuming from it): yt-dlp checks sizes on
  resume and restarts fragments; not seen.
- **The outbox** ([0010](./0010-outbox.md), proposed) was weighed for this and
  left for its first real consumer.

## Proposal 2: no domain event, the mechanism stays

With nothing deleted on failure, `VideoFailed` has no handler left, and it
is the only event. Everything else is a command.

Where the product could ever want events, and why these events would not
serve it:

| Idea | Why the in-transaction events don't fit |
|---|---|
| Notification when downloads finish (browser or phone push) | Must go out after the commit, or it reports a video that then rolls back. Needs an outbox table the worker reads. |
| Webhooks to home automation | Same: an outbox. |
| Live updates instead of polling | The API and the worker are separate processes; an in-process event can't reach the browser. |
| Processing after a download (subtitles, audio, search) | Mostly outside the scope ceiling ([0001](./0001-gui-design.md)); it would be a worker step anyway. |

The draft proposed removing the mechanism too: `Video.events`,
`collect_events` and the event half of the message bus.

**Decided instead:** remove `VideoFailed` and `DiscardFilesHandler`, and keep
the mechanism with no event in it (`event_handlers` is empty). The reason:
when an event comes, it is added to what is there. Its first consumer
(notifications, webhooks) would need an outbox written at the commit, with
its own decision. The tests of `collect_events` use an event defined in the
test.

This is a deliberate exception to "no speculative code"
([conventions](../reference/conventions.md)): the mechanism is small and
tested, and the outbox ([0010](./0010-outbox.md)) builds on `Video`'s event
list, moving only the handling after the commit.
