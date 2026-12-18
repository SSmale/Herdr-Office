# Permission prompts

How often agents stop on a tool permission prompt (UX-080). A prompt is worth a permission rule at 3 or more stops of
the same tool and command shape. The period to count is the last 2 weeks.

## How it is counted
No existing log records these stops: `permits.log` and `refusals.log` hold the factory's own asks and refusals, not
Claude Code's prompts. The `Notification` hook for `permission_prompt` now also runs `factory/promptlog.py`. It only
appends one line to `factory/state/prompts.jsonl` (not committed): time, floor, role, tool and the command shape (the
program and, for `git`, `gh` and the like, its subcommand; never arguments, paths or values). It changes no permission.

Count with `python3 -I factory/promptlog.py report 14`. The wait of each stop is the time from the prompt to the call's
result in the session log.

## Result
Counting starts the day the hook is merged and the agents are restarted (hook files are read at start), so there are no
counts yet: 0 days covered, 0 stops.

| Tool | Stops | Floors |
|---|---|---|
| (none yet) | | |

Repeated shapes (3 or more stops, candidates for a narrow rule): none yet. Run `report 14` after 2 weeks and fill this in.

## Recommendation on UX-048
Hold UX-048 until the counts exist. Prompts that repeat 3 or more times get a narrow permission rule first (each needs
the human's OK); build UX-048 only if prompts for different calls stay common after that.
