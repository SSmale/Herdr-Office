# Issue for the herdr app: let a mod command reply with a result

Posted: https://github.com/herdrdev/herdr-app/issues/2004

**Title:** A mod command cannot return a result to `herdr-app do`

**Problem.** `herdr-app do <mod>.<command>` answers `ok: true` as soon as the command is delivered to the mod. A command
that then fails (for example a script that exits non-zero) has no way to tell the caller: the mod can show a note in its own
window, but a script or an agent driving the app by command sees success.

**Wanted.** A way for a mod's command handler to return `{ok, error?, data?}` that `herdr-app do` prints and turns into its
exit code, or at least waits for the handler to finish.

**Today's workaround.** The factory panel writes the last Up/Down result to a state file after each move and callers read it
after `do`.
