# Software factory

An office block in the Herdr app: one floor per project, with Claude Code agents at the desks.
For Herdr; not affiliated with it.
Version: see `VERSION` and [CHANGELOG.md](CHANGELOG.md).

![The building, one floor's desks and the inbox](screenshots/office.jpg)

| The building manager's office | Answering a question |
|---|---|
| ![](screenshots/building-manager.jpg) | ![](screenshots/question.jpg) |
| The building manager sits on its own floor and speaks for the whole building. | A floor's question, answered from the panel. |
| ![](screenshots/history.jpg) | ![](screenshots/meetings.jpg) |
| The managers' history, one entry per report. | The meetings held, and the ones on now. |
| ![](screenshots/add-floor.jpg) | ![](screenshots/remote-floor.jpg) |
| Adding a floor for a new project. | A floor that runs on another machine, drawn on its own slab. |
| ![](screenshots/settings.jpg) | |
| Settings: budget, updates and each floor's pace. | |

Sample data, shown by `"demo": true` in the layout's props. `python3 factory/shots.py --sandbox` retakes them in the design sandbox (`--list` names them; without `--sandbox` it uses the live panel) (and the ones in
[docs/using.md](docs/using.md)).

## Install
Setting up a new machine, step by step, for an agent or a person: [docs/install.md](docs/install.md). It covers what to
install, logins, `factory/setup.sh`, the panel, the first floor and how to check it works. To change a part, or run with another tool, see [docs/extending.md](docs/extending.md) and [docs/providers.md](docs/providers.md).

**After a reboot:** agents stop; your files, worktrees and state stay. Open Herdr, then run `factory/start-all.sh` (floors, front desk, caretaker, timer, building manager). A floor that cannot start (Home Assistant has no path) is reported and skipped; the rest still start. Chats start fresh.

**Your checkouts:** every 15 minutes `factory/checkouts.py` (no tokens) fetches each floor's repositories in your own folders, fast-forwards main, and leaves a finished branch for main. It never discards or overwrites: when work is in the way it tells the floor's manager once, who parks it on a branch `wip/<date>` (`factory/park.py`) and puts the checkout back on main. You get a to-do only for a real conflict, and the wip branch stays for you to look at. Commits already pushed and waiting for a merge are left alone.

**Documents that drift:** every 30 minutes `factory/doccheck.py` (no tokens) reads the roadmap of each floor with increments: no "Updated" date, a Now that is finished or has no ticket, a Next ticket already done, a link to a missing ticket, or an open ticket on neither the roadmap nor `options.md`. The floor's manager is told once, and again only when it changes. It cannot tell whether an idea you sent made it onto a page.

**More than one dev:** a floor's `roles` may list `DEV`, `DEV2`, `DEV3`, ...: each starts its own agent (`<floor>-dev2`), desk, chat and budget line, with the dev role text; the manager gives each its own ticket.

**Hourly log:** on the hour the timer writes an entry to the building's history (floor `building`): per floor, what is working, and if idle, why; plus what the timer did to fix it (nudges, stalls, backups). The building manager adds its own fixes with `history.py add building building-manager fix "..."`.

**Issue triage:** a floor with `gh_repo` has its GitHub repository checked every morning with a read-only token; see
[running agents](docs/running-agents.md).

**What is yours:** floors and budget are in `factory/my/` (copied from `factory/examples/`; this machine only: an instance may back it up in its own private repository, never in the public copy; *changes with the instance-files decision*, see [install](docs/install.md#where-each-kind-of-file-lives)).
**Chat is kept locally:** each agent's chat is also saved under `factory/state/` (gitignored, this machine only) so it survives `/clear`; see [safety](docs/safety.md).
`claude-hooks.json`, `front-desk-hooks.json` and `layouts/factory.json` are written by `setup.sh` from the examples:
change the example, then run it again. Roles write `__REPO__` for this folder; it is filled in when an agent starts.

## Where to read more
| Page | What is in it |
|---|---|
| [docs/extending.md](docs/extending.md) | Where each part can be changed, and how to swap the usage tracker |
| [docs/providers.md](docs/providers.md) | What is tied to Claude Code today: what it does, why, what replaces it |
| [docs/models.md](docs/models.md) | Which model suits each role |
| [docs/install.md](docs/install.md) | Setting up on a new machine, for an agent to follow; work-machine notes |
| [docs/using.md](docs/using.md) | The panel, your profile, a floor's product page, tickets and the board, the managers' history, how agents report |
| [docs/roadmap.md](docs/roadmap.md) | What you can try now, what comes next, later ideas |
| [docs/running-agents.md](docs/running-agents.md) | Starting floors, a [GitHub token per floor](docs/running-agents.md#setting-up-a-token-for-a-floor) (the agent can read its own token; no agent can use your own `gh`/`glab` login), the caretaker, meetings, the phone |
| [docs/safety.md](docs/safety.md) | What agents may push and merge, one-time permissions |
| [docs/budget.md](docs/budget.md) | Pace, budget, models, the treasurer |
| [docs/files.md](docs/files.md) | What every file is |
| [docs/theming.md](docs/theming.md) | Changing the panel's colours and pictures (not pluggable yet) |
| [docs/versioning.md](docs/versioning.md) | Version numbers, the changelog, releases |
| [demo/nodes-demo/](demo/nodes-demo/README.md) | A Docker demo of three remote floors, two people and a Gitea server (ports on 127.0.0.1; `scripts/provision-agents.sh` is demo only) |
| [docs/remote-nodes.md](docs/remote-nodes.md) | Floors on another machine, and "Shrink three nodes to one": `factory/consolidate.py check <floor>` and `plan <floor> <to-node>` (read-only) |

Shared layout: the public copy has a `herdr-layout/` folder (layout in demo mode, mod, `RECIPE.md`, `preview.png`).

## How we work
Branches, definition of done and the gate: [docs/how-we-work.md](docs/how-we-work.md).
Why things are the way they are: [docs/adr/](docs/adr/README.md).

Still to build: [docs/tickets/](docs/tickets/), one ticket per item.

## Licence
Code: Apache-2.0 (`LICENSE`). Images: CC0 1.0, generated with Google Gemini and ChatGPT (`LICENSE-ART`).

At the weekly ceiling the factory stops completely: every message is held until the reset and the timer starts nothing (`docs/budget.md`).
