# Versioning

[Back to the README](../README.md). The version is in `VERSION`; what changed in each is in [CHANGELOG.md](../CHANGELOG.md).

Versions are `X.Y.Z` ([semver](https://semver.org)), tagged `vX.Y.Z`.

| Change | Commit | Bumps |
|---|---|---|
| Breaking | `feat!: …` or a `BREAKING CHANGE:` line | X (major) |
| New behaviour | `feat(scope): …` | Y (minor) |
| Anything else that ships | `fix:`, `docs:`, … | Z (patch) |

**Cutting one** (on `main`, nothing uncommitted): `python3 factory/release.py` works the number out from the commits
since the last tag, writes the changelog section (features, fixes, other), commits `chore(release): vX.Y.Z` and tags
it. `python3 factory/release.py 1.0.0` sets the number instead; the first release always needs one. Nothing is pushed.

**Publishing:** `python3 factory/public.py publish` copies the tag to the public repository's commit, and
`public.py push` sends it as a branch `sync/<date>-<sha>` and opens a pull request (`main` on GitHub is protected: a pull
request is the only way in; merge it with a merge commit). Once it is merged, `public.py tags` sends the release tags whose
commits are on GitHub's `main`. A tag push makes the GitHub release (`.github/workflows/release.yml`), with the
changelog section as its notes.

The building manager cuts a version only when you ask.
