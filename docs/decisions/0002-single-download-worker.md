# 0002 · One download worker: no jobs table, no leases

> **Accepted** 2026-11-08 · Built and released in v0.1.0. This record
> describes what was built; the parts planned but dropped on purpose are
> under *Not built*.

## Decision

Exactly one download worker runs, inside the app container next to the API.
The queue is the `videos` table itself. There is no jobs table, no Redis, no
lease, no heartbeat, no fence timer and no claim token. If the worker
crashes, the video it was downloading goes back in the queue when the worker
starts again.

## Why

An earlier design had a jobs table, leases, a heartbeat, a fence timer and a
claim token. All of it was safety for **several workers running at once**:
the lease stops two workers taking the same video, the heartbeat keeps the
lease alive, the fence timer kills a frozen worker before another takes
over, and the token rejects a late result from the worker that lost.

We run one worker, and nothing needs more. Downloads are limited by
bandwidth and by the sites' rate limits, and parallel downloads from one
address make bot checks more likely, not less. Meanwhile that safety cost a
heartbeat thread, a timer, a token on every write and a second aggregate,
plus bugs that only a second worker could cause.

## How it works

- **Claim:** the oldest `PENDING` video becomes `DOWNLOADING` and its
  `attempts` go up by one, in one short transaction (`StartDownload`, which
  locks the row with `SELECT … FOR UPDATE`). Counting attempts at the claim
  means that a video which crashes the worker every time still uses them up.
- **Download:** yt-dlp runs in the worker process, outside any transaction.
  A download takes minutes, and a transaction open that long would keep a
  database connection idle and its row locked.
- **Result:** in a second transaction, `MarkReady` saves the file and its
  details, or `MarkFailed` saves the error. A failed video stays failed until
  the user retries it: yt-dlp already retries a dropped connection, so the
  errors that get through are mostly ones a retry would not fix.
- **Retry:** the user sends a failed video back to `PENDING`, one at a time
  or all failed ones at once, and its attempts start again from 0.
- **Worker start:** every `DOWNLOADING` video goes back to `PENDING`, or to
  `FAILED` once it has had 3 attempts (`Video._MAX_ATTEMPTS`). With one
  worker, a `DOWNLOADING` video at start can only belong to a worker that is
  gone.
- **Stopping (SIGTERM):** the worker exits at once (`SystemExit(143)`) and
  writes nothing; the next start puts its video back in the queue.

## Failure modes

| Case | What happens |
|---|---|
| The worker is killed mid-download | The video stays `DOWNLOADING` until the worker starts again. The reset then puts it back in the queue, and yt-dlp resumes from its `.part` file. |
| A crash after the file is written, before the commit | The video is not marked `READY`. The next attempt finds the file yt-dlp already finished and saves it. |
| The database is down at the commit | The transaction rolls back and the worker stops; after a restart, the reset puts the video back in the queue. |
| A download hangs, or the worker freezes | Nothing notices until the worker is restarted. **Accepted.** |
| A video that kills the worker every time | It fails after 3 attempts, because they are counted at the claim. |
| A second worker on the same database | **Not safe:** a starting worker resets the other's download in progress. Compose cannot start a second copy of the app container, because its port is fixed. |
| The same link sent twice at once | The unique index refuses the second insert (`DuplicateVideo`), and the link is answered as already saved. |

## What we give up

- Running several workers.
- Noticing a frozen worker or a hung download on its own.
- Attempt history: only the count and the last error are kept.

## Not built

Planned when this was accepted, and dropped on purpose on 2026-11-17:

- **yt-dlp in a child process with a deadline,** so a hung download could
  be killed. Restarting the worker ends a hung download too, and keeping
  yt-dlp in the worker's own process is simpler.
- **Retrying a video after an error.** Why: see *Result* above.
- **Treating outside errors (no network, a bot check) apart,** so they
  would use no attempt. When many videos fail at once, for example while the
  network is down, the user retries them all together instead.

## Alternatives

- **Keep the earlier design.** It is safe with several workers. Rejected
  because we run one, and it was the most complex code we had.
- **Redis as the queue.** Rejected: it is a second store that must agree
  with Postgres, and creating a video and queueing it could no longer be one
  transaction.
- **A Postgres advisory lock per claim,** which Postgres releases when a
  worker's connection dies. Several workers could then take over each other's
  videos with no heartbeat. **This is the route if we ever scale.** Each
  claim would also need its own download folder: if Postgres restarts
  mid-download the lock is lost, and two workers could write the same files.
- **An advisory lock at worker start,** so that a second worker exits. It
  would add code to guard against a mistake self-hosters rarely make, so it
  is rejected for now.

Not decided here: fair order between users (there is one user, with no
login), and the message bus, unit of work and repository the worker uses
([0003](./0003-unit-of-work-saves-loaded-videos.md)).
