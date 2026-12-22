# Alerting for the community manager's drafts

Asked: drafts (GitHub replies awaiting Send) should alert on their own, not as a to-do.

## How drafts reach the human today
- The community manager (`factory/roles/community-manager.md`) writes `state/<floor>/community/<n>-<repo>-<number>.md`, then reports `done` with the list of drafts in the result. Nothing else marks them.
- The human sees them only by (a) reading that report in the daily digest or gazette (`factory/timer.py` `send_digest`, `factory/gazette.py`), or (b) opening the floor and pressing **Drafts** (`main.js:2535`, shown only when the floor's roles include `CM`). There is no count, badge or push for them.
- Where drafts are raised as a to-do (`--todo` in `report.py`), that is the agent's choice, not built in; a to-do is the wrong shape: it is closed by a human `--drop`/done, while a draft is closed by Send moving the file to `community/sent/` (`community.py`). The two states drift apart.
- Not confirmed: whether the running community manager raises such to-dos today (the role text does not say so).

## What the panel can show (from `main.js` / `desk.py`)
- **Badge:** the floor sign and side list already draw badges: red count for unread replies (`unread()`, ~line 1295), gold `◌ n` for unanswered (`unanswered()`). Data arrives from `desk.py order` every 3 s (`refresh`, line 317). A third badge (count of drafts) fits the same pattern.
- **Own section:** `draftsView()` exists (list, two-step Send). Only the entry point is missing a count: the button could read `Drafts (3)`.
- **Push/notification:** the only phone push is the building manager's digest (`timer.send_digest`, `PushNotification` tool). A draft-specific push is possible the same way (timer sends `DRAFTS: ...` to the building manager), but it adds a message path; the badge plus digest line is enough to start.

## Plan (files named)
1. `factory/community.py`: `count <floor>` (or reuse `list`) returning the number of waiting drafts; test in `factory/test_community.py` first.
2. `factory/desk.py` `order`: add `"drafts": {floor: n}` for floors with `CM` in their roles (reads `state/<floor>/community/*.md` via `community.drafts`); test in the desk tests.
3. `factory/mods/factory/main.js`: `draftCount(id)` beside `unread()`; show a blue/gold `✎ n` badge on the floor sign (~1295) and side list (~2267); label the button `Drafts (n)`; a panel test in `factory/test_panel.py`; `herdr-app do factory.drafts` unchanged.
4. `factory/history.py` / `timer.py` digest: one line "N drafts waiting on <floor>" computed from the files, so the daily push mentions them without the agent doing anything.
5. `factory/roles/community-manager.md`: say drafts are NOT raised as `--todo` or `--ask`; the panel counts the files; report `done` still lists them.
6. Docs in the same change: `docs/using.md` (Drafts bullet, line 81), `docs/files.md`, `README.md` if it lists the badges.
7. Optional, later: an immediate push when the first draft of a batch lands (timer watches the folder mtime); only if the badge proves too quiet.

## Decisions for the BA / human
- Badge colour/glyph (UX). Whether the digest line is enough or an immediate push is wanted (item 7).
- None of this touches guard, permit, hooks or budget, so no human OK is needed beyond normal review.
