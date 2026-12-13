# Progress

> Open work. What is built is in the README, the GitHub releases and the
> decision records.

## Next

1. **A design checklist in [review](./reference/review.md)** (proposed
   2026-12-06): business rules live in the aggregate; a transition table for
   every new field (where it is set and where it is cleared); where each rule
   lives; failure modes; a defence in proportion to the risk; the decision
   records the design was checked against.
2. **Decide [0009](./decisions/0009-facts-before-download.md):** the site's
   facts before a download (refuse live streams). Options A–D, 5 questions.
3. **Decide [0012](./decisions/0012-how-the-ui-is-tested.md):** how the UI is
   tested.

## Later

- **Less memory:** the worker as a thread of the API (about 50 MB less), or
  yt-dlp in a child process (built and dropped 2026-11-21: about 45 MB saved,
  not worth the process boundary). Worth it only together with a manual
  "cancel".
- **iPhone playback:** a download format setting; the best quality is often
  a format iPhones can't play.
- **Postgres in a host folder** instead of a Docker volume, for backups.
- **Disk space:** show how much the library takes and what is free.
- **Screen readers:** name remove and retry by their video; shorten what goes
  into an `aria-label` (a whole Facebook caption is read aloud);
  `ConfirmDialog` needs `aria-describedby`.
- **Say when a sent link is done:** on the Add page, each sent row turns
  `downloaded` or `failed`; today a quick download comes and goes between
  two polls.
- **Posts with several videos:** today they are refused; each video could
  become its own item ([0011](./decisions/0011-posts-with-several-videos.md)).
- **Notifications when a download ends,** sent after the commit through an
  outbox ([0010](./decisions/0010-outbox.md)).
- **Look-alike tags:** warn when a new tag looks like an existing one, if
  duplicates show up in real use ([0008](./decisions/0008-look-alike-tags.md)).

## Known issues

- **A very long video holds the queue for hours** (seen 2026-11-21: an 11.9 h
  recorded livestream). A live stream would never end. Options: refuse live
  links (0009), a size or length limit (a setting), a manual "cancel".
- **A yt-dlp bug looks like a refused video:** an unexpected `ExtractorError`
  (usually a site change) is logged and saved like a refusal. Option: mark it
  "(a yt-dlp error; a newer localreel may fix it)".
- **Keyboard focus gets lost around the Feed's fullscreen** (Tab only; the
  shortcuts work). The clicked button disappears, and the overlay fades while
  one of its buttons has focus. Options: focus the video area on
  `fullscreenchange`; keep the overlay visible while it holds focus.
- **TikTok can't impersonate a browser:** the image lacks `curl_cffi`; some
  TikTok videos may fail. Option: add it (bigger image; check amd64 and
  arm64).
- **YouTube sometimes refuses with 403** (seen 2026-11-18 and 2026-11-19); a
  retry fixed it. If it recurs: retry a 403 once, and log yt-dlp's warnings
  on a failure.
- **Another website can retry the failed downloads** (a form POST to
  `/api/videos/retry-failed`). Before login exists: CSRF protection and a
  `Host` check.

## Test gaps

- **Power cut right after `READY` commits:** the row is durable but the file
  may be truncated. Check playback and whether the video can be fetched
  again.
- **Instagram's username link:** nothing fails if the "Instagram only" check
  is removed (add a YouTube result with a `channel`).
