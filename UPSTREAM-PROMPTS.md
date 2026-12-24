# Prompts for the upstream repository

Each section below is a prompt for one change. 1, 2, 3 and 6 are built; 4 is an idea; 5 has the
panel drawing only. Written without names, hosts or tokens.

## 1. Let agents run through a model gateway (env file wrapper)

> Agents started by `hc run --bg` do not inherit the caller's environment, so a Claude Code that reaches its models
> through a gateway (`ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_DEFAULT_*_MODEL`) shows "Not logged in"
> inside every agent. Add `factory/gateway-env.sh`: it sources `factory/my/gateway.env` (git-ignored, `NAME='value'`
> lines, `chmod 600`) with `set -a`, then `exec "$@"`; with no file it runs the command unchanged. Put it in front of
> `claude` in `start-floor.sh` (outermost, after the `gh-env.sh` wrap), `start-building-manager.sh` and
> `start-caretaker.sh`. Add a row to `docs/files.md`, a short optional step to `docs/install.md`, and a note in
> `docs/providers.md` under "The launcher". Write a test first: a file with `X=1` makes `gateway-env.sh sh -c 'echo $X'`
> print 1; a missing file leaves the command unchanged. Not tied to any one gateway. Run `factory/check.sh`.
> This touches launchers only, not the guard, hooks or budget ceilings.

## 2. Usage numbers from a gateway's budget (built here: `factory/gateway_usage.py`)

> A model gateway has no plan windows, so `limits.py` never writes `limits.json` and `budget.py` always says "go".
> Add `factory/gateway_usage.py`, run by `timer.py` every 5 minutes (`minute % 5 == 4`). It reads
> `ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN` from `factory/my/gateway.env` (prompt 1) and does nothing without
> them. It calls LiteLLM `GET /user/info` with the key, takes the first budget with a `max_budget` (teams, then the
> user, then the keys) and writes it into `state/limits.json` (atomically, keeping other keys) as `seven_day`:
> `used_percentage` = spend / max_budget, and a made-up `resets_at` = now + (1 - elapsed) * 7 days, where elapsed is the
> fraction of the budget period (`budget_duration`, e.g. `30d`) gone by `budget_reset_at`. That makes `budget.py`'s
> week pace rule (elapsed * max + head start) right for a month without touching `budget.py`. The real figures go under
> a `gateway` key. `limits.py` only writes when the status line reports limits, so it never overwrites this and the
> hooks need no change. Tests first (`test_gateway_usage.py`): durations, which budget is picked, percentage, the
> synthetic reset, `budget.decide` go/hold on it, an expired reset counting as unused, atomic write. Docs: `docs/files.md`,
> `docs/install.md`, `docs/extending.md`. Run `factory/check.sh`. No change to the guard, hooks or ceilings.

## 3. Let a setup without a claude.ai login skip remote control (built here: `factory/my/no-remote-control`)

> Claude Code's `--remote-control` needs a claude.ai login, so with a gateway or API key login the building manager
> and each floor manager cannot use it. Add an opt-out: when the file `factory/my/no-remote-control` exists,
> `start-building-manager.sh` and the manager branch of `start-floor.sh` leave `--remote-control <name>` out
> (building manager: `remote="--remote-control building-manager"; [ ! -e "$factory/my/no-remote-control" ] || remote=`,
> then `claude ${remote:+$remote} --name ...`). A file under `my/` is the existing pattern for per-machine choices; a
> `"remote_control": false` setting in `floors.json` and `budget.json`-style config is the alternative if you prefer.
> Also: `start-all.sh` must skip `start-front-desk.sh` under the same marker, and the docs (`docs/install.md`,
> `docs/providers.md` row for `--remote-control`, `docs/files.md`) should say that the front desk, `desk.py` and
> `start-interview.sh` need a claude.ai login and do not work without one. A test: with the marker present the
> built `claude` command line has no `--remote-control`; without it, it has. Launchers only: no guard, hook or
> ceiling change.

## 4. A macOS Dock badge for "for you" (idea, not built)

> The panel header shows how many questions wait for the human (`3 for you`), but nothing shows it when the app is in
> the background. Ask whether herdr-app can set the macOS Dock tile badge (NSApp dockTile badgeLabel) from the app or
> through a mod call, e.g. `host.set_badge(text)`, which the factory mod would call with the total of "for you" over
> all floors (empty when 0). The mod API (`gpui-kit.d.ts`) has no such call today, so this is a change to herdr-app,
> not to the panel. A macOS notification on a new question would be the lighter alternative.

## 5. A one-page gazette (panel drawing built here; the data side is not)

> The gazette edition is long and repeats itself: `finished` counts manager reports rather than work, the building's own
> stories repeat status lines and timer nudges, "Finding:" lines read as noise, and headlines are cut at a character
> count. Make an edition a single fixed page of about 25 lines, top to bottom:
> 1. Masthead: day, time, the window since the last edition, and spend in that window (5-hour percent, weekly percent,
>    percent an hour, from `limits.json`).
> 2. NEEDS YOU: each open question of `questions.md` in one line with its floor; "NOTHING NEEDS YOU" when none.
> 3. One block per floor, at most three lines: Shipped (tickets merged in the window, by id and title, from git merges
>    and ticket status changes), In progress (tickets in doing, review or check, from `board.json`), Blocked (a blocked
>    ticket or red CI, one line why). A floor with nothing says "quiet".
> 4. The building: only what changed in the factory (history `fix` entries, health flags, floors started or stalled),
>    one line each, no repeated status.
> 5. Footer: next edition time and what the timer will do next.
> Extra items collapse into "+N more" that opens the floor's History. Prose headlines are only a fallback.
>
> Built here: `factory/mods/factory/main.js` draws an edition that has a `page` field (`{ spend, needs: [{floor, text}],
> floors: [{floor, shipped: [], doing: [], blocked}], building: [], footer }`) with `pageView`; editions without it draw
> as before. `python3 factory/shots.py gazette` renders it from sample data (`SAMPLE_GAZETTE`, props `gazette` and
> `paper`). To do: `gazette.build` fills `page` from the sources above with tests first, and the phone digest reuses the
> NEEDS YOU and floor lines. No guard, hook or ceiling change.

## 6. Floors on a remote machine (attach reports floors, agents run there)

> `hc` can reach other machines (`hc machine add`, `hc run --on`, `hc exec --on`), but the factory panel only knows
> floors that are a local git folder. Add a floor setting `machine` (a name from `hc machine ls`) used instead of
> `path`. 1. Attach: when a machine is added, list its terminals (`hc ls` through `--on`), group them by the
> `<floor>-` name prefix and offer each unknown floor as "Add floor", the human confirming. 2. Read-only view: the board,
> tickets and git state of such a floor are read with `hc exec --on <machine>`, nothing is copied. 3. Agents:
> `start-floor.sh` starts each role with `hc run --bg --on <machine> --cwd <checkout on the machine>`; the machine needs
> Claude Code and the hook settings installed. Do stages 1 and 2 first, with tests first. Stage 3 changes where the
> guard and hooks run, so it needs the human's agreement before it is written. Update `README.md`, `docs/files.md`
> and `docs/using.md`. Run `factory/check.sh`.
