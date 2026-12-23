# Files

What is where. [Back to the README](../README.md). What to try now and what comes next: [roadmap.md](roadmap.md). Not built yet: [docs/tickets/](tickets/).

| Path | What it is |
|---|---|
| `docs/install.md` | The install guide for a new machine, written for an agent to follow |
| `factory/setup.sh`, `examples/` | First-time setup and the files it starts from |
| `factory/start-interview.sh`, `my/profile.md` | The interview, and what it writes; with a floor id it interviews you for that floor's product page |
| `factory/proxy.py`, `roles/_product-owner.md`, `my/briefs/<floor>.md`, `<floor>.decisions.md` | The proxy product owner: a floor's product page (under 60 lines) and the append-only log of your answers (written when you answer in the panel). `proxy.py show\|log\|seed\|gate\|similar\|path`. Personal: never committed. The shared role text is added to the BA and manager |
| `factory/community.py` | The community manager's drafts (`state/<floor>/community/`): lists them for the panel's **Drafts** screen and posts one as a comment under the floor's GitHub App (`app_token` reference, or a token minted from `app_key`), then moves it to `sent/`; `count`/`waiting` count the drafts waiting (badge, button, digest); no token, no post; `check <floor>` tries the token and posts nothing |
| `factory/reorder.py` | `--demo` moves and parks scratch tickets in a temporary folder and prints each `ticket-move.json` result (nothing live is touched); Up/Down and Park as later on a ticket in the panel: rewrites the `order:`, `priority:` or `status:` line of the files that change (no agent); leaves the outcome in `state/ticket-move.json` |
| `docs/install.md`, `extending.md`, `providers.md`, `models.md` | Install guide for an agent; where each part can be changed (and how to swap the usage tracker); what is tied to Claude Code; which model suits each role |
| `docs/issues/` | Drafts of issues for other projects, not yet sent |
| `docs/adr/`, `UPSTREAM-PROMPTS.md` | Decisions with their reasons (ADR 0004: several nodes, each user reaching only their own, with its two screenshots in `screenshots/`); prompts for changes to send to the upstream repository, one per section |
| `factory/board.py`, `my/schedule.json` | The ticket list (`state/tickets-<floor>.json`, one small file per floor: the panel reads it whole, so none may pass 500 KB, and a test checks it; the ticket's text is read from its file when it is opened) and the documents the **Board** screen shows under Docs (`state/docs-<floor>.json`, without the ticket files, which are read when a link to one is followed), and messages set for later |
| `factory/doccheck.py` | Tells a floor's manager when its roadmap has drifted from its tickets |
| `factory/triage.py` | Once a day, lists new issues and pull requests on each floor's GitHub repository, read-only |
| `factory/ghtoken.py`, `sshkey.py`, `gh-env.sh` | Turn a floor's `gh_token` reference into its token and its `ssh_key` into `GIT_SSH_COMMAND`, and run its agent with them; `merge_token` goes to the manager only (`roles/_merge-prs.md`); a floor with `open_mr` has its manager open merge requests itself (`roles/_open-mr.md`) |
| `demo/nodes-demo/` | A Docker demo of three remote floors (`alpha`, `beta`, `gamma`), two people and a Gitea server, all ports on 127.0.0.1; `scripts/demo.sh` starts it, `scripts/test-*.sh` check it, `scripts/provision-agents.sh` (run by hand, never by the factory) gives the nodes real agents (no gateway needed: a one-time `claude` login per node), lets node managers `hc send` to `building-manager` and `agent-*` and makes them a demo Gitea token of the floor's person; `floors.example.json` is the three floors for `factory/my/floors.json`. See its `README.md`. Not run in CI: needs Docker |
| `factory/remote.py` | Floors on another machine reached with `hc` (read-only): `discover <machine>` lists the floors it runs, `add <machine> <floor> [dir]` adds one to `my/floors.json` with `machine` and `checkout` instead of `path`, `state` (every 5 minutes from the timer; `remote_every` in `my/timer.json`) writes `state/remote/<floor>.json` for the panel and copies the node floor's questions, to-dos, notes, history, meetings, tickets and docs (`state/<floor>/mirror/`) and tokens, which `board.py`, `meetings.py` and `tokens.py` read. A floor's `via` is a command put in front of `hc`. `ready <floor>` and `start <floor> <ROLE>...` start agents on the node only with `node_agents` on and the same guard installed there (`docs/remote-nodes.md`); otherwise nothing starts |
| `factory/add_floor.py`, `start-all.sh`, `restart-floor.sh`, `ci.py` | Add a floor, start the whole building (after a reboot), restart one, and check builds |
| `factory/my/floors.json` | The floors. Add an entry with a `path` to a git repository, or ask the building manager |
| `factory/notify_human.py`, `factory/test_notify_human.py`, `factory/test_retry.py` | A macOS notification when more questions wait for the human; the timer's retry of an agent whose connection dropped (tests) |
| `factory/test_type.py` | Tests for typing to one agent from its chat (`desk.py type`) |
| `factory/chat.py` | An agent's whole history (every session of its folder that names it, oldest first, a `session` divider between them) as chat entries, newest 200 or the 200 before `--before <n>` (`chat.py json <agent> [--before <n>]`), for the panel; each session is also kept under `factory/state/<floor>/chat/<agent>/` (this machine only) so earlier sessions still show after `/clear`, removed after `CHAT_KEEP_DAYS` (default 30) days |
| `factory/notes.py` | The notes page's reads of `state/<floor>/notes.md`: the last N notes (N is `notes.cap` in `my/budget.json`), and the star marker `report.py --note "* text"` (tests: `factory/test_notes.py`) |
| `factory/settings.py` | The Settings page's reads and writes of `my/budget.json` (pace, weight, weekly `max`, `head_start`, ignore); refuses bad values |
| `factory/prune_branches.py` | Deletes work branches already merged on GitHub (local and remote); `--dry-run` lists them |
| `factory/gateway_usage.py` | With a model gateway (`gateway.env`): every 5 minutes the timer reads your team's, user's or key's budget from it and writes it to `state/limits.json` as the `seven_day` window, so `budget.py` paces the month. Without `gateway.env` it does nothing |
| `factory/gateway-env.sh` | Runs an agent's `claude` with the settings in `factory/my/gateway.env` (a model gateway's address, token and model names), because `hc run` does not pass the caller's environment on. Personal file, git-ignored, owner-readable only |
| `factory/gateway-codex.sh`, `codex_outbox.py`, `roles/codex-*.md`, `roles/_codex.md` | The optional Codex agents (`CXR`, `CXS`, `CXT`): the launcher (gateway, sandbox, own Codex home) and the watcher that runs `report.py` for an agent that cannot run `hc`; see [models](models.md) |
| `factory/update.py`, `test_update.py`, `my/auto-update`, `state/update.json` | Opt-in update from `upstream`: check, tell, apply on a click, undo; mode file and state |
| `factory/guard.py`, `budget.py`, `my/budget.json`, `limits.py`, `watch.py`, `timer.py`, `hourly.py` | Safety rules, budget, merge watching, the timer and its hourly log entry |
| `factory/pins.py` | The break room's starred answers and reports, kept in `factory/state/pins.json` (this machine only; `check.sh` fails if it is committed) |
| `factory/role_names.json` | The one list of full role names the panel shows (codes stay short in files and commands) |
| `factory/gitea_tickets.py` | Turns a Gitea issue into ticket text and back (labels `status/*`, `priority/*`), for floors with `"gitea"` |
| `factory/gitea_review.py` | Gitea pull request review: who gets a review (the `Author:` dev, or a tagged `@dev<n>`), no self-approval, the review as line comments plus one summary, and `poll <floor>` / `poll-all` (run by the timer) that send new human comments to the dev |
| `factory/roles/_gitea.md`, `_gitlab.md`, `_local-merge.md` | Floor options: pull requests with `tea` on the building's Gitea, merge requests with `glab` on GitLab, and a local floor whose manager merges into main (`"gitea"`, `"gitlab"`, `"merge"` in `floors.json`; see [safety](safety.md)) |
| `factory/signoff.py` | The tester's sign-off for `merge_tested` |
| `factory/audit.py` | Where the tokens went, as a weekly report |
| `factory/permit.py`, `front-desk-hooks.json` | One-time permissions, and what stops the front desk answering them for you |
| `factory/check.sh`, `factory/test_rules.py` | The checks to run after a change. Rules for working here are in `CLAUDE.md`. `.github/workflows/check.yml` runs them on every pull request and on `main` (with `CHECK_NO_PANEL=1`: the panel check needs the Herdr app, so run the full `check.sh` on your Mac too) |
| `factory/roles/` | Instructions for each role |
| `factory/release.py`, `VERSION`, `CHANGELOG.md` | Cuts a version: the number, the changelog and the tag ([docs/versioning.md](versioning.md)) |
| `factory/shots.py` | Retakes the screenshots from sample data |
| `factory/demo_video.py`, `demo_video.swift` | FA-017 demo: a timelapse mp4 of the office from building history ([note](demo-fa-017.md)) |
| `factory/report.py`, `factory/paths.py` | How agents report to the panel; `paths.py` refuses once a relative path that is no file |
| `factory/demo.py`, `my/demo/<floor>.sh` | The panel's Demo button: starts and stops a floor's app with made-up data; state and log in `state/demo/` |
| `factory/meetings.py` | Reads `state/<floor>/meetings/*.md` into records for the panel's Meetings tab |
| `factory/history.py`, `my/digest.json` | The managers' history (`state/<floor>/history/<day>.md`), and the evening digest time |
| `factory/gazette.py`, `state/gazette.json` | Turns each digest into a newspaper edition kept until read (not committed); `build` adds the one-page `page` and `digest_text` the phone digest from it |
| `factory/tokens.py` | Counts today's tokens from Claude Code's session logs into `state/tokens.json` (not committed) |
| `factory/promptlog.py`, `docs/permission-prompts.md` | Notification hook that logs each tool permission prompt (tool, command shape, floor, role, time) to `state/prompts.jsonl` (not committed); `promptlog.py report [days]` counts them. [The result](permission-prompts.md) |
| `factory/claude-hooks.json`, `factory/on-stop.sh` | Hooks: fallback status, and passing unreported stops to the manager |
| `factory/holding.py` | Messages held back: every panel message (`queue_panel` in `factory/my/budget.json`, default true), to a floor that is off, or sent while the 5-hour usage is at or over `hold_over` in `factory/my/budget.json` (default 75). The inbox file gets `status: held`; the timer releases it, one batched message per agent; `desk.py release <floor>/<name>` (Send now) delivers it at once |
| `state/raised.json` | When each open question and to-do was first seen by `desk.py order`; the panel shows it as an age, amber after 24 hours |
| `factory/desk.py followup` | Send reply in the reading dialog: the earlier message, the agent's reply and the new text go to the same agent (else the manager) as one inbox file |
| `factory/inbox/<floor>/` | Messages to agents (never committed, this machine only) |
| `factory/state/<floor>/` | `questions.md` and `notes.md` shown on the panel; `sent/` your messages whose reply you have not marked as read, with when each was sent and whether you stopped waiting (`factory/replies.py`) |
| `factory/mods/factory/` | The panel. `"demo": true` in the layout's props shows sample data |
| `factory/cut_panes.py` | Cuts the building pictures and the window panes (4 colours x 2 wall faces) from `design/sprites/` (painted on magenta) into `assets/cut14/`. |
| `factory/windows_measure.py` | Finds the painted window holes in a storey picture (stdlib PNG reader); `test_panel.py` checks every pane against it. `python3 factory/windows_measure.py` prints them. |
| `factory/mods/factory/assets/cut14/storey-large.png`, `storey-large-red.png`, `rooftop.png`, `foundation.png` | The building view's art: the storey (1152x864, drawn 432x324), the roof and the ground floor with its grey slab. Committed in the package; loaded when all of them and the eight panes are present; otherwise the panel draws `storey.png` / `storey-red.png`. `towerPlan` in `text.js` scales and places roof, storeys and base to one body width (277.5 drawn units) and one corner line, so walls continue between floors. A seat's state is the pane painted over its window, on the right wall face: green working, blue idle, yellow needs you, red blocked; a CI-failing floor changes its wall picture only, never its panes; no tags or tint. Each pane is sized and placed on its painted hole (`WINDOW_BOXES` in `text.js`, measured by `factory/windows_measure.py`; a test fails if one is over 1 px off). The Building's own top storey is `storey-boss.png` (no panes; its state is the lamp on its sign). The eight `pane-<colour>-<l\|r>.png` come from `design/sprites/window-panes-colours.jpeg`; `storey-large` from `storey-large-blue.jpg`, `storey-large-red` from `storey-large-red.jpg`, `rooftop` from `building-roof.jpg`, `foundation` from `building-foundation.jpg`; all cut by `python3 factory/cut_panes.py design/sprites`. |
| `docs/theming.md` | How to change the panel's colours and pictures; says plainly that themes are not pluggable yet |
| `factory/tickets/` | The building's backlog and ideas, one ticket per file, ordered by `priority:` (private: not in the public copy) |
| `factory/backlog.md`, `factory/handover.md` | A pointer to the tickets in `docs/tickets/`, and notes for the building manager |
| `factory/ideas.md` | Notes behind the ideas |
| `factory/share/RECIPE.md` | The brief for the shareable layout; `export.py` puts it in `herdr-layout/` of the public copy with the layout (demo props), the mod and `preview.png`, the folder herdr.dev/layouts lists by the repo topic `herdr-layout` |
| `factory/land.py` | lands a Herdr floor branch: fast-forwards the public repo's main to it, pulls it here, gates, reloads the panel, commits |
| `private/` | Not committed |
