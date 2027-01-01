# How to add a remote instance of your own

A remote instance is a machine you can reach by ssh that runs `herdr-core`; its floors show in the panel next to local ones.
To see it working first, run the demo: [remote-nodes.md](remote-nodes.md) ("Try remote floors on this Mac").

1. Key: make an ssh key for it (`ssh-keygen -t ed25519 -f ~/.ssh/<name>`) and put its `.pub` in the machine's `~/.ssh/authorized_keys`.
2. Machine: `hc machine add --name <machine> --install --via "ssh -i ~/.ssh/<name> <user>@<host>"`, then `hc machine ls --json`: its state must be `connected` (`hc machine login <machine>` if not).
3. Discover: `python3 -I factory/remote.py discover <machine>` lists the repositories and checkouts found there.
4. Floor: add a floor with `"machine": "<machine>"` and its `checkout` (see `demo/nodes-demo/floors.example.json`) through the panel's Add floor or `python3 -I factory/remote.py add <machine> <floor> <checkout>`.
5. Agents (optional): install this building's `guard.py`, `permit.py` and hooks on the machine, set `"node_agents": true`, and check `python3 -I factory/remote.py ready <floor>`. A card that says why it is not ready tells you the fix.
6. Claude login: run `claude` on the machine once and `/login`, unless you use a gateway. Claude's first-run screens (theme, folder trust) need no click on the demo nodes: `provision-agents.sh` pre-answers them (`scripts/claude-trust.py`, FA-114). On your own machine set the same keys in `~/.claude.json` (`hasCompletedOnboarding`, `theme`, `projects.<dir>.hasTrustDialogAccepted`).

For the real floors, `demo/nodes-demo/scripts/floors.sh setup` adds a rebuilt node's machine again. After rebuilding the demo nodes (`docker compose up -d --build`) run `demo/nodes-demo/scripts/readd-machines.sh <key>` once: a rebuilt node has a new core id, and the card says `machine <node> stale core id` (or `needs_login`, `unreachable`) until you do.

## Demo nodes with real Claude (token from the keychain)
Instead of `/login` in each node, the demo nodes can use a long-lived Claude token kept in the macOS keychain.
1. Once: `security add-generic-password -s herdr-claude-setup-token -a "$USER" -w` (it prompts; paste the token).
2. From `demo/nodes-demo`, start the stack with the token in that one command's environment only (no profile export, no file):
   `CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s herdr-claude-setup-token -w) docker compose up -d`
   `docker-compose.yml` passes `CLAUDE_CODE_OAUTH_TOKEN` to the three nodes by name (no value in the file). Never print the token.
3. In a node the entrypoint moves it out of the environment into `/home/herdr/.claude-oauth-token` (mode 600, agent user). `factory/gateway-env.sh` exports it for the agents `hc run` starts (they do not inherit the environment). A `CLAUDE_CODE_OAUTH_TOKEN` in a `gateway.env` wins.
4. The local building's `factory/my/gateway.env` is never written, and `provision-agents.sh` does not copy the token anywhere else.
The token is in the compose environment, so `docker inspect` on a node shows it: use this on your own machine only.

## The demo floors react to Gitea (FA-115)
The node's poller (`demo/nodes-demo/poller`) runs whenever the Gitea read token exists, with or without a model key, and uses no tokens when idle. Every 30 s (`INTERVAL`) it looks at the floor's own repo only and types one line, a number and a link and never Gitea's text, into a terminal:
- a new issue: `ISSUE #<n> <link>` to `<floor>-manager`; a new pull request: `REVIEW PR #<n> <link>` to `<floor>-qa`;
- a comment from an allowed commenter (`DEMO_COMMENTERS_<FLOOR>`, default `root`): `COMMENT PR #<n> <link>` to `<floor>-dev`, `COMMENT ISSUE #<n> <link>` to the manager. Comments starting `[agent]` and agent users are skipped.
- a role the floor does not have gets its message at the manager. What it announced is remembered in `/home/herdr/.poller`, so a restart repeats nothing.
Try it: open an issue and a pull request with a comment as `root` / `toor` at http://localhost:3000, then look at the three terminals. Prove the restart: `scripts/test-restart.sh` (agents back in `/home/herdr/work/<floor>`, origin right, poller running).

## What is demo-only, what is yours
| Demo only (never use elsewhere) | Yours |
|---|---|
| the key `~/.ssh/herdr-demo` | your own keys and machines |
| the Gitea `root` / `toor` login and the demo tokens | your own git host and tokens |
| the dummy agents and the Docker nodes | your Claude login on each machine |
| the binaries under `demo/nodes-demo/vendor/` (not committed) | the version of `herdr-core` you install |
