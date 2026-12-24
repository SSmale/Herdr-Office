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
it. `python3 factory/release.py --dry-run` prints the number and release body without changing anything. A release can
carry up to 3 screenshots, listed one `screenshots/<file>` per line in `docs/screenshots/release/<version>.txt`
(made by `python3 factory/shots.py`); the GitHub release body gets them as image links, a missing file fails the dry run
by name, and `CHANGELOG.md` is never edited by hand. `python3 factory/release.py 1.0.0` sets the number instead; the first release always needs one. Nothing is pushed.

**Publishing:** `python3 factory/public.py publish` first brings home whatever GitHub's `main` gained (a release commit, a merge), then copies the tag to the public repository's commit, and
`public.py push` sends it as a branch `<type>/<ticket>-short-name` (named after the newest merged item; `sync/<date>` if none) and opens a pull request (`main` on GitHub is protected: a pull
request is the only way in; merge it with a merge commit). Once it is merged, `public.py tags` sends the release tags whose
commits are on GitHub's `main`. A tag push makes the GitHub release (`.github/workflows/release.yml`), with the
changelog section as its notes.

**On merge (public repository):** `.github/workflows/release.yml` runs `release.py --if-new` on every push to `main`: if
anything is new since the last tag it commits `VERSION` and `CHANGELOG.md` to `main`, pushes the tag and makes the GitHub
release. The built-in token cannot bypass a personal repository's ruleset, so it pushes as a **GitHub App** that is installed
on the repository and on the `main` ruleset's bypass list; its id and key are the secrets `RELEASE_APP_ID` and
`RELEASE_APP_PRIVATE_KEY`. Without them the push to `main` is refused. Each merged pull request therefore gets a version; `release.py` by hand is for private use.

The building manager cuts a version by hand only when you ask.

## Taking releases from `upstream`
An instance that follows this repository sets `git remote add upstream <url>` and, optionally, `factory/my/auto-update`
(see `docs/using.md`). It reads `VERSION` and `CHANGELOG.md` from `upstream/main` to tell what is new.
