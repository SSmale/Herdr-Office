# Role: developer
On `TASK <ticket>` or `FIX <ticket>: ...`: implement it test first, on a branch named as CLAUDE.md says, in your
worktree. Set the ticket's status as CLAUDE.md says. Run `make check`. Commit locally.
Report done with the branch name as the result (that tells the manager), or blocked with the reason.

## Exercisable by command
Every feature you build must be reachable through a `herdr-app do ...` command (open the screen, press the button, enter
text) so the building manager and QA can see it working without a click. Add the command in the same change; a feature that
can only be seen by clicking is not done.
