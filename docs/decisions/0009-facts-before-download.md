# 0009 · The site's facts before a download: the aggregate decides

> **Proposed** 2026-12-06. Nothing of it is built.

## The problem

Some rules about a video depend on facts only the site knows: whether it is
a live stream (it would record until the stream ends, holding the one
worker), how long it is, how big. Today those facts arrive only with the
download itself: `YtDlpDownloader.download` asks yt-dlp to extract and
download in one call, so nothing can decide anything in between.

A first attempt put "refuse a live stream" in the downloader adapter, and
was taken out: **business rules live in the domain.** The `Video`
aggregate decides; an adapter only reports facts. This record is about how
the facts reach the aggregate before the download.

## What can't change

- **No transaction spans yt-dlp.** A database transaction can't include an
  outside system, and holding one open across a network call would lock the
  row for minutes. Each step commits its outcome as a state of the aggregate,
  and a crash between steps is recovered from that state (0002's reset).
- **Saving a link stays fast and offline-safe:** `SubmitURL` touches the
  database only (a paste of up to 100 links).
- **One worker** (0002).

## Options

### A. Fetch the facts when the link is saved

The Add request asks yt-dlp, then `Video.create` decides with the facts.

- Each link waits seconds for yt-dlp: a batch of 100 takes minutes, past the
  Add page's 10-second limit.
- No network, no saving a link.
- 100 requests in a burst, from the address that downloads later: bot
  checks.
- The facts can be hours old by the time the worker downloads (a stream ends,
  a premiere starts).

### B. Facts at the start of the download, in the same yt-dlp session

The worker, after the claim (`start_download`):

1. the downloader **extracts** the facts, without downloading
   (`extract_info(url, download=False)`); no transaction is open;
2. the facts go to the aggregate in its own transaction:
   `video.check(facts)`. `Video` decides: refuse (the video fails with the
   reason), or carry on;
3. carrying on, the downloader **downloads from the same facts**
   (`process_ie_result(info, download=True)`): one extraction, not two;
4. `mark_ready` or a failure, as today.

- Facts as fresh as they can be: a stream that went live five minutes ago is
  seen.
- No new status, no new table; one more transaction per download.
- The downloader's contract changes into two calls, extract then download,
  with the facts carried between them.
- Nothing is known before the video's turn comes, so the Add queue can't show
  a video's length while it waits.

### C. A status for "checked"

A new state between waiting and downloading: PENDING → CHECKED → DOWNLOADING.
The worker first checks a waiting video (a quick yt-dlp question), and `Video`
decides: refused (FAILED) or CHECKED. Downloads take CHECKED videos.

- The Add queue can show facts (length, title) before the download.
- **With one worker, checks run only between downloads,** never during one:
  a 12-hour download holds them too.
- The facts can be stale by download time, so a live check belongs at the
  download anyway, which is B.
- A new status: every state rule, removal, retry and reset learns it.

### D. An outbox, or a jobs table

`SubmitURL` saves the video and a job ("check facts") in one transaction; the
worker runs jobs by type, with retries per job.

- One mechanism for many kinds of background work: facts, downloads,
  notifications (those need an outbox: 0010).
- It is the machinery 0002 removed for one worker: a jobs table and its
  loop, leases, idempotent steps.
- Worth it when there are several independent kinds of work.

Note: the `videos` table already works as an outbox. Saving a PENDING video
*is* writing "download this" in the same transaction as the change, and the
worker is the loop that picks it up.

## Leaning

**B** for rules that need fresh facts (live streams; perhaps later a length or
size limit as a setting): the aggregate decides at the last moment, with no new
status or table. **C** only if seeing facts in the queue before the download
matters to the user. **D** when a second kind of background work comes, such
as notifications.

## B, in the aggregate

`Video.check(facts)`: a new transition, allowed only while DOWNLOADING. The
facts are a value object (`SourceFacts`: live status, duration, perhaps size)
that the adapter fills and the aggregate judges.

| Transition | Status | `download_started_at` | What `check` adds |
|---|---|---|---|
| `create` | PENDING | none | — |
| `start_download(at)` | DOWNLOADING | `at` | — |
| `check(facts)`, refused | FAILED, with the reason | cleared (leaving DOWNLOADING) | the rule: live, so refused |
| `check(facts)`, accepted | DOWNLOADING | unchanged | nothing; the download goes on |
| `mark_ready` / a failure / `reset_download` | as today | cleared | — |
| `retry` | PENDING | none | checked again at the next download |
| `remove` | REMOVED | none | — |

A refusal is a failure like a site's refusal: the same FAILED status and
reason, retry allowed (a live stream that has ended downloads on retry).

## Failure modes, for B

- **The worker dies between the facts and the decision:** nothing was
  decided; the video is DOWNLOADING, so the reset at start puts it back to
  PENDING and it is checked again.
- **It dies after a refusal commits:** the video is FAILED with its reason;
  nothing to redo.
- **The site can't be reached while extracting:** an error, as a download
  error today: the video fails with yt-dlp's reason; retry.
- **The facts change between the check and the download** (seconds apart):
  accepted. B is as fresh as it gets.
- **A site gives no live status** (Facebook, Instagram): nothing to refuse;
  it downloads as today.

## Questions

1. B, C or D, or B now and D with a second kind of background work?
2. Which rules to start with: live streams only? A length or size limit
   (a setting in `.env`) too?
3. Should a refused video be FAILED, like a site's refusal, or a status of
   its own ("refused"), so it doesn't sit among real failures?
4. Which facts go in `SourceFacts`: live status and duration only, or also
   the size estimate and title?
5. A refused live stream: retry by hand once it has ended, or should the
   reason say so and nothing more?
