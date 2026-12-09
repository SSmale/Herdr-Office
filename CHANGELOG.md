# Changelog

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
