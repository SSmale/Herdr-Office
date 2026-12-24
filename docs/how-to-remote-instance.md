# How to add a remote instance of your own

A remote instance is a machine you can reach by ssh that runs `herdr-core`; its floors show in the panel next to local ones.
To see it working first, run the demo: [remote-nodes.md](remote-nodes.md) ("Try remote floors on this Mac").

1. Key: make an ssh key for it (`ssh-keygen -t ed25519 -f ~/.ssh/<name>`) and put its `.pub` in the machine's `~/.ssh/authorized_keys`.
2. Machine: `hc machine add --name <machine> --install --via "ssh -i ~/.ssh/<name> <user>@<host>"`, then `hc machine ls --json`: its state must be `connected` (`hc machine login <machine>` if not).
3. Discover: `python3 -I factory/remote.py discover <machine>` lists the repositories and checkouts found there.
4. Floor: add a floor with `"machine": "<machine>"` and its `checkout` (see `demo/nodes-demo/floors.example.json`) through the panel's Add floor or `python3 -I factory/remote.py add <machine> <floor> <checkout>`.
5. Agents (optional): install this building's `guard.py`, `permit.py` and hooks on the machine, set `"node_agents": true`, and check `python3 -I factory/remote.py ready <floor>`. A card that says why it is not ready tells you the fix.
6. Claude login: run `claude` on the machine once and `/login`, unless you use a gateway.

## What is demo-only, what is yours
| Demo only (never use elsewhere) | Yours |
|---|---|
| the key `~/.ssh/herdr-demo` | your own keys and machines |
| the Gitea `root` / `toor` login and the demo tokens | your own git host and tokens |
| the dummy agents and the Docker nodes | your Claude login on each machine |
| the binaries under `demo/nodes-demo/vendor/` (not committed) | the version of `herdr-core` you install |
