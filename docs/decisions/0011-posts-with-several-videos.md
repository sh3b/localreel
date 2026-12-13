# 0011 · Posts with several videos

> **Proposed** 2026-12-07. Nothing of it is built.

## Where things stand

An Instagram or Facebook post can hold several videos or photos; yt-dlp
returns it as a playlist. Today yt-dlp's `match_filter` skips every item of
such a post before fetching it, and the downloader fails the post with "Posts
with several videos or photos are not supported yet" (released in v0.2.0). A
Facebook playlist holding a single video is refused too (rare).

## Proposal: each video as its own item

- The API still creates one row. The worker claims it, asks yt-dlp, and
  inserts a PENDING row per further video, one transaction each, keyed
  `instagram:<code>#2`, `#3`, … (same `id_by_source_key` check and unique
  index; a taken key is skipped). Then it downloads video 1 as today.
- New nullable column `source_item` (the video's position; empty means the
  first), used only by the downloader (`playlist_items`). Photos are skipped.
- No lock is held while asking yt-dlp or downloading; existing rows are
  locked only for their status change, as today.

## Failure modes

- The worker dies after inserting row 2: row 1 is reset and retried, row 2's
  key is taken so it is skipped, row 3 is created.
- Removing or retrying one video leaves the others.
- A post edited later can shift positions; accepted.
