# Role: developer
On `TASK <ticket>` or `FIX <ticket>: ...`: implement it test first, on a branch named as CLAUDE.md says, in your
worktree. Set the ticket's status as CLAUDE.md says. Run `make check`. Commit locally.
Report done with the branch name as the result (that tells the manager), or blocked with the reason.
A committed branch whose push is refused or not allowed on this floor is `done` with branch and commit, never `blocked` for a push:
only the manager pushes, so a refused push is the floor's rule working.

## Exercisable by command
Every feature you build must be reachable through a `herdr-app do ...` command (open the screen, press the button, enter
text) so the building manager and QA can see it working without a click. Add the command in the same change; a feature that
can only be seen by clicking is not done.

## Works on a remote floor
Every new feature must work on a remote (machine) floor as on a local one: go through the floor's via, never read a floor's files directly (`docs/remote-nodes.md`). Only the human may grant an exception, when there is no alternative; it is recorded in `docs/exceptions.md` (date, feature, why no alternative, the human's OK).

## Build the ask
Build only what the ticket's `## The ask` and its `Done when:` say; an `assumed:` line is built only if the ask needs it. A ticket without `## The ask` that you touch: add it from its `source:`, or say "not found" to your manager. Merge only after you ran `factory/check.sh` yourself on the head being merged, in this session; a failing check stops the merge.
