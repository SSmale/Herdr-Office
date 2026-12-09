# Running agents

Starting floors and the other agents, and the phone. [Back to the README](../README.md).

```sh
factory/start-all.sh               # the whole building: every floor, front desk, caretaker, timer, building manager (after a reboot; --restart for a fresh start)
factory/start-floor.sh <id>         # manager, analyst, dev, tester, UX, writer, support, infra, researcher, security, all idle
factory/start-floor.sh <id> --work  # any floor with a git path; ...and the manager picks a ticket straight away
factory/start-building-manager.sh   # looks after the building, the README, docs/ and factory/ideas.md
factory/restart-floor.sh <id>       # pick up new instructions; busy agents are left (--force)
hc ls --table                       # what is running
hc attach <floor>-manager           # watch or talk; ctrl+\\ to leave
hc kill <floor>-dev                 # stop one
```
Each agent gets a git worktree in the project's `.claude/worktrees/`, started from `origin/main`.
Changes to roles or hooks apply when an agent is next started.

**Managers know their staff.** A floor's manager is told which agents are on its floor (`<floor>-<role>`), so it asks for a UI audit from `-ux` when there is one and only asks you when the role is missing.

**The factory's own floor.** A floor with `"under_building": true` works on this repository. The panel always draws
it directly below Building, and its agents are told that the building manager gives them their work, they change only
their own worktree, they never reload or restart the live building, and guard or permission changes need your OK.
These are instructions to the agents: the guard does not enforce them.

**A GitHub token per floor.** Without it every floor's agents use your own `gh` login. Give a floor
`"gh_token": "keychain:<service>"` (the default; read with `security find-generic-password -w -s <service>`) or
`"gh_token": "op://vault/item/field"` (read with `op read`, which may need Touch ID and so can fail on an unattended
restart) in `floors.json`. The file holds only the reference. `start-floor.sh` then starts that floor's agents through
`factory/gh-env.sh`, which runs in the agent's own terminal, sets `GH_TOKEN` there and points `GH_CONFIG_DIR` at an
empty folder so `gh` cannot use your login; the panel, the timer and other floors do not get it, and the token is
never in a command line, file or log. If the reference does not resolve, the floor has no `GH_TOKEN` and a warning
is printed. Applies when the agent is next started.

Limits, plainly: **the agent can read its own token** (it is in its environment), so use a fine-grained token for that
one repository. Until FA-002, another floor's agent could read a token with `security find-generic-password` or from
`ps`/the environment, because the guard does not yet stop that. Git over HTTPS (the macOS keychain helper) and over SSH
can still use your own credentials: `GH_TOKEN` limits `gh` only (FA-004).

**Meetings.** Work is handed over by default. A floor manager may call a short meeting to refine a ticket, review a
design or crack a stubborn failure: one shared file in `factory/state/<floor>/meetings/`, one turn each from two or
three agents, and the manager decides. The file has a fixed shape (topic, chair, members, question, options, decision; see
`factory/roles/_meetings.md`) so the History view's Meetings tab can show it. Not for building or reviewing.

**Caretaker:** `factory/start-caretaker.sh` adds a second agent on the top floor for this Mac. The timer measures disk
(what macOS can make available, as System Settings shows, not just the empty space) and load every ten minutes (shown
under the building) and tells the caretaker when the disk is 90% full or the load is
over twice the cores, or the Go build cache passes 15 GB (Go only drops entries unused for five days). At 90% disk it runs `factory/clean.sh --yes`, which removes only rebuildable caches (CI runners, Docker build, Go build); no agent may delete
anything else in Docker. Run the script without `--yes` to see what it would remove.

**Team:** `floors.json` may list a floor's `roles`; by default it gets all of them. Idle agents use no tokens.

Needs Claude Code 2.1.228 or later for Remote Control.

**The building manager's chat** compacts at 150k tokens (`start-building-manager.sh`), because every step re-reads the
whole chat.

**Questions on your phone:** `factory/start-front-desk.sh` starts `front-desk`, a chat in the Claude app that asks the
running floors' open questions in the question box, four at a time, each starting with its floor's name, and passes
your answers back as the panel does. Switched-on floors come first, then security, production and failing builds, then
merges and blocks; planning questions last.
The desk also sits in the building manager's office on the panel; ⚠ there means a box is open.
Questions you skip stay on the panel only. If the box is dismissed, it asks again within five minutes. The managers
don't ask this way: the messages they receive end with Enter, which could answer a box. To save tokens it runs on Haiku
with only the shell and the question box: no plugins, connectors or your own settings.

The Claude app shows the agents' chats. A Herdr mobile app can connect over SSH instead: the Mac needs Remote Login on
(System Settings, General, Sharing) and the phone's public key in `~/.ssh/authorized_keys`.

**From your phone or browser:** manager sessions start with Remote Control and appear in the Claude app (Code)
under their agent name. The Mac must be awake: closing the lid puts it to sleep.
