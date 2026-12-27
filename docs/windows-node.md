# What does not work on a Windows node

A snapshot of a Windows 11 machine reached over ssh, to cut later tickets to fit (epic `windows-node`: FA-125 to FA-129). Each ticket that fixes a row updates it. [Back to the README](../README.md).

Known on the test machine: the default ssh shell is cmd.exe; `git` is on the PATH; `python` is only the Microsoft Store stub (no real Python); `claude` and `node` are not installed; there is no work folder yet. Status is one of **works**, **does not work**, **untested** (no probe has been run; the cause says what is missing).

| Part | Status | Cause | Fix |
|---|---|---|---|
| ssh login and `hc exec` reaching the machine | works | ssh answers; the command runs in cmd.exe | none needed |
| `git` | works | on the PATH | none needed |
| Python 3 (`python3 -I factory/*.py`) | does not work | `python` is only the Store stub, `python3` is absent; every factory script is Python | FA-128 |
| The sh scripts (`factory/*.sh`: `gateway-env.sh`, `on-stop.sh`, `check.sh`, `setup.sh`) | does not work | no `sh` on the default PATH; the scripts use POSIX tools (`sed`, `shasum`, `find`) | not planned (a node runs agents through its own Python launcher, FA-128) |
| `hc` finding itself on the node | does not work | `remote.py` checks with `command -v`, which cmd.exe lacks, so `hc` is reported `hc_missing` | FA-125 (cause written up in `docs/operations.md`) |
| `remote.py` state and ready (FA-128) | works | on a floor whose checkout is a drive path (or `"os": "windows"`), `state` runs `git` directly and `ready` looks for each tool with `where.exe`, no `sh`; checked against the node: reports `python, claude not installed`. The Store `python` stub counts as missing | none needed |
| `remote.py` pull, live, History (FA-129) | works | state files are read with `cmd /c if exist ... type`, folders with `dir /b`, the checkout's main with `git ls-tree`/`git show`; History days land under `state/<floor>/history/` as for a Linux floor. Token spend shows as unknown (the logs are read with `find`/`grep`). Written test first with the fake runner; not yet run against the node | run it on the node |
| `hc exec` quoting under cmd | works | `hc exec --on` runs the program as given with no shell, so `hc_runner` needs no quoting change; only the `sh -c` one-liners inside it fail (row above) | FA-128 (state, ready) |
| Paths and separators | does not work | `~/.local/bin/hc`, `/state/<floor>/...`, `--cwd /` and `os.path.expanduser("~")` assume `/` and a POSIX home; a Windows home is `C:\Users\...` | FA-128 |
| `guard.py` and the hooks (`claude-hooks.json`) | does not work | hooks run `python3 -I .../guard.py` and the node's guard cannot be compared with ours (no `sha256sum`); `ready` therefore always says "agents cannot start" on a Windows floor, after naming any missing tool. Changing the guard needs the human's OK | FA-160 (needs the human's OK) |
| `claude` agents (`node_agents`) | does not work | `claude` is not installed, and `start_argv` runs `sh gateway-env.sh`; `start` refuses while `ready` gives a reason, so no agent starts | install Python and Claude Code (human to-do); a Windows launcher is not planned |
| `node` / the gpui panel on the node | does not work | `node` is not installed; the panel runs on the Mac only, a node needs none | not planned |
| `git` for floors (log, branch, `rev-parse`, `ls-tree`, `show`) | works | `remote.py` runs `git` directly with `hc exec --cwd`, one call each, no `sh`; `\r\n` is turned into `\n` (FA-129) | none needed |
| `tea` (Gitea): `ci`, `gitea_issues` | works if `tea` is on the cmd PATH | already called directly (no `sh`); needs `tea` installed on the node, otherwise the card says CI is unknown (FA-129) | install `tea` on the node |
| The panel's node cards (machine, `state/remote/<floor>.json`) | untested | the cards read what `remote.py state` writes, and that cannot run until FA-128; the card code itself has no Windows part | FA-128 |
| `remote.py discover` and `add` | works | `discover` reads the Mac's `hc ls` (no ssh to the node), strips `\r\n`; `add` writes a floor with a `C:\...` checkout and the usual set-up (FA-127) | none needed |
| Work folder on the node | does not work | no work folder yet; nothing creates one | FA-128 |
