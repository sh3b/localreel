# 0005 · A link per Feed video

> **Accepted** 2026-11-29 · Built in PR #10; released in v0.2.0.
>
> **Note 2026-12-13:** `j` and `k` dismiss "gone"; "caught up" is left with
> `k`, or with `g` to start over.

## The problem

The Feed's address is always `/`. A reload, a bookmark or a shared link opens
the Feed at its first video, not the one that was playing.

## Decision

### The address

- `/?v=<id>` names the video shown, plus `&sort=oldest` when the sort is not
  the default. `/` with nothing still opens the Feed at its first video.
- Moving to another video **replaces** the address without loading a new
  page (a shallow `goto`): `goto(url, { shallow: true, replace: true })`. It
  adds no history entry, so Back still leaves the Feed instead of stepping
  through every video watched. A shallow `goto` still counts as a navigation
  and would cancel one the user started, so the Feed skips the write while
  one is under way, and writes only when the address differs (otherwise its
  own write would set it off again). `replaceState` would avoid both, but it
  is deprecated in SvelteKit 3.1.
- **The Feed reads the link from `location`,** not `page.url`: a shallow
  address leaves `page.url` at the one the page opened with, so Back from
  another page opened the first linked video, not the one left.
- A click on the Feed's own link drops `?v=`; the write after that
  navigation puts it back.
- One effect on the Feed page writes the address, from `stream.current` and
  `stream.sort`. Nothing else writes it, so the Library's "open this video"
  (`stream.go(index)` and then the Feed) needs no change.

### The API: two read-only additions

- **`GET /api/videos/{id}`** returns one `VideoCard`, the shape the list
  uses. Only a ready video; a waiting, failed, removed or unknown one is a 404.
  It sits next to `list_videos` in `views/videos.py` and shares its columns.
  An id that is not a UUID is a 422. The Feed never asks for one: it takes
  anything but a UUID as gone, since `v=queue` would reach
  `/api/videos/queue`. An empty `v` is no link.
- **`before=<id>` on `GET /api/videos`**, the mirror of `after`: the videos
  just before that one in the chosen order. Newest first, that is
  `id > before`, ascending, flipped before it is returned, so the items come
  in Feed order either way. `after` and `before` together is a 422.
- `VideoPage` keeps its shape. `next_cursor` continues in the direction
  asked: after a `before` page, it is the first item's id, and `null` means
  there is nothing earlier.

### The stream

`VideoStream` keeps one list and one position, and gets a second cursor.

- **`openAt(id, sort)`:**
  - The video is in the loaded list, in that sort: move there.
  - Otherwise: fetch it, make it the whole list, with both cursors set to its
    id, and load the page after it and the page before it.
  - It is gone (404): start at the top, and the Feed says so (below).
- **`loadEarlier()`:** near the first loaded video, load the page before it,
  put it in front of the list, and add its length to the position, so the
  same video stays shown. `go` calls it the way it calls `loadMore` near the
  end. `fromStart` (like `complete`) says nothing is left before.
- **Late answers:** an earlier page goes through the same `#generation` check
  as the others, so a restart drops it. It is also dropped once the list runs
  from the first video: a reload from the top can land while it loads, under
  the same generation, and the page would then be in the list twice.
- **A failed earlier page** sets `earlierFailed`, and the Feed says "The
  earlier videos could not be loaded." with "try again", as it does for the
  next videos.
- **Unchanged:** `restart`, `refresh`, `remove` and the caught-up state.

### The Feed page

- On open it reads `v` and `sort` and calls `stream.openAt`; without `v` it
  calls `ensureLoaded` as now.
- **A video that is gone:** a `StatePanel`, "That video is no longer in your
  library.", with "go to the Feed", which shows the Feed from its first
  video. It uses the panel the Feed already shows for a message with one
  action.
  `j` and `k` dismiss it too, as they do "caught up".
- **A panel takes only its own keys.** While "gone" or "caught up" covers the
  video, `x`, space and the rest do nothing; before, `x` on "caught up" could
  remove a video not shown.
- **The address waits** while a link opens and while "gone" shows, so it
  never names a video the page is not showing.
- **Try again** after a failed load retries what failed: the link when
  opening it failed, otherwise the list from the top ("back to the start").
- **Caught up** says "That was the last video.", with no count: after a
  link, the videos before it may not be loaded.

## Not in this

- **A shuffle.** Truly random order can't page at all. A seeded one
  (`md5(seed || id)`, the seed in the address) could, with its hash as the
  cursor. Cursors stay plain video ids until a shuffle is decided; the API
  changes then.
- **Refresh after a link.** Opening the Library reloads the first page, and a
  Feed further down than that starts at the top again. That is the case today
  for a Feed scrolled past 24 videos; a link only makes it easier to reach.
  It stays as it is.

## Tests

- **Backend, integration:** the one video (ready, waiting, removed, unknown
  id); `before` in both sorts, at the start, and in the middle; `after` with
  `before` refused.
- **Stream, `stream.spec.ts`:** `openAt` when loaded, fetched and gone; an
  earlier page keeps the same video shown; a late earlier page after a
  restart is dropped; `fromStart` at the first video.

## If built

One branch, one commit per layer: the API, then the stream, then the Feed
page. This record moves to **Accepted** with the commits named.
