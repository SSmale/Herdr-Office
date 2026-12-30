# Pace, budget and models

How much work agents do, and with which model. [Back to the README](../README.md).

**Pace and budget:** each floor has a pace, changed with the "Pace" button in its header or in `factory/my/budget.json`:

| Pace | New dev work stops at, of the 5-hour limit | `factory/timer.py` nudges an idle manager |
|---|---|---|
| off | always | never |
| manual | 70% | never |
| slow | 70% | at least 2 hours apart, even after work |
| steady | 70% | every 30 minutes |

**Dropped connections:** on a floor with a nudging pace (and while its budget says go), the timer tells any agent left on "error" (for example "API Error: Connection lost") to carry on, after a minute, up to 3 times in a row. It does not wait for the pace nudge.
| fast | 95% | every 5 minutes |

The week is limited apart from the pace, the same for every floor: `week` in `budget.json` has `max` (the ceiling) and
`head_start` (points ahead of an even pace), worked out as the 5-hour one is: the share of the window gone × `max` +
`head_start`. `"ignore": true` disregards the weekly limit (it is still reported). The Settings page's **Ignore until reset** stores the weekly reset's time instead of `true`: the limit is ignored until then and the setting clears itself. The hourly limit keeps applying. Pace, `weight`, `max`, `head_start` and the ignore can all be changed on the Settings page (`factory/settings.py`), which refuses out-of-range values and notes each change, old and new, in History. The default is 95%, 10 points, not
ignored.

The 5-hour figure is also spread evenly over its window (`five_hour_head_start`, 10 points ahead), so there is work
left for the end of it. This gates only the start of new developer tasks and timer nudges. Every 5-hour figure `budget.py`
prints carries the weekly one and what the week's pace allows by now, and managers report both.

A fix for red CI does not wait: the manager sends it as `TASK CI <path>` (`budget.py <floor> --ci`). It skips the 5-hour
spreading, the week's pace and the floor's share. The 5-hour and weekly ceilings still apply, and a floor that is off
stays off. The guard takes the manager's word that the task is a CI fix.

The percentages are of your Claude plan's own limits, which your own use also counts against. An unanswered nudge is
repeated half as often each time. Each floor also has a `weight`, which splits the day's tokens once the 5-hour budget
is half used. Work already started finishes. A floor entry may carry `"then": {"pace": "fast", "at": <epoch seconds>}` to change
pace later. An agent left on an error (usage limit, lost connection) counts as idle, so the floor is nudged
again. A floor with only its manager running is nudged too. The timer starts with a floor; stop it with `hc kill factory-timer`.

**What the nudge says:** `NEXT: start <id> <title>; then <id>, <id>` names the floor's top 3 tickets by `priority`, then `order`,
whose status is `ready` or `doing` (`board.json` `startable`; `review` and `check` wait on others and are left out). With none, a bare `NEXT`
goes only where the board cannot be read.

**Near the weekly refresh (FA-027):** in the last 24 hours of the week window, with the week under its ceiling (`week.max`), the
`NEXT` nudge adds that budget will lapse and the floor should take more work. Nothing changes at or over the ceiling, and no ceiling
moves.

**Nothing startable, no nudge:** when the board reads a floor's tickets and none can be started, the manager is not sent `NEXT`;
the floor is treated as stalled, once, and its BA is told to refine `refine` or `idea` tickets first, else propose the next work,
else report idle that nothing is left. A floor still quiet a full `nudge_minutes` later with the board unchanged gets one panel
history note with the reason (no startable ticket, startable but not started, held by budget or limit); working again clears it.

**Smaller start:** floor agents load no MCP servers. A floor may also list `"plugins_off"` in `floors.json`.

**Failing builds first:** a floor with a failing build or pull request is told `CI <what is failing>` instead of `NEXT`,
before the other floors, the heaviest `weight` first. When the 5-hour limit resets, the waits after unanswered nudges are
dropped, so this is the first thing to run. Floors on `manual` or `off` are not nudged.

**Fair share:** once the 5-hour budget is half used, a floor that has had more than its weighted share of today's tokens
(plus 10 points) waits. Floors whose tickets were read and have none ready are left out of the split: no work, no claim.

**Treasurer:** every five minutes `factory/treasurer.py` (a script, no tokens) shares the budget out to the floors that
worked in the last half hour: idle floors lend their token share and unused Opus allowance, no floor gets more than
double its own Opus limit, and the total never exceeds the limits added up. The plan-wide percentages don't move.

**Floors on another machine:** their spend counts like a local floor's. `remote.py` copies the node's `tokens.json` when it has one;
otherwise it counts today's tokens here from the node's Claude session logs (read with `hc exec`), so the node needs nothing
extra. Logs that cannot be read show "spend unknown: <reason>" on the floor, never zero.

**Worst agents today (FA-176):** `tokens.py` also writes an `agents` list into `state/tokens.json`, one row per floor and
agent (the role in its `factory-<role>` worktree), worst first by cached tokens. The panel shows it under Tokens today on
the Usage screen; `herdr-app do "factory.usage-agents"` opens that screen and returns the same rows. Columns: *turns*
(replies today); *context max/mean* (input + cache read + cache creation of a reply: what the model had loaded);
*cached* (cache reads); *fresh* (input + output); *cached per fresh*. Cache reads grow with context times turns, so a high
ratio with a large context and many turns is the agent to fix (see FA-011, FA-178). A floor on another node reports its
agents through the copied `tokens.json` like its totals; a node without `tokens.py` shows none. Report only: nothing changes.

**Startup weight (FA-178):** `python3 factory/startup_weight.py <floor>` (no model) lists, per role, the bytes and rough tokens
(characters / 4, an estimate) of what it loads at start: the floor rules, the role sheet, `CLAUDE.md`, the floor's handover file
and any file the sheet says to read first, heaviest first with each file's share; a missing file is listed as absent. `tokens.py`
also writes `state/startup.json`, and the worst-agents rows on the Usage screen end with "starts with ~N". Report only: trimming a
role sheet is a follow-up. Try it: `herdr-app do usage-agents`.

**Token audit:** `python3 factory/audit.py` (a script, no tokens; `--days 7`) writes `factory/state/audit/<date>.md`:
spend by floor, agent, model and what started the work, the change since the last report, and what is worth acting on.
The timer runs it weekly. For a retrospective, ask the building manager to read the latest report and propose changes;
nothing is changed by the report itself.

**Models:** each role's model and effort are in `factory/models.json` (support on Haiku, the rest on Sonnet at medium effort or lower, security high). A role
may set a `window`, the context size at which it compacts (300k for QA and security). The
ticket's `model:` is advice, never a gate: Haiku tickets may go to a Haiku helper, and an Opus ticket gets an Opus
plan only where design or security choices are still open. Wide searches and long logs go to Haiku helpers. Developers and infra get a fresh context before each new
task, the tester, designer, writer, security and researcher before each new check, and a manager before each `NEXT`.
A check for a checker that is still busy is kept and delivered, on a fresh context, when it is free. An agent idle for
over an hour is also cleared before your answer or message reaches it. The building manager clears itself ten quiet
minutes after finishing a request (`factory/fresh.py building-manager --when-idle`); say something and the ten minutes start again.

**Opus:** a manager uses an Opus reviewer when `factory/review_model.py` says so: 400 lines or
15 files of code, or 20 lines in sensitive files (login, personal data, migrations, security, CI, deployment); tests,
docs and generated files don't count. Each floor may use `opus_daily_tokens` (200,000, in `budget.json`; a floor may
set its own) a day; after that the guard refuses Opus reviewers. The check is made as a reviewer starts, so one
review can overshoot.

**Opus near the 5-hour limit:** from 75% used (`opus_five_hour_max` in `budget.json`) no Opus job starts, so it isn't cut off
part way. The guard parks it, the timer sends it back as `PARKED:` once the window resets, and the agent carries on with
other work. One already running is not stopped.

**Stalled floors:** when two nudges start no work, the manager sends one phone notification of the open questions, the
analyst gathers up to six questions for the next epic, and if no other floor can work, the first floor in `backups`
(`budget.json`) that is off is turned on at the same pace. Floors stay on until you turn them off. Nothing is turned on
while the Mac is overloaded.
A manager with no ticket to hand out doesn't wait for a stall: it sends the BA the next epic to grill.

## A full week stops everything

At the weekly ceiling (`week.max`, default 99%, unless the weekly limit is ignored) `budget.week_full` is true
(`python3 factory/budget.py week-full` exits 0). Then nothing is exempt:
- Every message is held, to any agent (building-manager and building-care too; `FIX`, `HUMAN DIRECTION` and `TASK CI`
  too: they stay exempt only from the 5-hour hold). Panel messages are held even with `queue_panel` on. They are
  delivered once, in send order, after the weekly reset. **Send now** (`desk.py release <floor>/<name>`) still sends one on purpose.
- The timer wakes, nudges, restarts and starts nothing; it only waits for the reset in `limits.json`.
- Running agents finish their step; nothing is killed. The panel shows a banner "Week full" with the reset time and the count held.

## Offline mode
Settings → Network → **Go offline** (`herdr-app do "factory.settings-set offline on"`, `offline: true` in `factory/my/budget.json`). It holds everything as a full week does (BL-166): no nudges, wakes or starts, every message queued. **Back online** (`offline off`) and work resumes on the next timer minute. A turn already running cannot be paused from outside; it finishes or fails on its own and nothing is killed. While offline, the row says **Safe to disconnect** once every agent is quiet, or lists who is still working (**Check again** re-reads; `factory/offline.py` prints the list). A weekly-limit ignore does not lift it.
