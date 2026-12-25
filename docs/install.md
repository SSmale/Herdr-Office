# Install guide

For an agent (or a person) setting the factory up on a new Mac. macOS only. [Back to the README](../README.md).

Do the steps in order. Each has the command, what good looks like, and what to do if it is not so. Anything on the
[ask the human](#ask-the-human-do-not-guess) list is not yours to decide: stop and ask.

Commands run from the repository root (the folder holding `factory/`). `~` is the home folder.

## 1. Prerequisites
Check each one. A check that prints nothing or exits non-zero means missing. (`\|\|` in the table is how markdown shows `||`: type `||`.) A missing one is installed by the human or with their OK (see [ask the human](#ask-the-human-do-not-guess)).

| Need | Check | Good looks like | If not |
|---|---|---|---|
| Herdr.app | `command -v herdr-app` | prints a path | Install the Herdr app from its own site, then open it once |
| `hc`, from herdr-core | `test -x ~/.local/bin/hc && ~/.local/bin/hc --help` | prints usage | Install herdr-core. The Homebrew package called `herdr` is a different program: if `brew list herdr` succeeds, that is not it |
| Claude Code | `claude --version` | prints a version | Install Claude Code, then log in (step 2) |
| git | `git --version` | prints a version (a popup asking to install developer tools means it is missing) | `xcode-select --install` (needs admin rights) |
| python3 (3.9 or later, standard library only) | `python3 --version` | prints 3.9 or higher | Install Python 3 |
| `gh` or `glab` | `command -v gh \|\| command -v glab` | prints a path | Only needed for floors with a remote. Install `gh` (GitHub) or `glab` (GitLab) |
| `sips` | `command -v sips` | prints `/usr/bin/sips` | Part of macOS; used for the pictures. If missing the OS is damaged: ask the human |

`factory/setup.sh` (step 3) checks most of these again and prints `missing: <tool>` for each. It also runs `factory/toolcheck.py`, which reads `factory/tools.json` (the tools and skills the role texts rely on, such as the `impeccable` skill) and prints each missing one with how to get it; so does `factory/start-all.sh`. A missing one is a warning, never a stop: the steps that use it are skipped. Nothing is installed for you; install it yourself or ask the human. Run it again any time: `python3 factory/toolcheck.py`.

## 2. Accounts and logins
Logging in is the human's: tell them what to run, and do not guess a password or token.
- **Claude:** run `claude` once and complete its login. Check: it starts a chat without asking you to log in.
- **GitHub or GitLab** (only for a floor with a remote): `gh auth login` or `glab auth login`. Check: `gh auth status` or `glab auth status` says you are logged in.
- **A token per floor:** agents use a fine-grained token kept in the Keychain, not your login. The steps are in
  [running agents](running-agents.md#setting-up-a-token-for-a-floor); the token is created on the host's web page by the human. A floor with no remote needs none.

## 3. Get the code and run setup
```sh
git clone <the repository's address> factory-office && cd factory-office
factory/setup.sh
```
Good looks like: exit code 0 and no `missing:` lines. It prints `Ready. ...` even when a tool is missing, so read the lines above it: a `missing:` line means go back to step 1 for that tool. The generated files are git-ignored, and `factory/my/` ignores itself (`setup.sh` writes `factory/my/.gitignore` holding `*`), so `git status` stays clean.

What `setup.sh` does, and writes:
- makes `factory/my/`, `factory/layouts/`, `factory/state/` and `factory/inbox/`;
- copies `factory/examples/floors.json` and `budget.json` to `factory/my/`, only if they are not there yet (your files are never overwritten);
- writes `factory/claude-hooks.json`, `factory/front-desk-hooks.json` and `factory/layouts/factory.json` from the examples, with this folder's path filled in;
- prints `missing: <tool>` for each tool it cannot find.

It is safe to run again: after moving the folder or changing an example, run it again.

## 4. Check the factory
```sh
CHECK_NO_PANEL=1 factory/check.sh
```
Good looks like: exit code 0 after about a minute, ending with `panel check skipped (CHECK_NO_PANEL)`. Lines such as `ResourceWarning`, `not a floor id` and `N ticket(s) changed` are normal. On a machine with Herdr, run `factory/check.sh` without the variable; it also checks the panel and should end with no error.
If a test fails on a fresh copy, do not edit the tests: read the failing line, fix what it names (usually a missing tool or a path), and run again.

## 5. The panel and starting the agents
Do this after step 6, since `start-all.sh` needs a floor. These steps need the real Herdr app, open, and are done by the human or the building manager. A sandbox without it cannot run them: the building manager or the human tries them once.
```sh
mkdir -p ~/.config/herdr-app/mods ~/.config/herdr-app/layouts
ln -s "$PWD/factory/mods/factory" ~/.config/herdr-app/mods/factory
ln -s "$PWD/factory/layouts/factory.json" ~/.config/herdr-app/layouts/factory.json
herdr-app do layout.switch --name factory
```
Good looks like: the Herdr window shows the office. `ctrl-shift-l` cycles back to other layouts. If `ln` says the file exists, a link is already there: check it points here with `ls -l ~/.config/herdr-app/mods/factory`; if it points elsewhere, replace it with `ln -sfn` and the same arguments.

Then, with Herdr open and at least one floor (step 6): `factory/start-all.sh` starts every floor, the front desk, the caretaker, the timer and the building manager. Anything already running is left alone. A floor that cannot start is reported and skipped. After a reboot run it again; agents stop on reboot, files do not.

## 6. The first floor and your profile
A floor is one project. Which projects become floors is the human's choice.
```sh
python3 factory/add_floor.py "<name>" "<full path of the project's git repository>" "<one line about it>"
```
Good looks like: it prints the floor id (the name in lower case with dashes). It adds the floor to `factory/my/floors.json`, gives it manual pace and an equal budget share, and makes its inbox. Failure messages say what is wrong (the path must exist and be a git repository, or a folder that holds git repositories). You can also add a floor in the panel, or edit `factory/my/floors.json` by hand.

Add a remote only if the floor has one: `gh_repo` (or the GitLab equivalent) and `gh_token` in the floor's entry; see [running agents](running-agents.md). A floor with `"local": true` has no remote and you merge its branches.

Then start it with `factory/start-all.sh` (or `factory/start-floor.sh <floor-id>`), and in the panel press **Your profile** to answer the interview, so suggestions fit you. It writes `factory/my/profile.md`.

## 6b. A model gateway instead of a Claude login (optional)
Agents do not see variables from your shell profile. If Claude Code reaches its models through a gateway, put the
`NAME='value'` lines it needs (`ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_DEFAULT_*_MODEL`) in
`factory/my/gateway.env` and `chmod 600` it; `factory/gateway-env.sh` loads it when an agent starts. Check: send an
agent a message; "Not logged in" means the file is missing or wrong. The timer then reads the gateway's budget
(`factory/gateway_usage.py`, LiteLLM's `/user/info`) instead of the plan's limits: `budget.py` shows it as "week", but it
is the budget's own period (a month), spread the way a week is. A gateway with no budget leaves pacing at "go".

Without a claude.ai login the Claude app's remote control cannot work: `touch factory/my/no-remote-control` and the
managers start without `--remote-control`. The front desk and the interview (`desk.py`, `start-front-desk.sh`,
`start-interview.sh`) need it too, so do not start them.

## 7. Verify it works
- `CHECK_NO_PANEL=1 factory/check.sh` passes (step 4).
- `~/.local/bin/hc ls` lists the floor's agents after `start-all.sh`, and the panel shows them at their desks.
- Send the building manager a message in the panel; a reply appears (a minute or two; if none, `hc ls` shows whether the agent is running, and `factory/start-all.sh` starts it).

## Following upstream releases (optional)
`git remote add upstream <url of the source repository>`, then create `factory/my/auto-update` containing `ask` (or
`notify`, `auto`). Without the remote or the file nothing is checked. See `docs/using.md`, "Updates from `upstream`".
## Common failures
| What you see | Cause | Fix |
|---|---|---|
| `missing: hc ...` | `hc` is not at `~/.local/bin/hc`, or the Homebrew `herdr` is installed instead | Install herdr-core; check `ls -l ~/.local/bin/hc` |
| `missing: herdr-app` | Herdr.app is not installed or not on the path | Install it, open it once, open a new terminal |
| `factory/check.sh` fails at the panel check | No Herdr app on this machine | Run with `CHECK_NO_PANEL=1` |
| The gate says a token or `factory/state/` file is committed | Something private was added to git | Remove it from the index (`git rm --cached <file>`); never commit it |
| A floor says it cannot start | Its `path` is missing or not a git repository | Fix `path` in `factory/my/floors.json` |
| `gh auth status` says no login inside an agent's terminal | The Keychain entry for the token was not found | Redo the token steps in [running agents](running-agents.md#setting-up-a-token-for-a-floor); the start-up warning names the service |
| The panel shows no office | The layout is not switched or the links point elsewhere | `ls -l ~/.config/herdr-app/layouts/factory.json` and run `herdr-app do layout.switch --name factory` again |
| Setup output mentions `__REPO__` | A role or example was copied by hand | Run `factory/setup.sh` again |

## Ask the human, do not guess
Stop and ask (one question, with what each answer means) before:
- choosing which projects become floors, or giving a floor a remote;
- creating, entering or storing any account, login, token or key;
- anything that costs money (a subscription, an API plan, a paid host);
- anything that needs admin rights (`sudo`, `xcode-select --install`, installing into `/Applications`);
- changing `factory/guard.py`, `permit.py`, the hooks, permissions or the budget ceilings;
- pushing, merging or deploying anything.

## On a work machine
Check these with whoever runs the machine before you install.
- **Admin rights:** installing Herdr.app and Claude Code, and `xcode-select --install` for git, may need them.
- **Network:** Claude Code reaches the Claude API host; floors with a remote reach the GitHub or GitLab host (and `api.github.com` for `gh`). The factory contacts nothing else of its own. If the network uses a proxy, set the usual `HTTPS_PROXY` variables for Claude Code and `gh`.
- **Approval:** a company may need to approve Claude Code, an API plan, the Git host account and a token on its repositories. Do not use a personal account or token for work repositories without the human saying so.
- **Stays on the machine** (never committed to a shared repository, never sent): `factory/my/` (floors, budget, profile, product pages), `factory/state/` (runtime files and the saved chat), `factory/inbox/` (messages), the chat history, and tokens (Keychain only). `private/` is never committed either.

## Where each kind of file lives
Today:
- **Package, shared:** everything else under `factory/`, `docs/`, `herdr-layout/`.
- **Personal, this machine:** `factory/my/`, `factory/state/`, `factory/inbox/` and `private/`. `state/` and `inbox/` are never tracked anywhere; the gate fails if `state/` is.
- **Private instance repository against the public copy:** an instance may keep its own private repository that tracks `factory/my/` as a backup (decided, [options K](options.md)): delete the untracked `factory/my/.gitignore`, create the empty marker `factory/my/private-repo` (it stops the helper writing the ignore file back and lets the gate pass), then run `git add factory/my` once for new files, no `-f` needed. Public-repo users do nothing: the next `setup.sh` or gate run writes the ignore file, and the gate fails if a `my/` file is tracked in a clone whose origin is a public host without the marker. The public copy leaves `my/` and `private/` out, and has no names, addresses or home paths.
- **The human's checkout** of a floor's project is theirs; `factory/checkouts.py` only fast-forwards it when that loses nothing; when work is in the way it tells the floor's manager, who parks it on a branch `wip/<date>` with `factory/park.py` and keeps the checkout on an up-to-date main. Only a real conflict becomes a to-do for the human.

## What an installer script would do
Not written. It would: check step 1 and print the install command for what is missing, run `setup.sh`, make the two links of step 5, and offer `add_floor.py`. The logins and tokens would stay manual.

## Changing a part, or using another tool
See [extending](extending.md) for where each part can be changed and [providers](providers.md) for what is tied to Claude Code today.
