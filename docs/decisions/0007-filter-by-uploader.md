# 0007 · Filter by uploader

> **Accepted** 2026-12-03 · Built in PR #18; released in v0.3.0.
>
> **Note 2026-12-05 ([0006](./0006-tags.md)):** the stream's methods take the
> list as one value (`restart(list)`, `open(list)`, `openAt(id, list)`), and
> the empty panel is `NoVideosInFilter`, for any filter.

## The problem

The Feed shows who uploaded a video, but there is no way to see every saved
video by them.

## Decision

### Who an uploader is

- **`(source, source_uploader_id)`.** The site is `videos.source`, chosen over
  yt-dlp's extractor name: the same id on another site is someone else.
- **`source_uploader_id` is yt-dlp's `channel_id`, else its `uploader_id`.**
  It must never change for the same uploader. YouTube's `uploader_id` is the
  `@handle`, which its owner can rename, and its `channel_id` (`UC…`) never
  changes. TikTok's `channel_id` is its `sec_uid`. Instagram and Facebook
  have no `channel_id`; their `uploader_id` is the account's number
  (Facebook sometimes gives a `pfbid…` code instead, or nothing).
- **One per video.** Checked in yt-dlp 2026.11.23 for all four sites: at most
  one uploader, and it can be missing. A YouTube collaboration names the
  other channels in `creators`, by name only, with no id. The video belongs
  to the channel that uploaded it; the others are not matched.

### Storage: a column

- `SourceMetadata.uploader_id`, column `source_uploader_id`, index
  `ix_videos_uploader` on `(source, source_uploader_id)`. The downloader sets
  it, as it sets `uploader_url`.
- **The migration fills it for videos already downloaded,** from
  `source_raw` by the same rule. This differs from `source_uploader_url`,
  whose migration only added the column and whose older rows were filled
  once by hand with a SQL script: a video without an id would never show
  under its uploader, and the migration runs by itself at container start.
- **Not a JSON query** (`source_raw->>'channel_id'` in the view). Without an
  index it reads every ready video's saved data per request; with one,
  Postgres uses the index only while the query's expression matches it
  exactly, and the view would read yt-dlp's fields, which only the
  downloader does. `source_raw` is kept for everything else, so a field can
  be promoted later from it, with no new download.
- **Not an uploaders table:** it would need creating on download, a rule for
  renamed names and clean-up of uploaders with no videos left, for nothing
  wanted now.

### API

- `GET /api/videos?source=YOUTUBE&uploader_id=UC…`: only that uploader's
  ready videos, paged as before (`after`, `before`). One of the two without
  the other is a 422, in the shape of `after` with `before`; so is an empty
  `uploader_id`.
- `VideoCard.uploader_id`.

### UI

- **Feed:** with an `uploader_id`, the uploader's name opens the Library on
  their videos, and `↗` beside it opens their page on the site. Without one,
  the name is that link, as before. Key `u` does the same as the name. While
  filtered, the top bar says `by <name>`.
- **Library:** the bar shows `> by: <name> ×  sort: newest`; `×`, or key `u`
  while filtered, shows everyone again. Picking a tile plays their videos in
  the Feed.
- **The stream holds the filter beside the sort** (`restart(sort,
  uploader)`, `openAt(id, sort, uploader)`, `open(sort, uploader)`), so the
  Library and the Feed share it. Both show the name from
  `stream.uploaderName`: the name kept with the filter when tapped, so it
  shows before their videos load; a filter from an address has none, and
  the first video's is used.
- **Both addresses carry it, with the sort:** the Feed's
  (`/?v=…&source=…&uploader_id=…`) as before for the sort, and now the
  Library's (`/library?sort=oldest&source=…&uploader_id=…`), which carried
  neither. `listFrom` reads them, `listParams` writes them. A reload or a
  bookmark keeps the list; Back from the Library lands on the unfiltered Feed
  at the video watched. A bare `/library` (the nav, key 2) shows what was
  shown last.
- **Nothing left:** "No videos by this uploader are left." with "show all
  videos", on both pages (`NoVideosByUploader`).

## Known costs

- Tapping a name loads the Library's first page twice: the Feed restarts the
  stream, and the Library reloads it on opening, as it always does to show
  new videos. The second answer replaces the first.
- Whether Facebook gives one page the same `pfbid…` code on every video is
  unknown; yt-dlp's tests use a different page for each. If it does not, that
  page's videos show under several filters, never mixed with another's. The
  fix then is to store no id for `pfbid…` codes.

## Tests

- Downloader: `channel_id` over a YouTube handle; `uploader_id` without one;
  empty strings are `None`.
- View and API: one uploader's videos, the same id on another site left out,
  paging after and before, the 422s.
- Stream: the filter on every request, a link opened under it, `open`
  reloading the list shown or starting another, and the name shown (tapped,
  else the first video's, none when unfiltered).
- Addresses: read back as written, defaults left out, an unknown site or an
  uploader without an id ignored.
- By hand: the migration's fill on the dev DB (YouTube, TikTok, Instagram,
  Facebook, empty ids, no saved data), down and up again; the flows in a
  browser on desktop and phone, with the bar's name while the list loads and
  a tap between the name and `↗` reaching the video.
- The migration on a copy of the production data (322 ready videos:
  YouTube, Instagram, two Facebook reels): every one gets an id, YouTube's
  all `UC…`, Facebook's the page's number; no name or uploader page under
  two ids, no id under two names.
