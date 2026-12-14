# 0013 · Shorts and Videos

> **Accepted** 2026-12-14 (proposed 2026-12-13).

## The problem

The library mixes tall clips with wide videos, and they are watched in
different moods: a run of tall clips in the Feed, or one wide video at a
time. There is no way to see only one kind.

## Decision

### Two kinds, by shape

- **A Short** is portrait or square. **A Video** is landscape: more than 1.1
  times as wide as tall. The margin keeps a nearly square video from
  counting as wide.
- A video whose size is unknown counts as portrait, so as a Short; most
  saved videos are tall.
- Length plays no part. YouTube also limits its Shorts to 3 minutes; here a
  tall video of any length is a Short.
- The names are YouTube's ("Shorts" and "Videos"), since they are the ones
  people already know.

### The video decides its shape

- The rule is one function in the domain, `VideoShape.of(width, height)`,
  which returns `portrait`, `square` or `landscape`.
- A video gets its shape when it is marked ready, from the width and height
  yt-dlp reported, and keeps it. Before that it has none. It is stored in
  the `shape` column, so the filter is a plain comparison, and the card
  carries it as `VideoCard.shape`.
- A migration fills the shape of the videos already downloaded, with a copy
  of the rule in SQL. A migration must not change when the app's code
  does, so the copy is on purpose.
- The frontend no longer works out a shape from the width and height. It
  reads `shape` for the Feed's layout, so the layout and the filter can
  never disagree. The Feed still uses the width and height to size the
  video's box.

### API

- `GET /api/videos` and `GET /api/tags` take `kind=short` or `kind=video`,
  so the counts match the list shown.
- Without `kind`, both kinds are listed. The default of Shorts is the UI's
  choice, not the API's.
- It combines with the other filters: a video must match all of them.

### Screens

- **Library tiles:** tall among Shorts, as before; among Videos, wide
  (16:9) and bigger, one per row on a phone. The Feed's filmstrip follows
  the same rule. The "wide" badge is gone: the Library's Shorts hold no
  wide videos, and among Videos every one is wide.
- **Library:** the bar shows `show: shorts videos` beside `sort: newest
  oldest`, and starts on shorts. Key `v` switches. On a phone, each of the
  two shows only its current choice, and a tap moves to the next, since the
  bar has no room for all four words.
- **Feed:** it plays what the Library shows, as it does for tags. Its top
  bar says `videos` while it plays them, and `v` switches there too. The
  Feed has no switch of its own while a video plays, as it has no tag
  filter: the Library's switch is the control. Only its empty panel offers
  the other kind. This is a deliberate exception to 0001's "every
  keyboard shortcut also has a visible control", since the Feed has no room
  for one on a phone.
- **Address:** `?kind=video` while on Videos; the default is left out, as
  `sort=newest` is.
- **Like the order, the kind is not a filter:** "show all shorts" (or "show
  all videos") clears the tags and the uploader, and keeps both.
- **None of a kind:** an unfiltered list with none of the kind shown says
  so ("No shorts yet.") and offers the other kind, with `v`. It replaces the
  first-run panels ("Your library is empty.", and the Feed's "Nothing here
  yet"), since an empty list of one kind no longer means an empty library.
  A filtered list with none says "No shorts match this filter." (or "No
  videos"), naming the kind shown. The header's count keeps saying "videos"
  for either kind (the owner's choice).

## Failure modes

- **A video yt-dlp reports with the wrong size** lands in the wrong kind.
  It can still be found under the other one.
- **A size of 0** counts as unknown, so as portrait, as a missing size
  does.
- **Switching the kind while a page is loading:** the stream restarts, and
  its generation check drops the late answer, as for any other change of
  list.
- **Switching the kind while a link is opening:** `v` works on the empty
  Feed, so it can restart the stream before the link's video arrives. A
  late answer, even a failure, then reports nothing for the list that was
  replaced.
- **Switching the kind on a failed load:** `v` works on the "could not be
  loaded" panel too, and the switch forgets that a link failed, so "try
  again" retries the list shown.
- **An address from before this change** names no kind, so it opens
  Shorts. If it names a wide video, that video plays first among Shorts,
  with a tall filmstrip tile; the videos after it are Shorts. Accepted:
  there is one user, and such addresses go away as they are replaced.
- **`v` in fullscreen** does nothing: the list empties while the other kind
  loads, and the browser would leave fullscreen with the video it showed.
- **Back to an address of the other kind:** the stream compares the kind
  when it decides whether the address names the list shown, so it loads
  that kind instead of refreshing the one it had.

## Alternatives

- **Tall and Wide as the names.** They are neutral, but they are less
  familiar than YouTube's words.
- **Working the shape out in SQL on every read,** with no stored column.
  Tried first, then rejected: the rule became a SQL `CASE` hidden in the
  view, hard to read, while it belongs to the video.
- **A property on the video only,** with nothing stored. The Library's list
  is filtered and paged in the database, which cannot call a Python
  property.
- **Working the shape out in the frontend**, as the tile's "wide" badge
  did before. Rejected: the rule would live in two places, and they could
  drift apart.
- **A third choice showing both kinds.** It was not asked for, and the API
  already allows it.

## Tests

- **Domain:** `VideoShape.of` for tall, wide and square sizes, at both
  boundaries (1100×1000 is square and 1101×1000 landscape; 900×1000 is
  square and 899×1000 portrait), and for unknown and zero sizes; a video
  gets its shape when it is marked ready, and has none before.
- **Repository:** the shape is saved and read back.
- **View:** each shape on a card; Shorts and Videos listed apart; a kind
  and a tag together, across pages; the tag counts within one kind.
- **Migration, by hand:** on a copy of a real library (322 ready videos, 26
  failed), every downloaded video got the shape `VideoShape.of` gives (317
  portrait, 4 landscape, 1 square), the failed ones none; then down and up
  again, with the same result.
- **API:** `kind` on both endpoints; an unknown kind is a 422.
- **Frontend:** the address reads and writes the kind, with Shorts as the
  default; the list's query carries it; the kind does not count as a
  filter; the stream opens the other kind from the top; a link whose list
  was replaced before it failed reports nothing.
- **By hand, in Chrome:**
  - the Library at desktop and phone width, `v`, and a tap on the phone's
    switch;
  - the Feed through the nav and its top bar, `v` on "all caught up", `v`
    doing nothing in fullscreen, "show all shorts" keeping the kind, and
    Back to a `?kind=video` address;
  - the Library's "No shorts match this filter." and "No videos match this
    filter.", with "show all …" keeping the kind;
  - the empty Shorts panel;
  - the wide tiles of Videos at both widths (one per row on a phone), the
    arrow keys moving through them, the tall tiles coming back on Shorts,
    and a square Short cropped in its tall tile;
  - the Feed's filmstrip, wide on Videos and tall again after `v`, at
    desktop width.

  Not checked by hand: `v` on "could not be loaded" and `v` while a link
  opens, since they need the server down (the stream's test covers the
  second); and the empty Videos panel, the same component as the Shorts
  one.
