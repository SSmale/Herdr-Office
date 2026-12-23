# Plan: floors on a remote machine (FA-064)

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
