# Changelog

## 0.2.4 (2026-12-09)

### Fixes
- budget: spread the week like the 5 hours; a flag, off, to ignore the weekly limit

### Other
- Merge pull request #11 from SSmale/feat/weekly-pace-and-desk-grid

## 0.2.3 (2026-12-09)

### Other
- Merge pull request #10 from SSmale/feat/fa-002-token-redaction
- Merge branch 'feat/fa-002-token-redaction'

## 0.2.2 (2026-12-09)

### Other
- Merge pull request #9 from SSmale/docs/my-config-backup
- sync: pull the public repository's v0.2.1

## 0.2.1 (2026-12-09)

### Other
- Merge pull request #8 from SSmale/feat/bl-45-hourly-log
- public: the pull request branch name

## 0.2.0 (2026-12-09)

### Features
- release: every merge to main cuts a version, updates the changelog and makes the GitHub release
- resolve a floor's GitHub token from a reference, for that floor only
- public: push sends a branch and opens a pull request; tags go after the merge
- share: herdr-layout folder with recipe, demo layout, mod and preview in the public copy

### Fixes
- release: push as a GitHub App, which can bypass the main ruleset
- run a floor's agent through gh-env.sh so its token reaches it
- panel: demo mode uses made-up floors, so screenshots hold no real projects

### Other
- Merge pull request #7 from SSmale/fix/release-app-token
- Merge pull request #6 from SSmale/feat/release-on-merge
- Merge pull request #5 from SSmale/docs/branch-naming
- Merge branch 'main' into docs/branch-naming
- Merge pull request #4 from SSmale/docs/fa-004-ssh-adr
- Merge branch 'main' into docs/fa-004-ssh-adr
- Merge pull request #3 from SSmale/feat/fa-001-gh-token
- Merge branch 'main' into feat/fa-001-gh-token
- Merge pull request #2 from SSmale/docs/ways-of-working-2
- branch naming rule
- accept ADR 0002, FA-004 ready (public floors require a scoped key)
- index ADR 0002 and FA-004 title
- tickets: refine FA-004 and propose ADR 0002 for SSH deploy key per floor
- how we work and ADRs
- tickets: GitHub token per floor, refined into four tickets
- Merge pull request #1 from SSmale/sync/2026-12-09-9745f98

## 0.1.0 (2026-12-09)

First tagged version.

### The building
- An office block in Herdr: one floor per project, painted rooms, desks lit by agent state, hover name tags, a slim list view.
- Add a floor from the panel, or hand it to the building manager; floors start from `factory/my/floors.json`.
- The building manager's office: caretaker (disk and load, caches), front desk (ranks and names your questions) and treasurer.
- Floor meetings, the factory's own floor, and a public copy of the repository kept in step (`export.py`, `public.py`).

### Agents
- A full team per floor: manager, analyst, developers, tester, designer, writer, security, support. Model and effort per role and per ticket; fresh context for each task.
- A safety guard judges commands: no pushes to `main`, merges only where a floor allows them, one-time permissions only you grant.
- Reports come back as `done`, `needs-you` or `blocked`; stalled floors are nudged, questioned and given a backup.

### You
- Needs you, Needs support and a To-do list in the inbox: answer from the panel or the phone, open the file or picture a question names, copy text or links.
- Your profile, from an interview in Herdr; tickets and a board per floor; messages scheduled for later.
- History: every manager report kept per floor, searchable, with building-manager summaries and a phone digest at the times you set (06:00 and 16:00 here).

### Budget
- Tokens counted per floor; 5-hour and week meters; pace per floor (off, manual, slow, steady, fast) and a treasurer who shares the limit.
- Disk and Go cache limits, measured the way macOS does.

### Project
- `factory/check.sh` gate, GitHub Actions running it on pull requests and `main`, and a QA review and token audit with their findings fixed.
- Versions: `factory/release.py` cuts a tag and this changelog; the README is split into `docs/`.
- Apache-2.0 for the code, CC0 for the art.
