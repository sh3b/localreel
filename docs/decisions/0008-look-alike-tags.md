# 0008 · Look-alike tags

> **Proposed** 2026-12-05. Research only; nothing of it is built.
> Neither method below is used for now (0006). Revisit if
> duplicate tags show up in real use.

## The problem

Two tags for one idea (`#recipe` and `#recipes`, `#film` and `#movie`) split
a filter in two. The tag box (0006) lists existing tags as you type; this
record is about going further: telling you that a new tag looks like one you
already have.

## What was tried, 2026-12-05

All on 1,457 distinct site tags: yt-dlp's `tags` of the 313 YouTube videos in
a copy of one real library, lowercased, spaces as `-`. Every example and
number below is from that run; a few examples that say more about the library
than about the method are described instead of quoted.

### 1. A stemmer: groups by spelling

The Snowball rules cut word endings to a root (`recipes` → `recip`). Postgres
has them built in (`ts_lexize('english_stem', word)`); in Python they are the
`snowballstemmer` package. Same results either way.

- 65 groups. Right: `recipe = recipes`, `photo = photos`,
  `parent = parenting = parents`, `programing = programming`.
- Wrong: `kind = kindness`, `developer = development`. It joins `program`
  with `programming` and keeps `programmer` apart, while a person sees
  `programmer = programming`, and `program` as something else.
- Stemming a multi-word tag as a whole (`to_tsvector`) lost word order and
  short words: two tags with the same words in another order matched, and
  tags made only of short words such as `from` or `why` matched each other,
  as nothing was left of them. Stemming each word in order avoids that.
- 10 ms in Postgres, 38 ms in Python, for all 1,457.
- **Why not:** it follows spelling, not meaning.

### 2. Small embedding models: groups by meaning

Run in a throwaway Linux VM with no host folders shared, so no package ran
on the host.

- `model2vec` with `potion-base-8M` (30 MB, numpy only, MIT) and `fastembed`
  with `bge-small-en-v1.5` (65 MB, ONNX). Similarity, 1 is the same meaning:

  | Pair | potion-base-8M | bge-small |
  |---|---|---|
  | programmer ~ programming | 0.81 | 0.90 |
  | program ~ programming | 0.55 | 0.80 |
  | recipe ~ recipes | 0.82 | 0.94 |
  | cooking ~ baking | 0.50 | 0.86 |
  | cooking ~ programming | 0.17 | 0.65 |
  | football ~ soccer | 0.48 | 0.77 |

  `bge-small` rates nearly everything as close, so no cut-off separates
  right from wrong. `potion-base-8M` separates them better.
- `potion-base-8M` on all 1,457 tags: 1,060,696 pairs in 64 ms. Pairs at
  0.75 or more: 1,527; at 0.85: 530; at 0.90: 236.
- One-word tags, 48 pairs at 0.75 or more. Right: plurals and word forms
  (`trend = trending = trends`), typos (a misspelt name beside the right
  one), and synonyms no spelling rule finds (`film = movie`,
  `funny = hilarious`, `baby = infant`). Wrong: model numbers (two models of
  one product line, 0.88) and related topics (`comedy ~ comedian`).
- Multi-word tags: the same words reordered, or with "how to" in front,
  score about 1.00, but a broad tag beside a narrow one scores high too (a
  brand beside the brand plus one more word: 0.85).
- **Cost, measured:** 148 MB resident with the model loaded (24 MB
  without), about 135 MB of packages plus the 30 MB model in the image. No
  network at runtime if the model is built into the image.
- **Why not now:** what it adds over a plain "same beginning" check is
  mostly synonyms, the rarest duplicate for one person who sees their own
  tags as they type, for about 125 MB of memory on localreel's server at
  all times.

### Not tried

`pg_trgm` (spelling closeness, catches typos), `fuzzystrmatch` (words that
sound alike), Hunspell dictionaries (real word forms; the dictionary files
are not in the Postgres image), and a hosted AI service (needs internet and
a key, and sends the tags out).

## If it is taken up

- **A hint in the tag box, never a block.** Every method above sometimes
  joins words a user sees as different, so blocking would need an "allow
  anyway", which makes it a hint again. And it is not one video's rule: a
  check against every tag in the library on each save pulls in every other
  video.
- **Candidate:** `potion-base-8M` at 0.85 or more, in the read side, with
  the model built into the image at a fixed version. Measure again on a
  real library's tags first.
- **"Merge tag"** (0006, *Not in this*) fixes duplicates that got in, by the
  user's meaning, whichever hint is used.

## Repeating the test

A throwaway Linux VM with nothing shared, here with Lima:
`limactl start --name=tagtest --plain --cpus=2 --memory=2 template:debian-13`.
Inside: `python3-venv`, then `pip install model2vec fastembed` into a virtual
environment in the home folder (`/tmp` is cleared on restart). The tags go in
through standard input. `limactl delete tagtest` afterwards.
