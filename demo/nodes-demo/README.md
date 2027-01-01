# Nodes demo

Working demo of ADR 0004 (several nodes, per-user access): 3 nodes, 2 people, a Gitea git server.
Everything is built as linux/amd64 (the only Linux Herdr build there is), so on an arm64 Mac it runs under qemu.

## Two stacks: the demo and your real floors (FA-196)
The same files run as two compose projects with their own names, volumes, ports and `hc` machine names. Nothing done to one changes the other.

| | Demo (throwaway) | Your real floors |
|---|---|---|
| Project | `nodes-demo` | `nodes-floors` |
| Command | `scripts/demo.sh [down [-v]]` | `scripts/floors.sh up\|setup\|recreate\|move` |
| `hc` machines | `demo1..3` (`scripts/add-to-my-app.sh`) | `node1..3` (`floors.sh setup`) |
| ssh, web, noVNC, Gitea | 2201-2203, 8081/8082, 6081/6082, 3000 | 2211-2213, 8091/8092, 6091/6092, 3010 |
| Kept over a recreate | keys, logins, checkouts, Gitea | the same, and each node's factory folder (state, inbox, settings) |

- **Set up real floors** (anyone with the repo; Docker running, `factory/setup.sh` done): `scripts/floors.sh setup`. Run it again any time, and after a restart.
- **New image or a broken container:** `scripts/floors.sh recreate`.
- **Floors that still run in `nodes-demo`** (set up before FA-196): `scripts/floors.sh move`, once. It stops the old containers, copies their volumes, factory folders and
  checkouts into `nodes-floors`, points `node1..3` at it and deletes nothing. Until you remove the old copies with the command it prints, `demo.sh` is refused.
- The demo scripts refuse `nodes-floors`. Never run `docker compose ... down -v` with `-p nodes-floors`: it forgets your floors.

## Start
The demo:
```sh
export DOCKER_CONTEXT=rancher-desktop        # only if you use Rancher Desktop
scripts/fetch-binaries.sh [folder]               # unpacks the two Linux tarballs into ./vendor (not committed); any missing from the folder (default ~/Downloads) is downloaded from releases.herdr.dev and its sha256 checked
docker compose up -d --build --no-recreate   # about 2 minutes the first time; --no-recreate: a running node is never recreated by accident
scripts/demo.sh down                          # stop (add -v to also forget the demo's keys, checkouts and Gitea data)
```

| What | Where |
|---|---|
| Gitea | http://localhost:3000, login `root` / `toor` (created automatically by `gitea-init`) |
| User 1 Herdr details (Go web view) | http://localhost:8081 (nodes 1 and 2, refreshes every 3 s; selecting text pauses the refresh so you can copy with Cmd+C) |
| User 2 Herdr details (Go web view) | http://localhost:8082 (nodes 2 and 3) |
| User 1 screen (noVNC) | http://localhost:6081/vnc.html (password: see below; black, see "Terminal view") |
| User 2 screen (noVNC) | http://localhost:6082/vnc.html (password: see below; black, see "Terminal view") |

Person 1 holds nodes 1 and 2, person 2 holds nodes 2 and 3. Access is the ssh key only: each node's `authorized_keys`
is built from `ALLOW` in `docker-compose.yml`.

A node holds public keys only (volume `pubkeys`, mounted at `/keys`); each private key is in its own volume (`userkey1..3`)
that only `keygen` and that user's container mount. A user container's ports listen on its own `desk` network (and loopback),
which no node is on; `door1` and `door2` publish them to your browser. Nodes can still reach published ports (through the
relays, or `host.docker.internal`), so a screen asks for a password no node can read:
`docker compose exec user1 cat /keys/vnc` (`user2` for the other). The read-only web views have no password. A stack made before this change had
nodes that could read every private key: run `docker compose up -d --build --force-recreate` (new keys are made; if your floors still run in this stack, only after `scripts/floors.sh move`, or they are lost), remove the old
volume with `docker volume rm nodes-demo_keys` (`<project>_keys` for another project) and, if its nodes are floors of your building,
run `scripts/readd-machines.sh ~/.ssh/herdr-demo` then `scripts/demo.sh`.

The web view (`web/`, Go standard library) runs inside each user container and shows what that user's own `hc ls`
and `hc read` return: each node with its state, floors and terminals, read-only. Open one browser tab per user. Test: `docker run --rm -v $PWD/web:/w -w /w golang:1.20 go test ./...`.

## Remote floors of your own factory
`scripts/floors.sh setup` makes the three nodes of `nodes-floors` real remote floors on this Mac in one repeatable command; see [docs/remote-nodes.md](../../docs/remote-nodes.md) ("Try remote floors on this Mac") and [docs/how-to-remote-instance.md](../../docs/how-to-remote-instance.md).

Claude login: run it with a long-lived token (`claude setup-token`) in `CLAUDE_CODE_OAUTH_TOKEN` and it writes `~/.claude-oauth-token` (mode 600, `herdr` user) on each node, saying `written` or `already there`. With none it says so, and names the nodes that need `docker compose exec -u herdr nodeN claude`, then `/login`. The agents on a node can read either login, and so can anyone who can enter the container.

### After a restart
1. Demo: `scripts/readd-machines.sh ~/.ssh/herdr-demo` if a card says `stale core id` (the nodes were rebuilt). Real floors: step 2 does it.
2. Real floors: `scripts/floors.sh setup`, with the token again if you use one: a restart empties the token file (the script does not put the token in the container's config). A `/login` is kept.
3. A provisioned node starts its dev and qa agents only when it starts with a login already there. A token written afterwards does not start them: `docker compose restart` does, if the login survives a restart.

Facts that cost time: node terminals are addressed `node2/t6`, not by name; floors whose budget pace is `off` are not started; creating a repo on the demo Gitea needs its admin account (`root`).

## Testing without touching the human's stack (FA-158)
Cause of the 2026-12-27 loss: a compose project is named after the folder (`nodes-demo`), and a git worktree has the same folder name, so a `docker compose up`
from a worktree was the human's project and recreated its nodes, and every terminal on alpha, beta and gamma was lost.
- The demo is project `nodes-demo` (the default names and ports); the real floors are `nodes-floors` (above). `scripts/demo.sh` uses `up -d --build --no-recreate`: a running node is left alone.
  To apply a new image on purpose: `docker compose up -d --force-recreate`, then `scripts/readd-machines.sh`. If your floors still run in this stack, only after `scripts/floors.sh move`.
- A test or QA run: `DEMO_PROJECT=qa-x scripts/qa-demo.sh up` (and `down` when done; `ps` to look). Its own containers, volumes and network, and every host port
  moved by `DEMO_PORT_OFFSET` (default 1..899 worked out from the name), so it cannot clash with the default stack. The script refuses the default project.
  `scripts/demo-env.sh` holds the logic (`DEMO_DRY_RUN=1 DEMO_PROJECT=qa-x scripts/qa-demo.sh up` prints the command); `factory/test_demo_project.py` tests it.
- The test scripts that act on a running stack (`test-agent`, `-demo-pr`, `-facts`, `-observer`, `-restart`, `-tokens`, and `replies-live.sh`) pick the project from `DEMO_PROJECT`, or `COMPOSE_PROJECT_NAME` (`demo.sh` itself reads only `DEMO_PROJECT`), and refuse what `demo.sh` refuses: a `nodes-demo` that still holds the real floors or their old copies (`scripts/demo-only.sh`). `test-facts.sh` takes back the commit it makes. `provision-agents.sh`, `web-stop.sh`, `web-start.sh`, `ensure-poller.sh`, `seed-demo-pr.sh`, `gitea-e2e.py`, `add-to-my-app.sh` and `readd-machines.sh` run by hand do the same.
- A test copy of the real floors' stack (`FLOORS_PROJECT=qa-f scripts/floors.sh ...`) adds its machines to `hc` as `qa-f-node1..3`, runs `setup` only with a building without the real floors (`SETUP_BUILDING=<checkout>`) and never runs `remote.py state`; `floors.sh move` for it needs `MOVE_FROM=<a test project>`.
- Never run a bare `docker compose up` from a worktree: use `qa-demo.sh`.
- dev and qa terminals: real agents when a Claude login is supplied (`CLAUDE_CODE_OAUTH_TOKEN`, or `/login` in the node) and the node is provisioned
  (`scripts/floors.sh setup`); they are started again by the node itself after a restart. Without a login the dummy stays and its first line says `DUMMY agent`.

## Floor demo
One command: `scripts/demo.sh` builds and starts everything, waits until both web views show their floors and prints
the two URLs. It runs `scripts/fetch-binaries.sh` itself if `vendor/` is missing (tarballs in `~/Downloads`, or `DEMO_TARBALLS=<folder>`).
Host ports are overridable: `DEMO_PORT_1`/`DEMO_PORT_2` (web views, 8081/8082), `DEMO_VNC_1`/`DEMO_VNC_2` (noVNC, 6081/6082), `DEMO_GITEA` (3000), e.g. `DEMO_PORT_1=8091 DEMO_PORT_2=8092 scripts/demo.sh`.

- http://localhost:8081 (person 1): floors `alpha` (node1) and `beta` (node2). http://localhost:8082 (person 2): `beta` and `gamma` (node3).
  Beta is shared and looks the same on both. Neither page shows the third floor (the person has no ssh key for it).
- Each floor has terminals `<floor>-manager`, `<floor>-dev`, `<floor>-qa`, started by the node's entrypoint with
  `hc run --bg --name <floor>-<role>`. The page shows each terminal's last 6 lines (`hc read`) and updates itself every 2 s.
- **Dummy:** the programs are `docker/node/dummy-agent.sh`: a fake progress line every 2-4 s, and now and then
  `NEEDS INPUT: approve step N? [y/n]`; the page shows such a terminal as **waiting** (orange) until the script
  "answers" itself 10-15 s later. No real Claude, no secrets, and the pages cannot send input (read-only).
- State comes from the output, not from `hc`: `hc ls` has no working/waiting state for plain programs (only for
  recognised agents like Claude Code), so the page looks for the last `NEEDS INPUT` line. A floor is just terminals
  whose name starts with `<floor>-`; `hc` has no floor concept of its own.

## Repos on the nodes
`gitea-init` creates three repos under `root`: `alpha`, `beta`, `gamma` (README + `hello.txt`). Each node clones the repo
named like its floor into `/home/herdr/work/<floor>` at start (retries until Gitea has it; a restart pulls) and the
floor's terminals run there: node1 has `alpha`, node2 `beta`, node3 `gamma`. The web view shows per floor the repo,
branch and last commit (read from the checkout with `hc exec --on <node> repo-info <floor>`, read-only). Git logs in with the node's read-only API token (a system git credential helper in the node image reads it from a private file; ND-014); no token is stored in any repo.
After a push to Gitea, update a node with: `docker compose exec node2 su herdr -c 'git -C /home/herdr/work/beta pull'`.

## Real agent per floor (ND-008)
Put your Anthropic key in a file `.env` at the repo root (gitignored, never committed): `ANTHROPIC_API_KEY=sk-ant-...` (behind a gateway such as LiteLLM, also `ANTHROPIC_BASE_URL=https://your-gateway`), then
`docker compose up -d` (or `scripts/demo.sh`). Compose passes it to the nodes at run time only; the entrypoint moves it
into a private file for the manager and out of the environment (the dev/qa terminals never see it).
- **With the key:** each floor's `<floor>-manager` terminal runs real Claude Code (sonnet) in the floor's repo. The agent answers with
  `gitea-comment <pr> <text>`, the only thing that writes to Gitea (comment starts with `[agent]`, which the poller ignores).
  `floors.sh setup` opens one pull request, "Demo: say hello", in `factory/alpha` and prints its URL (`scripts/floors.sh setup` prints it again; reused, never made twice). The repos are private: log in as root / toor first, or the page is a 404.
- **The poller (FA-115):** a small Go program (`poller/`, standard library), started whenever the Gitea read token exists (no model key
  needed), checks the floor's repo every 30 s (`INTERVAL`) for new issues, pull requests and comments. It types a number and a link, never the
  text, into a terminal: `ISSUE #n <link>` to manager, `REVIEW PR #n <link>` to qa, `COMMENT PR #n <link>` to dev (`COMMENT ISSUE` to manager); a role the floor lacks falls back to manager.
  Comments count only from `root` (`DEMO_COMMENTERS_<FLOOR>`). It remembers what it announced in `/home/herdr/.poller/state-*`.
  Try it: log in at http://localhost:3000 (root / toor), open the URL `scripts/seed-demo-pr.sh` prints (the list is http://localhost:3000/factory/alpha/pulls), comment, watch alpha-dev (the page also shows the last comment seen).
  Poller dead (Go's GC can crash it under qemu, and the restart loop with it)? `scripts/floors.sh setup` starts it where it is down (`scripts/ensure-poller.sh` does it for the demo).
  Check both steps (page opens, the agent's `[agent]` reply appears as a comment on the PR): `scripts/test-demo-pr.sh [seconds]` (demo up, an agent logged in on node1).
  Test the poller: `docker run --rm -v $PWD/poller:/w -w /w golang:1.20 go test ./...`; after a restart: `scripts/test-restart.sh`.
- **Without the key:** nothing breaks; all terminals, including the managers, are the dummy agent (the poller still runs).
- **Cost:** every comment is one message to a sonnet agent told to use at most 20 tool calls
  (it now edits and pushes, so typically several cents); the poller stops announcing after 20 messages per node start (`MAX_MSGS`). `docker compose stop` halts everything.
- **Accounts and tokens (ND-014):** `root` / `toor` (admin, the human) and `person1`, `person2` / `toor` (the people; collaborators with write on the repos of their floors:
  person1 alpha+beta, person2 beta+gamma; the repos are private). The `gitea-tokens` step creates API tokens, each node's only in its own volume
  (`tokens1..3`, root-only inside the node; the entrypoint copies them to private files for the terminals' user). No node holds the root password.

  | Node (floor) | Acts for | Read token (poller, git clone/pull) | Write token (`gitea-comment`) |
  |---|---|---|---|
  | node1 (alpha) | person1 | yes: `read:repository`, `read:issue` | yes (`REPLIES` on, the demo default) |
  | node2 (beta) | person1 | yes | yes (ND-022: all floors on by default) |
  | node3 (gamma) | person2 | yes | yes (ND-022) |

  Replies are posted **as the person** with that token, always starting `[agent]` (the poller never feeds them back). Without a write token `gitea-comment` says
  "replies are off for floor X ... nothing was posted". Turn replies on or off per floor with `DEMO_REPLIES_ALPHA|BETA|GAMMA=on|off` (in `.env` or the shell, then `docker compose up -d`;
  a floor turned off has its write token emptied). Who may comment to the agent: `DEMO_COMMENTERS_ALPHA|BETA|GAMMA` (space separated Gitea users, default `root`). Limits: a person's
  write token can write to every repo that person holds (node1's token for person1 could also reach beta); demo passwords only. Since ND-017 the manager's tools cannot read the tokens (see below).
  The web view shows this per floor in a **Replies** block (on/off, why, how to change), asked of the node with `reply-info` (never prints a token).
  Check: `scripts/test-tokens.sh` (needs the stack up; reply as person1 on `root/alpha` PR #1; `curl -u root:toor http://localhost:3000/api/v1/repos/root/alpha/issues/1/comments | jq '.[].user.login'`).
- **Model:** the manager runs `claude-sonnet-5-5` unless `DEMO_AGENT_MODEL=<name>` (in `.env`) says otherwise; it is started with an
  explicit `--allowedTools` list, so nothing is ever waiting for a prompt (don't-ask mode).
- **What the agent can do (ND-017):** while there is one agent per node it does whatever the PR needs. In its checkout `/home/herdr/work/<floor>` it may
  edit/create files (file tools limited to the checkout, `.git` excluded), `agent-switch`, `agent-status`, `agent-merge`, `agent-mv`, `agent-rm`, `ls`, the wrappers `agent-commit "<msg>"`, `repo-log`, `repo-show`, `repo-diff` (no options accepted, so nothing can write or read another file through a git flag), `agent-push`
  (push its commits to branch `change`, as the person; fast-forward only), `agent-sync` (refresh `origin/*`) and `gitea-comment`. Not allowed: other shell commands, `env`, reading files outside the checkout, network tools.
  **An allowed commenter (`DEMO_COMMENTERS_<FLOOR>`, default `root`) can therefore change code on the PR branch** through the agent; a comment is data, the poller prefix and the system prompt say so, and the agent refuses
  requests about tokens, env, config, other repos or other branches.
- **What stops it:** it runs as the unprivileged `herdr` user inside the node container; `main` is protected in Gitea (on the `factory/*` repos only `root` pushes and merges; the agent pushes to `change` only. The older `root/<floor>` repos have push off but **no merge whitelist**: anyone with write, the agent's token included, can merge there, so use `factory/*`); the read and write tokens are root-only
  (`/etc/herdr-tokens`) and used only by `agent-git` (root, reached through one `sudo` rule with four fixed commands) and the poller. Every git call the agent makes goes through fixed wrappers (`agent-env.sh`: no system/global config, no hooks, no fsmonitor, fixed GIT_DIR, refuse a nested `.git`), there is no raw `Bash(git ...)`. `agent-git` never runs git inside the agent's checkout (its config/hooks are agent-controlled):
  it builds a `git bundle` of the agent's new commits, checks it in a fresh root-owned repo and pushes only to `change` with the token passed through the environment, never argv.
  With replies off (no write token) `agent-push` says "replies are off for floor X: nothing pushed" and `gitea-comment` is refused too; the agent then only says so in its terminal.
  Residual: the Anthropic key is still readable by the agent user (file/env), as before ND-017; its shell allowlist is meant to keep it out of reach. Switch it all off per floor with `DEMO_REPLIES_<FLOOR>=off`.
  Check: `scripts/test-agent.sh` (no model needed; stack up).

## Real agents on the nodes: `scripts/provision-agents.sh` (DEMO ONLY, never run by the factory, never run in CI)
`BUILDING=<factory checkout> TEA_BIN=<tea, linux amd64: download `tea-<version>-linux-amd64` from https://dl.gitea.com/tea/ and `chmod +x` it> [MERGE=true] [GO_TARBALL=...] scripts/provision-agents.sh`, from this folder with the stack up. It writes the building over the node's copy (its questions, inbox, history, floor list and budget are kept) and removes its manager; `NODES="2"` limits it to some nodes.
After a code change run `python3 -I factory/sync-nodes.py <floor>` instead ([remote nodes](../../docs/remote-nodes.md)): it sends every file a start needs that is missing or differs and keeps the node's state and floor list.
- **No gateway needed.** `factory/my/gateway.env` is copied only if it exists. Without one the node agents use a claude.ai subscription: the script copies **no** credentials. Log in once per node as the `herdr` user: `docker compose exec -u herdr node1 claude`, then `/login` (same for `node2`, `node3`); the script says which nodes are not logged in. This is the safer choice: mounting your host credentials would put your subscription in every container (read-only does not stop an agent reading it). The login lives in the node's `claudeN` volume (`CLAUDE_CONFIG_DIR=/home/herdr/.claude`, which also holds `.claude.json`), so it survives `docker compose up --force-recreate` (only `docker compose down -v` forgets it; FA-109), and anyone who can enter the container can use it.
- **The Gitea token is made by the demo.** The script uses the demo's API as the floor's person (`person1` for alpha and beta, `person2` for gamma, password `toor`) to make a non-admin token and writes it to `.tokens/<floor>` here (git-ignored, mode 600). It is also written in plain text to `~/.git-credentials` on the node, so it is a throwaway of a demo server. `GITEA_TOKEN_FILE=<file>` uses your own person token instead. A token of `root` or an admin is **refused** before anything is copied.
- **It copies host files into the containers:** `factory/my/budget.json` (trimmed to the floor), `gateway.env` if you have one, and a copy of the building at HEAD. Anyone who can enter a container can read them.
- **It widens node managers:** `~/.claude/settings.json` on each node allows `hc send building-manager *` and `agent-*`, so a node manager can message your building manager.
- **`MERGE=true`** lets node managers merge. Demo only; the default is that a person merges.
- Untested until QA runs it.

## Read-only observer (ND-002)
A third person, `user3` (container with an ssh key only, no app, no web view), may only watch node2 (floor beta). On the node the
key is listed in `OBSERVE` (beside `ALLOW`, in `docker-compose.yml`; `DEMO_OBSERVE=` empty means nobody) and its `authorized_keys`
line is `command="/usr/local/bin/herdr-observe-only",restrict,pty <key>`: whatever the client asks to run is read as one terminal id
(`^[a-zA-Z0-9_-]+$`, else refused) and the only thing run is `hc attach --observe <id>` (keystrokes dropped, no resize); no id lists the terminals.
```sh
docker compose exec user3 ssh -tt -i /root/.ssh/id herdr@node2            # list (add -o StrictHostKeyChecking=no)
docker compose exec user3 ssh -tt -i /root/.ssh/id herdr@node2 beta-dev   # watch beta-dev (ctrl+\ detaches)
scripts/test-login-persist.sh                                              # FA-109: the Claude login survives a recreated container (own image and volume)
scripts/test-observer.sh                                                  # proves the limits (stack up)
```
user3 has no key on node1/node3. **An observer sees every terminal on the node and all its content**, so a secret printed in a terminal is visible to them.
Not per-terminal; for a browser view see ND-012.

## Who sees what (ND-015)
`scripts/who-sees-what.sh` (stack up, same `DOCKER_CONTEXT`/`COMPOSE_PROJECT_NAME`) prints a read-only matrix person x node x floor x tier
(`control` or `observe`). It is built from each node's `authorized_keys` (a forced-command key = observe; key blobs matched to people via `/keys`)
and the node's own `hc ls`, so editing a key file shows up on the next run, no restart. It sends only `cat` and `hc ls` to the nodes
(`scripts/test-report.sh` checks the matrix, revocation and that no write call is made, offline). Default demo: user1 alpha+beta, user2 beta+gamma, user3 beta observe.
There is no `/report` web page (the web views run per person; this is an admin view from the host).

## See each person's node list (the checks)
```sh
docker compose exec user1 hc machine ls          # node1, node2, both "connected"
docker compose exec user1 hc exec --on node1 hostname   # node1
docker compose exec user1 hc exec --on node2 hostname   # node2
docker compose exec user1 hc exec --on node3 hostname   # error: unknown machine "node3"

docker compose exec user2 hc machine ls          # node2, node3
docker compose exec user2 hc exec --on node1 hostname   # error: unknown machine "node1"
docker compose exec user2 hc exec --on node2 hostname   # node2
docker compose exec user2 hc exec --on node3 hostname   # node3
```
Checked by running it: all of the above gave exactly these results. The app itself runs and answers commands:
`docker compose exec user1 herdr-app do app.zoom_reset` prints `{"ok": true}`.

## Terminal view in the browser (ND-012) and the black app window
Each terminal name on the web page links to `/t/<name>` (e.g. http://localhost:8081/t/alpha-manager): the terminal's whole
screen as plain text (colours stripped), refreshed every second, read-only (GET only, no form; the server runs only `hc ls` and
`hc read`). The name must be one the person's own `hc ls` lists, else 404, so person 2 cannot open `alpha-manager`. It is a
stand-in for the Herdr app GUI, not the GUI itself (no window chrome, no keys sent from the browser).

The Herdr app itself starts in each user container (Xvfb, served over noVNC) but draws nothing visible: the only Linux build
is x86_64 and software rendering (llvmpipe) under qemu on arm64 gives a black window. Tried without luck: a
compositor (xcompmgr), `WGPU_BACKEND=gl` and `vulkan`. The real GUI waits for an aarch64 Linux app build or an
x86_64 host (noVNC then). Guacamole or WebRTC would not help: they only carry the same black screen.

## Gitea instead of GitLab CE
GitLab CE is amd64-only and never finished its first start under qemu (no listener after 45 minutes). Gitea has
native arm64 images and starts in seconds. Its API is not GitLab's (comment endpoints differ), which matters only for
the later poller (plan steps 4 to 7, out of scope here).

## Gotchas found
- `QEMU_CPU=max` crashes llvmpipe (`LLVM ERROR`); the user image sets `QEMU_CPU=qemu64,+sse4.2,+popcnt,+ssse3,+cx16`.
- `DISPLAY` and `XDG_RUNTIME_DIR` must be set before the first `hc` call (they are, in the image): otherwise the app
  window never answers and `hc` in `exec` looks at another socket.
- A window manager (openbox) made the window unresponsive, so none runs.
- Socket path limit (ADR finding): users have `HOME=/h`, so the `hc` socket path stays short.

## Remote hc (ND-018)
Each person's container reconciles its `hc machine` list every ~10 s (`reconcile` in `docker/user/entrypoint.sh`) against all nodes (`CANDIDATES`):
a node whose ssh key is accepted and that is missing is added; a listed node whose ssh says `Permission denied` (key revoked) is removed
(`hc exec --on <node>` then says "unknown machine"); a listed node that is not `connected` (it restarted) is logged in again; an unreachable node is left alone.
Grant or revoke by editing `/home/herdr/.ssh/authorized_keys` on the node: no restart of the person's container. After `docker compose restart node2` its floor terminals are started again and the web page recovers by itself.
Observer limit: the observer key runs a forced command, so `hc machine add` from user3 stores an entry that never connects (`connecting`; `hc exec --on` says
`n2 is unreachable: a different core answers there (null)`). Remove it with `hc machine rm`. Version skew: `hc machine ls` shows each machine's `version`; only one build (0.1.23) was available, so a mismatch is untested (ND-018 `## Checked`).
`scripts/test-remote.sh` proves all of this on its own stack (project `nd018r`, ports 38081/38082, torn down at the end).

## Floor facts as labels (ND-019)
Each node runs `publish-facts <floor>` (every 10 s) which puts `repo`, `reply` and `lastcomment` on the `<floor>-manager` terminal as labels (never a token).
The web view reads them with one `hc get <node>/tN` per floor instead of running `repo-info`/`reply-info`/`last-comment` on the node per refresh
(a missing label = older node: it falls back to `hc exec --on`). Look: `docker compose exec user1 hc get node1/t1 | jq .labels`; `scripts/test-facts.sh` (stack up) proves it.

## See the demo floors in your own Herdr app (ND-020)
The nodes' terminals carry the labels the app needs (`herdr.space=<floor>`, `herdr.tab=<role>`). Each node's ssh is published on the host, **bound to 127.0.0.1 only**
(`DEMO_SSH_1..3`, default 2201..2203). Give your public key as `DEMO_HUMAN_KEY` (environment or `.env`; file path or key text; empty = no extra key; it gets full control on every node, so
`scripts/who-sees-what.sh` lists you as `human` when it is set), start the demo, then on your own computer add the nodes and open the app:
```sh
DEMO_HUMAN_KEY=~/.ssh/id_ed25519.pub scripts/demo.sh
scripts/add-to-my-app.sh ~/.ssh/id_ed25519     # idempotent: adds demo1-3 as machines, lists demo1/tN, names the floors "<floor> (remote)" if the app is open
```
After `docker compose up -d --build` (FA-116): your key is kept in the `humankey` volume (set `DEMO_HUMAN_KEY` once; a rebuild without it reuses the stored one; `docker compose down -v` forgets it). Each rebuilt node has a new core id, so
the panel's entries go stale (the card says `machine demo1 stale core id`). Run this one command: `scripts/readd-machines.sh ~/.ssh/herdr-demo` (forgets entries that are not connected, adds them again; running it twice changes nothing; `scripts/test-readd.sh` proves it with a fake `hc`).

The app shows a space per floor under its machine, with the three terminals. Run the script again after opening the app so the names get "(remote)". `hc ls` shows `demo1/tN`.

## Which repo each floor uses (ND-021)
Alpha, beta and gamma use `factory/alpha|beta|gamma` on the demo Gitea (private; `main` protected, push only by root; branch `change` for the agent's pushes; no seed pull request:
open one from `change` when there is something to review, the poller delivers its comments). The path is node config, not caller input: compose `DEMO_REPO_ALPHA|BETA|GAMMA`
(default `factory/<floor>`, `root/<floor>` keeps the old layout) becomes the root-only file `/etc/herdr-tokens/repo`; `agent-git` (sync, push, comments) and the poller read only that.
`gitea-init` creates what is missing and never overwrites content; `docker compose up -d` repairs an existing volume. The `root/<floor>` demo repos are still created but are no longer the default.

`scripts/web-stop.sh` stops only the two web views (nodes, Gitea, the Herdr apps and noVNC keep running; exit 0 if already stopped); `scripts/web-start.sh` (and `scripts/demo.sh`) bring them back.

A node whose `/home/herdr/factory-src/factory` exists (real agents provisioned) does not start the dummy dev/qa terminals at container start; the manager terminal is unchanged and what does start keeps its `herdr.space`/`herdr.tab` labels.

## Agents may open pull requests (ND-022)
Replies/write tokens are on for all three floors by default (`DEMO_REPLIES_<FLOOR>=off` still means no write token: no push, no reply, no PR). On a **running** stack switch without recreating the nodes
(a recreate kills their terminals): `scripts/replies-live.sh` re-runs the token job and each node re-reads its tokens (`agent-git refresh-tokens`, operator only: not in the agent's sudoers).
The agent has one new tool, `agent-pr "<title>" ["<body>"]` (sudo to `agent-git pr-open`): it opens **one** pull request from `change` into `main` of the floor's own repo
(path from the root-only node config, ND-021), as the person the write token belongs to; title and body are the only inputs (title <= 200, body <= 4000 characters, passed through the environment to jq, never argv or a shell);
the body starts with an `[agent]` line (the poller never feeds `[agent]` text, nor an agent user, back to an agent); an open PR from `change` is printed instead of a second one; no commits ahead of `main`, an empty title or replies off are refused.
**Merging is human only**: `main` is protected with push *and merge* whitelisted to `root` only (gitea-init also updates existing protections), so the agent's token gets 405 on the merge endpoint. Who can make an agent act: the commenter allowlist (`COMMENTERS`).
Run `scripts/test-agent.sh` with a stack started with `DEMO_REPLIES_GAMMA=off` (it needs one floor off for the refusal tests).
