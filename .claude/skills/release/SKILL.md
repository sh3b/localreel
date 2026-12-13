---
name: release
description: Release a new localreel version — bump the version in pyproject.toml and uv.lock through a pull request, then tag main so the image and the GitHub Release are published. Use when the owner asks for a release, a new version, or to publish the image.
---

# Release a localreel version

Release only when the owner asks. The owner picks the version; before 1.0,
new features raise the minor (0.1.0 → 0.2.0), fixes only raise the patch
(0.2.0 → 0.2.1).

## 1. Start from a green main

```bash
git switch main && git pull --ff-only
git status --short                      # must be clean
gh run list --branch main --limit 3     # last CI run passed
git tag --sort=-v:refname | head -1     # last release
git log --oneline <last tag>..main      # what goes in
```

## 2. Bump the version in a pull request

main is protected, so the version change goes through a pull request.

```bash
git switch -c release-X.Y.Z
uv version X.Y.Z                        # writes pyproject.toml and uv.lock
make openapi                            # the API shows that version
git diff --stat                         # only these three files
git add pyproject.toml uv.lock frontend/src/lib/api/openapi.json
git commit                              # "Release X.Y.Z", attribution line
git push -u origin release-X.Y.Z
gh pr create --title "Release X.Y.Z" --body "..."
gh pr checks <n> --watch
gh pr merge <n> --rebase
```

Change the version only with `uv version`: CI runs `uv sync --locked`, which
fails when uv.lock still names the old version. The API reads its version
from `pyproject.toml`, so `openapi.json` changes too; CI fails if it wasn't
regenerated. The frontend's `package.json` version stays `0.0.1`.

## 3. Tag main

The rebase merge gives the commit a new hash, so tag what is on main.

```bash
git switch main && git pull --ff-only
git log -1 --format=%s                  # Release X.Y.Z
uv version --short                      # X.Y.Z
git tag vX.Y.Z                          # plain tag, like v0.1.0
git push origin vX.Y.Z
```

## 4. Watch the release

Pushing the tag runs `.github/workflows/release.yml`: it builds the image for
amd64 and arm64, publishes it as `X.Y.Z`, `X.Y` and `latest`, then creates the
GitHub Release with generated notes.

```bash
gh run list --workflow release.yml --limit 1
gh run watch <id> --exit-status
gh release view vX.Y.Z
docker buildx imagetools inspect ghcr.io/sh3b/localreel:X.Y.Z
```

## Test versions

A tag with a "-" (`vX.Y.Z-rc.1`) is a test version: the image gets only that
tag (no `X.Y`, no `latest`) and the GitHub Release is a pre-release. It needs
no version pull request: tag a commit already on main.

## Don't

- Don't move, delete or push again a tag that is pushed: people may already
  run that image. If the release run fails, stop and ask the owner.
- Don't tag a commit that isn't on main or whose CI hasn't passed.
- Don't push to main or force-push it.
