# 0001 · GUI design

> **Accepted** 2026-10-21 · Built; released in v0.1.0. Updated 2026-11-17:
> logins and per-video visibility were cut; neither is built. Tags came later
> ([0006](./0006-tags.md)). The frontend's code rules are in
> [`reference/frontend-patterns.md`](../reference/frontend-patterns.md);
> what is still to build is in [`PROGRESS.md`](../PROGRESS.md).
>
> **Note 2026-12-13:** in fullscreen the details come back on a mouse move,
> a shortcut key, Tab or a pause; a swipe or a scroll changes the video
> without showing them. Next and previous have no button: a scroll or a
> swipe, or the filmstrip on wide screens.
>
> **Note 2026-12-14 ([0013](./0013-shorts-and-videos.md)):** the Library
> shows Shorts or Videos. Videos have wide tiles of their own, in the
> Library and the Feed's filmstrip, so a video known to be wide gets a wide
> tile, and the "wide" badge is gone (the exceptions are in 0013's failure
> modes). The Feed's `v` (Shorts or Videos) has no control of its own while
> a video plays: the Library's switch is its control.

## Decision

| Topic | Decision |
|---|---|
| Devices | **Responsive**: one codebase for phone and desktop. |
| Stack | **SvelteKit and Tailwind**, built as a static site (`adapter-static`) and served by nginx. No Node at runtime. |
| Location | **`frontend/`** in this repo. |
| Speed | Judged by how it feels: time to first frame, swipe latency, smoothness on a cheap phone, memory over a long session. The work is in preloading the next video and cursor pagination. |
| Self-hosted | No external fonts, CDNs or analytics. Many instances run on a LAN with no internet. |

## Why SvelteKit

The Feed holds real client state (the current video, keyboard shortcuts, a
player that must not be torn down by a page update), and the API stays pure
JSON, so the UI is replaceable and its types are generated from the OpenAPI
schema. Server-rendered pages with HTMX were the alternative; they suit the
list and form screens but not the Feed.

## Screens

Three destinations in a top bar (a bottom bar on a phone):

- **Feed (home).** One video at a time, scrolled, swiped or stepped with
  `j` / `k`.
- **Library.** A grid of every ready video. Picking one opens the Feed on it,
  in the same order.
- **Add.** A box for several links at once, one per line, beside the queue:
  what is waiting or downloading, and failed videos with their error.

### Where the details go

| Case | Details |
|---|---|
| Landscape, wider than a phone | In a row below the video |
| Portrait or square, wider than a phone | Beside the video |
| Phone | Over the bottom of the video |
| Fullscreen | Over the video; faded out while playing, back on any input |

Below when the window has spare height, beside when it has spare width, over
the picture only when there is no room or it is fullscreen.

## Look

**The "tool" look:** monospace chrome, dark by default, one orange accent, a
footer of key hints, uniform tall tiles, a filmstrip of what is next in the
Feed.

- **Content first.** The video and thumbnails carry the screen; few elements,
  no heavy borders, shadows or decoration.
- **Every keyboard shortcut also has a visible control,** for mouse and touch.
- **Status stays visible but quiet;** empty and error states get a plain
  sentence.
- **The look stays swappable.** Colours, fonts and sizes are theme tokens in
  one file; components use tokens only. The interaction model (keyboard first)
  is the costly part to change later.

## Behaviour

- **Phone:** videos are fit (letterboxed), never cropped.
- **Sound:** videos start muted, because browsers block autoplay with sound.
  An unmute control is shown and the choice is remembered in the browser.
- **End of the Feed:** it stops after the last video with "You're all caught
  up". Nothing loops or repeats; starting again reloads the list.
- **Order:** newest first (default) or oldest first. The Library and the Feed
  share the list, so the Feed continues exactly where the Library was.
- **Library tiles:** one uniform grid of tall tiles. A landscape thumbnail
  fills its tile by cropping the sides and carries a small "wide" badge.
- **Remove:** removing a ready video deletes its row and its files, after a
  confirm step.
- **Media URLs:** the API returns ready-made `playback_url` and
  `thumbnail_url`; the client never sees storage paths.

## Scope ceiling

No search engine, recommendations, ranking, view counters or social features.
Anything beyond plain lists needs its own decision.
