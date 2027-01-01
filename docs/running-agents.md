# Running agents

Starting floors and the other agents, and the phone. [Back to the README](../README.md).

```sh
factory/start-all.sh               # the whole building: every floor, front desk, caretaker, timer, building manager (after a reboot; --restart for a fresh start)
factory/start-floor.sh <id>         # manager, analyst, dev, tester, UX, writer, support, infra, researcher, security, all idle
                                    # (a floor that lists "PKG" in its roles also gets a package extractor, and one that lists "CM" a community manager, and any of "DEV2", "DEV3", ... one more dev each, named <floor>-dev2 and so on: the community manager drafts replies for a public repository, never posts as you)
factory/start-floor.sh <id> --work  # any floor with a git path; ...and the manager picks a ticket straight away
factory/start-building-manager.sh   # looks after the building, the README, docs/ and factory/ideas.md
factory/restart-floor.sh <id>       # pick up new instructions; busy agents are left (--force)
hc ls --table                       # what is running
hc attach <floor>-manager           # watch or talk; ctrl+\\ to leave
hc kill <floor>-dev                 # stop one
```
Each agent gets a git worktree in the project's `.claude/worktrees/`, started from `origin/main`.
Changes to roles or hooks apply when an agent is next started.

**Managers know their staff.** A floor's manager is told which agents are on its floor (`<floor>-<role>`), so it asks for a UI audit from `-ux` when there is one and when a role is missing it asks the building manager, not you. The building manager adds the role and starts it.

**The factory's own floor.** A floor with `"under_building": true` works on this repository. The panel always draws
it directly below Building, and its agents are told that the package's backlog is theirs, that what the building
manager asks for comes first, that they change only
their own worktree, they never reload or restart the live building, and guard or permission changes need your OK.
These are instructions to the agents: the guard does not enforce them.

**No agent uses your `gh` or `glab` login (FA-058).** Every agent, floor or factory (building manager, front desk, caretaker,
interviewer), starts through `factory/gh-env.sh`, which runs in the agent's own terminal: `GH_CONFIG_DIR` and
`GLAB_CONFIG_DIR` point at empty folders (`factory/state/<floor or agent>/no-gh`, `no-glab`) and any inherited `GH_TOKEN`,
`GITHUB_TOKEN`, `GITLAB_TOKEN`, `GITLAB_ACCESS_TOKEN` or `GLAB_TOKEN` is removed. A floor with no token has no access to
its forge until you give it one; `start-floor.sh` and `health.py` say so. Your own `gh auth status` in your terminal is unchanged.

**Every floor credential is made one way.** Run `factory/make-token.sh <gitlab|cloudflare|github> <floor>` from your own
shell (never an agent session): it opens the provider's prefilled token page, takes the token on a hidden prompt, and stores
it in the keychain and in 1Password as `herdr-<service>-<floor>`, printing only the names. Agents read the keychain copy
and never touch 1Password; `health.py` warns for a keychain token in `floors.json` with no 1Password item (existence only).
The interface `<service> <floor>` is fixed so Terraform can later create the token in its place with no caller change.
It replaces the old `glab-tokens.sh` and `glab-to-1password.sh` (they lived only in the running checkout).

**A GitHub token per floor.** Give a floor
`"gh_token": "keychain:<service>"` (the default; read with `security find-generic-password -w -s <service>`) or
`"gh_token": "op://vault/item/field"` (read with `op read`, which may need Touch ID and so can fail on an unattended
restart) in `floors.json`. The file holds only the reference. `gh-env.sh` sets `GH_TOKEN` in the agent's terminal; the panel,
the timer and other floors do not get it, and the token is never in a command line, file or log. If the reference does not
resolve, the floor has no `GH_TOKEN` and a warning is printed. Applies when the agent is next started.

**A GitLab token per floor.** Same idea with `"glab_token": "keychain:herdr-glab-<floor>"` (or `op://...`), which sets
`GITLAB_TOKEN` for that floor's agents. Your one-time steps per GitLab floor: 1) in GitLab, signed in as admin, make a
personal access token with scope `api` (a per-project or fine-grained token if your GitLab offers one: a narrower token is a
second fence); 2) `security add-generic-password -a "$USER" -s herdr-glab-<floor> -w` and paste it; 3) add the `glab_token`
line to that floor in `factory/my/floors.json`; 4) restart the floor. A GitLab token's scope does not limit it to one
project, so the real fence is the empty config folder plus the guard (`docs/safety.md`).

Limits, plainly: **the agent can read its own token** (it is in its environment), so use a fine-grained token for that
one repository. The guard refuses commands that print or fetch a token or read `floors.json` (see
[safety](safety.md)), but it reads command text only. Git over HTTPS (the macOS keychain helper) can still use your own
credentials: `GH_TOKEN` limits `gh` only, and the deploy key below covers SSH.

### Setting up a token for a floor

1. On GitHub: **Settings, Developer settings, Personal access tokens, Fine-grained tokens, Generate new token**. Set
   **Repository access** to *Only select repositories* and choose the floor's one repository. Under **Repository
   permissions** give *Metadata: Read-only* (always on), *Pull requests: Read and write*, and *Administration: Read and
   write* only if agents must set topics. Pick the shortest expiry you can live with, then **Generate token** and keep
   the page open: it is shown once.
2. Copy the token, then in Terminal store it in your Keychain from the clipboard, so it is never in a file, your shell
   history or a message (the `-w` prompt cuts what you type at 128 characters, so do not type it there):
   `security add-generic-password -s herdr-gh-<floor> -a "$USER" -w "$(pbpaste)"`, then clear the clipboard: `pbcopy < /dev/null`.
3. In `factory/my/floors.json` give that floor `"gh_token": "keychain:herdr-gh-<floor>"`.
4. Restart the floor's agents (`factory/restart-floor.sh <floor>`).
5. Check: in one of that floor's agent terminals run `gh auth status`. It should say it is logged in with the
   `GH_TOKEN` environment variable. If it says there is no login, the Keychain entry was not found: the start-up
   warning names the service. To replace a token, run the `security` command again with `-U` added.

### A GitHub App for the community manager's posts

Replies sent from the **Drafts** screen (`factory/community.py`) are posted as the floor's own GitHub App, so they show the
app's name and never your login. Only the Send step reads this token; agents are not given it, and the guard blocks the usual ways of reading it, but it
is not a vault.

1. On GitHub: **Settings, Developer settings, GitHub Apps, New GitHub App**. Name it as it should appear on posts, untick
   **Webhook / Active**. Under **Repository permissions** give *Issues: Read and write* and *Pull requests: Read and
   write* (the least that allows a comment) and nothing else: no Contents, no Administration. It can comment and add labels;
   it cannot merge, close or change code. Then **Create GitHub App**.
2. **Install App** on a test repository only (*Only select repositories*).
3. Make an installation token (an hour's life). On the app's settings page note the **App ID** and press **Generate a
   private key** (a `.pem` downloads; keep it out of the repository). The **installation id** is the number at the end of
   the address of the app's install page (`github.com/settings/installations/<id>`). Then in Terminal:

   ```sh
   APP_ID=<app id>; INSTALL_ID=<installation id>; KEY=<path to the .pem>
   b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
   now=$(date +%s)
   h=$(printf '{"alg":"RS256","typ":"JWT"}' | b64)
   p=$(printf '{"iat":%d,"exp":%d,"iss":"%s"}' $((now-60)) $((now+540)) "$APP_ID" | b64)
   s=$(printf '%s.%s' "$h" "$p" | openssl dgst -sha256 -sign "$KEY" | b64)
   curl -s -X POST -H "Authorization: Bearer $h.$p.$s" -H "Accept: application/vnd.github+json" \
     "https://api.github.com/app/installations/$INSTALL_ID/access_tokens"
   ```

   The answer holds `"token": "ghs_..."`. Copy the token, then store it from the clipboard, never in a file or message
   (the `-w` prompt cuts what you type at 128 characters and current tokens are longer, so GitHub would answer 401):
   `security add-generic-password -U -s herdr-app-<floor> -a "$USER" -w "$(pbpaste)"`
   Then clear the clipboard: `pbcopy < /dev/null`.
4. In `factory/my/floors.json` give the floor `"app_token": "keychain:herdr-app-<floor>"` (or `op://vault/item/field`).
   **No expiry to chase (recommended):** instead of pasting a token, store the app's private key once and let the
   factory mint the one-hour token itself when it posts or checks (kept 50 minutes in `factory/state/app-token-<floor>.json`, mode 600, outside the repository, then made again; the token asks only for issues and pull requests write), so nothing expires unattended. Store the `.pem` from the clipboard
   (`security add-generic-password -U -s herdr-appkey-<floor> -a "$USER" -w "$(pbpaste)"`, then clear the clipboard),
   and in step 4 give the floor `"app_id": "<app id>"`, `"app_installation": "<installation id>"` and
   `"app_key": "keychain:herdr-appkey-<floor>"` (or `op://`) in place of `app_token`. Needs `openssl` (on macOS already);
   the key goes through a pipe, never a file. With `app_key` set, `app_token` is not used; without it `app_token` still works. A key stored with `-w` must be 128 characters or more, hence `-w "$(pbpaste)"` (FA-034).
5. Check: `python3 -I factory/community.py check <floor>` says which repositories the token reaches, which of `app_id`, `app_installation` and `app_key` is missing, and when the cached token ends (never the key), and posts nothing.
6. Labels (FA-059): the community manager sets labels itself, with the same app token, through three commands only:
   `python3 -I factory/community.py list-labels <floor>`, `label <floor> <number> add|remove <label>` (the label must already exist)
   and `create-label <floor> <label> [color]`. They act on the floor's own `gh_repo`, never on a repository named on the command
   line, and every call, refusals too, is one line in `state/<floor>/community/audit.log`; the **Drafts** screen shows
   `labels today: n` and `herdr-app do factory.label-count` puts `<floor>: <n>` on the clipboard. The guard lets only that
   floor's `-cm` agent run them (`gh issue edit`, `gh label`, `gh api` writes and `community.py send` stay refused for it).
   The App needs the permission **Issues: read and write** (GitHub, the App's settings, Permissions); without it the command says "GitHub refused (HTTP 403)".
   Comments stay drafts: only Send posts one.
   Convention findings (FA-174): the community manager also runs `conventions.py draft <floor>` and `sweep <floor>`; a finding becomes a fixed-text draft, never a post (see `docs/conventions.md`).
7. Test post: put a draft in `factory/state/<floor>/community/test.md` (first line the test repository's issue link, then the
   reply), open **Drafts**, press the link to check it opens the issue, then press **Send** twice. The comment shows the app's name. A token that has expired answers
   "GitHub refused the token": store a fresh one (step 3).

### Old history leaves the live folders (FA-011)

Once an hour the timer runs `factory/ageoff.py run`, which moves files older than the floor's `archive_days` (default 30; set it in
the floor's entry of the floors config) from `factory/state/<floor>/` and its inbox to `factory/state/archive/<floor>/`, and logs each
to `state/<floor>/ageoff.log`. Nothing is deleted. Try `python3 factory/ageoff.py plan <floor>` (moves nothing; also lists done
tickets the BA can move to `docs/archive/`) and `restore <floor> <path>`. Agents never read the archive at start.

### Watching a repository for new issues and pull requests

The timer runs `factory/triage.py`, which once a day (the first time it can from 06:00) looks at each floor that has
`"gh_repo": "owner/name"` in `floors.json`. It also needs `"gh_access": "read"` and a `"gh_token": "keychain:<service>"`
reference to a fine-grained token with only *Metadata*, *Issues* and *Pull requests: Read-only* on that repository.
Adding another floor is those three entries and nothing else. That token is also the one the floor's agents get.

Each open issue or pull request, and each one closed or merged in the last 14 days, gets a file in `factory/state/<floor>/triage/`; bots are skipped, and one the
maintainer replied to last comes back only on a new comment. When something is new there is one History entry listing
the files, and the floor's analyst is woken (a closed item never seen before is written but wakes nobody unless it was
commented on after it closed) (if it is not running, the entry is what remains). Nothing is posted.

It never prompts. With `op://`, a locked or missing Keychain entry, another `gh_access` or a failing `gh`, it skips
the floor and puts one item on your to-do list.

**What the text can do:** titles and bodies are written by strangers and the analyst reads them. The message that
wakes the analyst holds only a count and file paths, and the files mark the text as data; that lowers the risk of
injected instructions, it does not remove it. The read-only token limits what GitHub would accept, not what a shell can
do.

### Pushing over SSH only to the floor's own repository

A token limits `gh`, not `git push` over SSH, which uses your own key and so reaches every repository you can. A
**deploy key** works for one repository only. Give a floor `"ssh_key": "<path to the private key file>"` (outside the
repository, for example `~/.ssh/herdr-<floor>`); its agents then get `GIT_SSH_COMMAND` with that key alone
(`IdentitiesOnly`, no agent), and only they: the panel, the timer and other floors do not. If the file is not there the
floor starts with SSH disabled and a warning, never with your key. A floor without `ssh_key` keeps using your key.

A floor whose repository is public must have one: set `"public": true` on it in `floors.json` and `start-floor.sh`
refuses to start it without an `ssh_key`.

1. `ssh-keygen -t ed25519 -N "" -f ~/.ssh/herdr-<floor>` (no passphrase, so an unattended restart works).
2. On GitHub: the repository's **Settings, Deploy keys, Add deploy key**; paste the contents of
   `~/.ssh/herdr-<floor>.pub`. Tick **Allow write access** only if the floor pushes (only its manager does); a floor that
   never pushes gets a read-only key.
3. In `factory/my/floors.json` set `"ssh_key": "~/.ssh/herdr-<floor>"` (and `"public": true` for a public repository).
4. Restart the floor's agents. Check: `ssh -i ~/.ssh/herdr-<floor> -o IdentitiesOnly=yes -T git@github.com` greets the
   repository by name; the same command against another repository is refused.

**The agent can read its own key**, as it can its own token, and the guard cannot stop a script reading a file. Use a
key for one repository and nothing else. HTTPS pushes use the token rule above.

**Other secrets as environment variables** (a Cloudflare or GitLab token a floor's tools read). Store each in the Keychain
(`security add-generic-password -s herdr-<name> -a "$USER" -w`, which prompts, so nothing is in your history), then give the
floor `"env": {"CLOUDFLARE_API_TOKEN": "keychain:herdr-<name>"}` (or `op://vault/item/field`) in `factory/my/floors.json`.
`gh-env.sh` exports them inside each agent's terminal when the agent starts (`envvars.py`), so you do not export anything
yourself. Restart the floor's agents to pick up a change. A reference that does not resolve warns and is left unset.

Never put a token in `floors.json`, a ticket or a message to an agent: the file holds the Keychain name only.

**Who decides.** The BA settles a ticket's detail itself, or with its manager, who may ask ux or dev, and writes
each choice in the ticket as `assumed:`. You are asked what to build, why and in what order, and anything hard to
undo or about money, secrets, personal data, privacy, security or a deploy. Correct an assumption through the inbox.

**Meetings.** Work is handed over by default. A floor manager may call a short meeting to refine a ticket, review a
design or crack a stubborn failure: one shared file in `factory/state/<floor>/meetings/`, one turn each from two or
three agents, and the manager decides. The file has a fixed shape (topic, chair, members, question, options, decision; see
`factory/roles/_meetings.md`) so the History view's Meetings tab can show it. Not for building or reviewing.

**Restarting the building manager or caretaker:** `factory/restart-agent.sh building-manager|building-care` detaches, kills, restarts and logs to `factory/state/restart-agent.log` (running `start-all.sh --restart` from inside the manager killed the script with it, so the manager never came back). Before restarting itself the manager sends the caretaker `WATCH building-manager`; the caretaker looks after a minute and restarts it if it is not live.

**Caretaker:** `factory/start-caretaker.sh` adds a second agent on the top floor for this Mac. The timer measures disk
(what macOS can make available, as System Settings shows, not just the empty space) and load every ten minutes (shown
under the building) and tells the caretaker when the disk is 90% full or the load is
over twice the cores, or the Go build cache passes 15 GB (Go only drops entries unused for five days). At 90% disk it runs `factory/clean.sh --yes`, which removes only rebuildable caches (CI runners, Docker build, Go build); no agent may delete
anything else in Docker. Run the script without `--yes` to see what it would remove.
It also removes Docker test leftovers (`qa-*` compose projects, test database containers named in a to-do), never the demo nodes, the trial stack or a dev database; and the test database volumes `budget-dev-*qa-data`, `budget-mgr-*-data` and numbered `budget-(dev|qa|ux)-N-data` (guard: the caretaker alone, `docker volume rm` as a command on its own). Other named volumes outside `down -v` still need you.

**Team:** `floors.json` may list a floor's `roles`; by default it gets all of them. Idle agents use no tokens.

**CLAUDE.md:** each floor's manager keeps a short, true one in every repository it looks after, and a change that makes it
wrong fixes it too (`factory/roles/manager.md`).

Needs Claude Code 2.1.228 or later for Remote Control.

**The building manager's chat** compacts at 150k tokens (`start-building-manager.sh`), because every step re-reads the
whole chat.

**Questions on your phone:** `factory/start-front-desk.sh` starts `front-desk`, a chat in the Claude app that asks the
running floors' open questions in the question box, four at a time, each starting with its floor's name, and passes
your answers back as the panel does. Each question says why it matters and what follows from each choice;
"(Recommended)" is the asker's mark; the panel ticks it when the question opens, but nothing is sent until you press Send. `report.py` refuses a question without
the why line or a choice without its consequence once, naming what is missing; sent again unchanged, it goes through.
A question about a pull request or branch the same agent already asked about (open or answered, even reworded) is refused once too, pointing at the ANSWER files.
Switched-on floors come first, then security, production and failing builds, then
merges and blocks; planning questions last.
The desk also sits in the building manager's office on the panel; ⚠ there means a box is open.
Questions you skip stay on the panel only. If the box is dismissed, it asks again within five minutes. The managers
don't ask this way: the messages they receive end with Enter, which could answer a box. To save tokens it runs on Haiku
with only the shell and the question box: no plugins, connectors or your own settings.

**What `report.py` checks (FA-054):** `--re <file>` accepts any file of the reporter's own floor under `inbox/<floor>/`, even one the panel never listed (a DONE or INBOX note): it is added as a message to that agent and marked replied; a path outside that folder or another floor's is refused. A `blocked` report with no `--ask`, `--todo`, `--drop` or a `--note` naming a colleague (`<floor>-<role>`) is refused once, saying what is missing; sent again unchanged, it goes through. After every report its output lists the agent's own still-unanswered messages (file, age, first words) and its open asks and to-dos, one per line; this never refuses.

The Claude app shows the agents' chats. A Herdr mobile app can connect over SSH instead: the Mac needs Remote Login on
(System Settings, General, Sharing) and the phone's public key in `~/.ssh/authorized_keys`.

**From your phone or browser:** manager sessions start with Remote Control and appear in the Claude app (Code)
under their agent name. The Mac must be awake: closing the lid puts it to sleep.

## The Stop hook (FA-056)
`factory/stop-check.py` runs on every stop, before `on-stop.sh`. If the agent has a message of the human's with no reply, or its last report was `blocked` with no open ask or to-do, it blocks the stop once with the reason and the one `report.py` command to run. It asks once: while the agent is continuing because of the hook (`stop_hook_active`) it lets it stop. Managers, terminals outside a floor and any error in the check are left alone. `on-stop.sh` tells the building manager of a floor manager that stopped unreported only when a message of yours from the last day is still unanswered; agents' messages do not count.

## Parking (FA-175)
A floor whose manager reports `idle` twice, with its board unchanged between the two reports, is **parked**: the timer
sends it no `NEXT`, no wake and no BA grill, so an idle floor costs no tokens. It wakes (and counts again from nothing) when
a ticket on its board changes, one of its questions is answered or dismissed, you write to it (a message or the panel's
Send), or one of its agents is started. The mark is `factory/state/<floor>/parked.json` (never in the repository); a
`done` or `blocked` report, a floor over its limit or on a weekly hold are never parked. `factory/parking.py` holds the rule.

## What the timer chases (FA-055)
- A message from the human with no reply after 15 minutes: the floor manager is asked to review it, again after another 15 minutes, at most twice in all.
- An agent that is `blocked` with no open ask or to-do on its floor: the floor manager gets one `TRIAGE` message naming the agent, once per 15 minutes, at most twice per blocked spell. Leaving `blocked` clears the count.
- Only names are sent, never text from outside. A floor held by the budget gets nothing.

## Floors keep moving when the human is away (FA-027)
A manager never idles behind an open question while other unblocked work exists. A question left unanswered for over 24 hours is
settled by the manager when its recommended option is reversible and low-risk (a checklist in `factory/roles/manager.md`): the
ticket records `assumed: <what> (why, taken after 24 h)`, one `--note` reports it, and a file in `state/<floor>/gazette/` puts it in
the next newspaper edition with how to undo it. The human's later answer wins. Never taken this way: merges to protected branches,
deploys, remote deletions, secrets, spending, permissions, and changes to guard, permit, hooks or budget ceilings. Near the weekly
refresh the timer's `NEXT` nudge also asks for more work (see `docs/budget.md`).

## Day to day: what looks after itself
Moved from the README (FA-138).

- **After a reboot:** agents stop; your files, worktrees and state stay. Open Herdr, then run `factory/start-all.sh` (floors, front desk, caretaker, timer, building manager). A floor that cannot start (Home Assistant has no path) is reported and skipped; the rest still start. Chats start fresh.
- **Your checkouts:** every 15 minutes `factory/checkouts.py` (no tokens) fetches each floor's repositories in your own folders, fast-forwards main, and leaves a finished branch for main. It never discards or overwrites: when work is in the way it tells the floor's manager once, who parks it on a branch `wip/<date>` (`factory/park.py`) and puts the checkout back on main. You get a to-do only for a real conflict, and the wip branch stays for you to look at. Commits already pushed and waiting for a merge are left alone.
- **Documents that drift:** every 30 minutes `factory/doccheck.py` (no tokens) reads the roadmap of each floor with increments: no "Updated" date, a Now that is finished or has no ticket, a Next ticket already done, a link to a missing ticket, or an open ticket on neither the roadmap nor `options.md`. The floor's manager is told once, and again only when it changes. It cannot tell whether an idea you sent made it onto a page.
- **More than one dev:** a floor's `roles` may list `DEV`, `DEV2`, `DEV3`, ...: each starts its own agent (`<floor>-dev2`), desk, chat and budget line, with the dev role text; the manager gives each its own ticket.
- **Hourly log:** on the hour the timer writes an entry to the building's history (floor `building`): per floor, what is working, and if idle, why; plus what the timer did to fix it (nudges, stalls, backups). The building manager adds its own fixes with `history.py add building building-manager fix "..."`.
- **Issue triage:** a floor with `gh_repo` has its GitHub repository checked every morning with a read-only token (see "Watching a repository" above).
- **What is yours:** floors and budget are in `factory/my/` (copied from `factory/examples/`; this machine only, see [install](install.md#where-each-kind-of-file-lives)). Each agent's chat is also saved under `factory/state/` (gitignored) so it survives `/clear`; see [safety](safety.md).
- **Generated files:** `claude-hooks.json`, `front-desk-hooks.json` and `layouts/factory.json` are written by `setup.sh` from `factory/examples/`: change the example, then run it again. Roles write `__REPO__` for this folder; it is filled in when an agent starts.
- **Weekly ceiling:** at the ceiling the factory stops completely: every message is held until the reset and the timer starts nothing ([budget](budget.md)).
- **Screenshots:** the README's and [using.md](using.md)'s come from sample data (`"demo": true` in the layout's props): `python3 factory/shots.py --sandbox` retakes them in the design sandbox (`--list` names them; without `--sandbox` it refuses, as a layout switch reloads the live panel with no banner).
- **Shared layout:** the public copy has a `herdr-layout/` folder (layout in demo mode, mod, `RECIPE.md`, `preview.png`).

## Conflict-marker hook on another floor's repository (FA-148)
Install it with one command (safe to repeat): `sh __REPO__/factory/hooks/install.sh /path/to/floor/repository`
(use this repository's folder for `__REPO__`).
