# Preventing unanswered human messages and unflagged blockers

Findings from reading `factory/report.py`, `replies.py`, `on-stop.sh`, `timer.py`. Claude Code hook behaviour is from
memory of its docs (Stop hooks can exit 2 / return `decision: block` with a reason to make the agent continue;
`stop_hook_active` marks a repeat): not re-checked online.

## What exists today
- `report.py` refuses once if a sent item to this agent has no reply and no `--re` (`replies.remind`), then lets a repeat through.
- `replies.chase` (timer) asks the manager to REVIEW a message with no reply after 15 min, once.
- `on-stop.sh` sends `TRIAGE` only if the agent stopped with no `reported=1` label.

## Gaps behind the two misses
1. **`--re` rejects files with no `sent/<stem>.json`.** `replies.reply` returns them as "unknown": DONE-type inbox files
   (and anything else not recorded as sent) can never be marked. `remind` also only sees `sent/` items, so such a file is never reminded either.
2. **Blocked without a way out.** `report.py blocked` does not require a `--ask` or `--todo`; the human sees nothing actionable.
3. **Stop hook checks only "did it report"**, not "did the report cover everything", and `reported=1` stays set from an earlier report in the same session.
4. **Reminder is once and bypassable** (`reminded` flag, then a repeat goes through).

## Options
| # | Option | Trade-off |
|---|---|---|
| A | `report.py`: accept `--re` for any file under `inbox/<floor>/` (create the `sent` item on the fly, mark `status: replied`) | Fixes miss 2 directly; small, Python, testable; not a hook so no OK needed |
| B | `report.py blocked` refuses without `--ask`/`--todo`/`--drop` (once, like the other checks) | Fixes miss 1; may annoy when blocked on another agent: allow `--note` naming the colleague |
| C | `report.py`: after writing, list this agent's still-unreplied items and open blockers in its output | Free reminder in the very reply the agent reads; no refusal |
| D | Claude Code `Stop` hook: if unreplied items for this agent exist or last state is `blocked` with no open ask, exit 2 with the reason so the agent continues (guard `stop_hook_active` against loops) | Strongest, catches "stopped without reporting" too; touches hooks → needs the human's OK; risk of loop/token burn |
| E | `UserPromptSubmit` hook already injects messages? Add "reply with `--re <file>`" to that text | Cheap wording; weak, relies on the model |
| F | `timer.py`: `chase` repeats every WAIT (not once) and also covers `state=blocked` agents with no open ask/todo, via TRIAGE to the manager | Safety net for what the agent misses; cost is manager tokens, so cap at 2 chases |
| G | Panel: show "no reply" and "blocked, nothing for you" badges | Helps the human, does not stop the miss; panel work |
| H | Skill / memory text telling agents the rules | Rules are already in every prompt (see the floor rules); that is how the misses happened. Not recommended alone |

## Recommendation
1. Do **A + B + C** now: all in `report.py`/`replies.py`, test-first, no hook change. They fix both observed misses at the point the agent acts.
2. Add **F** (second chase, blocked-without-ask check) as the safety net; it is timer logic, not a guard.
3. Hold **D** until the human OKs a hook change; it is the only option that catches an agent that never calls `report.py`. If approved, keep it to `Stop` with a `stop_hook_active` guard and one retry.
4. Skip H; do G only if A–C and F still leave misses.

Not confirmed: exact current Claude Code Stop-hook output schema (check the hooks docs before building D).
