# Software factory

An office block in the Herdr app: one floor per project, with Claude Code agents at the desks. For Herdr; not affiliated with it. macOS. Version: see `VERSION` and [CHANGELOG.md](CHANGELOG.md).

![The building, one floor's desks and the inbox](screenshots/office.jpg)

| The inbox: a floor's question | Settings: budget and each floor's pace |
|---|---|
| ![](screenshots/question.jpg) | ![](screenshots/settings.jpg) |

Sample data; `python3 factory/shots.py --sandbox` retakes them.

## Install and your first floor
Full steps, with what good looks like at each: [docs/install.md](docs/install.md). In short:
1. Install Herdr, Python 3, git and Claude Code; run `claude` once and log in.
2. `git clone <this repository> factory-office && cd factory-office && factory/setup.sh`: no `missing:` lines means ready.
3. `CHECK_NO_PANEL=1 factory/check.sh` passes (plain `factory/check.sh` on a machine with Herdr).
4. Add a floor: `python3 factory/add_floor.py "<name>" "<path to its git repository>" "<one line about it>"`.
5. Show the panel, with Herdr open: link `factory/mods/factory` into `~/.config/herdr-app/mods/` and `factory/layouts/factory.json` into `~/.config/herdr-app/layouts/`, then `herdr-app do layout.switch --name factory`.
6. `factory/start-all.sh` starts the floors, front desk, caretaker, timer and building manager. Run it again after a reboot.
7. In the panel send the building manager a message; a reply appears in a minute or two.

Floors, budget and your profile are yours and stay in `factory/my/` (never committed). Day-to-day behaviour (checkouts, drifting documents, more than one dev, the hourly log): [docs/running-agents.md](docs/running-agents.md#day-to-day-what-looks-after-itself).

## Where to read more
| Page | What is in it |
|---|---|
| [docs/using.md](docs/using.md) | The panel, your profile, tickets and the board, history, how agents report |
| [docs/running-agents.md](docs/running-agents.md) | Starting floors, a GitHub token per floor, the caretaker, meetings, the phone |
| [docs/safety.md](docs/safety.md) | What agents may push and merge, one-time permissions; [role permissions](docs/role-permissions.md) |
| [docs/budget.md](docs/budget.md) | Pace, budget, models, the treasurer |
| [docs/files.md](docs/files.md) | What every file is; issue and pull request rules and checker: [docs/conventions.md](docs/conventions.md) |
| [docs/extending.md](docs/extending.md) | Changing a part; also [providers](docs/providers.md), [models](docs/models.md), [theming](docs/theming.md) |
| [docs/remote-nodes.md](docs/remote-nodes.md) | Floors on another machine; [Docker demo](demo/nodes-demo/README.md) |
| [docs/roadmap.md](docs/roadmap.md) | What you can try now, what comes next; tickets in [docs/tickets/](docs/tickets/) |

How we work (branches, definition of done): [docs/how-we-work.md](docs/how-we-work.md). Why a choice was made: [docs/adr/](docs/adr/README.md). Releases: [docs/versioning.md](docs/versioning.md).

## Licence
Code: Apache-2.0 (`LICENSE`). Images: CC0 1.0, generated with Google Gemini and ChatGPT (`LICENSE-ART`).
