# Plan: floors on a remote machine (FA-064)

**Updated after reading the human's bundle** (`herdr-bundle`: `PROMPT.md`, `factory.patch` against v0.70.1, demo files; read only, nothing copied). The plan below was written before it: the bundle covers most of stages 1 to 3. Read "What the bundle already covers" first; the original stages stay for reference.

## What the bundle already covers
`factory.patch` is about 8,400 lines (a good part is two screenshots). The remote-floor part:
| Original stage | In the patch | Where |
|---|---|---|
| 1 Attach | Yes: `remote.py discover <machine>` groups terminals by the `<floor>-` prefix and drops known floors; `add` writes a floor with `machine` and `checkout`, no `path`, starting nothing | `factory/remote.py`, tests in `test_remote.py` |
| 2 Read-only view | Partly: terminals, branch and last commit per floor (`remote.py state`, shown in the floor header); the node's questions, to-dos, notes and manager history copied into `state/<floor>/` every 5 minutes; chat and typing to a node agent through the floor's `via` (`chat.py`, `desk.py`) | `remote.py`, `chat.py`, `desk.py`, `main.js` |
| 3 Agents there | Yes, behind `"node_agents": true`: `remote.py ready` refuses unless `guard.py` and `permit.py` match this building's SHA-256, the CLIs exist and the hooks call the node's guard; `start` runs roles with `hc run --bg --on`, auto permission mode, no bypass flag, no MCP; a mailbox terminal forwards node-to-building messages | `remote.py`, `start-floor.sh`, `docs/remote-nodes.md` |
| Safety by design | The node must run the same guard; flag off by default; an unreachable node leaves files as they were | tests `test_ready_only_with_the_same_guard_on_the_node`, `test_an_unreachable_node_leaves_the_files_alone` |

Not in the patch for stage 2: the **tickets and Board of a remote floor** (the roadmap, `docs/tickets/` and `board.json` are not read through `hc exec`). The copy is a push-style mirror of state files, not the allow-listed read commands I proposed.

Also in the bundle, **not remote floors** (each its own piece, some needing the human's OK): model gateway, Codex agents, Gitea floors and local merge, auto-update, notification and digest `push: false`, ADR 0004, and a 3-node Docker demo that `PROMPT.md` says was never run.

## What stages remain
Bundle code is a build, not a plan, so what is left is landing it safely:
1. **Land the remote-floor commit on main.** The patch is against v0.70.1 and main is past it (`main.js`, `desk.py`, `chat.py`, `timer.py` have changed), so it needs `git apply --3way` and conflict fixes, then `factory/check.sh`. Per `PROMPT.md` order: remote floors and DEV2 is commit 2 (gateway is commit 1 and it depends on it only if the files overlap: to check).
2. **Show the human the safety-relevant files first** (their rule, and `PROMPT.md` says so): `start-floor.sh` (gateway wrapper, Codex, starting agents on a node), `roles/_local-merge.md`, `provision-agents.sh`. `guard.py` and `permit.py` are not changed.
3. **Fill the stage 2 gap:** read a remote floor's tickets and board through `hc exec`, tests first, so the Board and roadmap work for it.
4. **Panel look:** a remote floor marked by machine (done in the header line) plus a try-out on a machine with Herdr, per `PROMPT.md` step 3.
5. **Run the demo** (3 nodes, Gitea) once, by the human or QA: it was never run. Needs Docker and the tea and Herdr Linux binaries that are not in the bundle.

## Proposed tickets, if you agree
- A: land the remote floor commit (rebase, check, docs `docs/remote-nodes.md`, `using.md`, `files.md`) ready, human OK needed for `start-floor.sh`.
- B: read a remote floor's tickets and board.
- C: try-out of remote floors on the demo (QA).
- Not ticketed: gateway, Codex, Gitea, auto-update, notification. Say if you want any of them taken one by one.

## One question left
Land the patch in the order `PROMPT.md` gives (gateway first), or only the remote floor commit and leave the rest for later? I recommend only the remote commit first, since it is what FA-064 asks for and the rest widens what needs your OK.

---

## Original plan (before the bundle)

Draft for refining with the human. No tickets yet. Stages 1 and 2 first, tests first; stage 3 waits for the human's OK.

## What I think it asks for
- A floor whose repository is on another machine (one `hc machine add` knows) shows in this panel like a local one, so the human watches and later runs it from one place.
- Nothing is copied here: the remote machine stays the source of truth.
- Local floors behave exactly as before.

## What is there now
- `hc` already reaches machines: `hc machine add`, `hc exec --on <machine>` (runs one program, no shell, returns output and exit code), `hc run --on`.
- Floors are local folders; `board.py` and the other scripts run `git -C <folder>` and read `docs/tickets/` from that folder.
- Floor settings live in the private floors file, which agents do not read. A new `machine` key beside `path` is the human's edit, or `add_floor.py`.

## Stage 1: attach (find floors)
1. A pure function `group_floors(hc_ls_output) -> {floor: [roles]}` groups terminals by the `<floor>-` name prefix.
2. `unknown_floors(groups, known)` drops floors already configured.
3. A command prints the offers per machine; a floor is added only when the human confirms (a `machine` plus `name`, no `path`).
Tests first: fake `hc ls` text in, grouped and filtered result out; nothing is written without the confirm flag; a malformed line is skipped.

## Stage 2: read-only view
1. One small function runs a remote program as `hc exec --on <machine> -- <argv>` with a timeout and returns text or an error. Nothing else touches the network.
2. `board.py` takes a "reader" for a floor: local reads files and runs `git -C`; remote runs `git -C <remote path>` and `cat` of ticket files through that function. Output is the same `board.json` shape, so the panel needs no change at first.
3. A remote that is down or slow gives "not reachable, last seen <time>" (the last good board is kept), never a hang or a crash.
4. The panel marks a remote floor with the machine name, so local and remote are told apart (the open point in options O).
Tests first: a fake reader returns canned git and ticket output and the board matches the local one; an error or timeout keeps the last board; a `path` floor never calls the remote function.

## Stage 3: agents there (needs the human's OK)
`start-floor.sh` would start each role with `hc run --bg --on <machine>`. That moves the guard and hooks to the other machine, so the remote needs Claude Code, the hook settings and the budget view. Not written until you agree; it is then its own ticket with a safety review.

## Questions for refining (the human decides)
1. Which machines: only ones already in `hc machine ls`? (assumed yes; no new way in)
2. May the factory run only a fixed list of read commands on a remote (git status, log, cat of tickets)? I would allow-list those and refuse anything else.
3. Remote path: set once per floor at attach time, from the human's reply, never guessed.
4. Messages and reports from a remote floor: stage 2 shows the board only; do you want its inbox read too, or left to stage 3?

## Risk and cost
- Stage 1 and 2 are read-only, in Python standard library, about 1 to 2 days together.
- Main risk: a remote reply is data from another machine; it is parsed, never run or trusted as instructions.
