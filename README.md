# Software factory

An office block in the Herdr app: one floor per project, with Claude Code agents at the desks.
For Herdr; not affiliated with it.

![The building, one floor's desks and the inbox](screenshots/office.jpg)

| The building manager's office | Answering a question |
|---|---|
| ![](screenshots/building-manager.jpg) | ![](screenshots/question.jpg) |

Sample data, shown by `"demo": true` in the layout's props.

## Needs
Herdr.app and `hc` (herdr-core, not the Homebrew `herdr`), Claude Code, git.

## First-time setup
```sh
factory/setup.sh              # your settings in factory/my/, and the files that need this folder's path
mkdir -p ~/.config/herdr-app/mods ~/.config/herdr-app/layouts
ln -s "$PWD/factory/mods/factory" ~/.config/herdr-app/mods/factory
ln -s "$PWD/factory/layouts/factory.json" ~/.config/herdr-app/layouts/factory.json
herdr-app do layout.switch --name factory
```
`ctrl-shift-l` cycles back to other layouts.

**What is yours:** floors and budget are in `factory/my/` (copied from `factory/examples/`, never committed).
`claude-hooks.json`, `front-desk-hooks.json` and `layouts/factory.json` are written by `setup.sh` from the examples:
change the example, then run it again. Roles write `__REPO__` for this folder; it is filled in when an agent starts.

## Your profile
**Your profile** (top of the panel) starts a short interview and shows it over the panel: what you know, your tech
stack, what you want to learn and avoid, how much you want explained, and your ways of working (commits, branching,
standards, tests, diagrams, docs). It asks one thing at a time. Away from the Mac,
the same chat is `interviewer` in the Claude app. Press it again to open it, or to update the profile later.
The result is `factory/my/profile.md`: yours to edit, never committed. The BA, researcher and manager are given it
when they next start, to fit their suggestions to you, and are told never to copy or send it. The interviewer has no
shell, and writes nothing but the profile without asking.

## Using the office
The panel is the whole window: building on the left, the selected floor in the middle, inbox on the right.
- **Building:** a window per role, showing state by colour and shape. Click a storey or its sign.
- **Space:** `‹` shrinks the building to a list of floors (`›` brings it back); `✕` closes the floor panel, and
  clicking any floor reopens it. To start that way, add `"slim": true` or `"closed": true` to the layout's props.
- **Tokens today:** per floor, input plus output of that floor's factory agents; cache reads are totalled apart.
- **Floor:** only desks with an agent are labelled. Click a desk or bubble to open that agent's terminal over the panel (✕ closes it; the agent keeps
  running). "Keep" turns it into a tab, and closing that tab ends the agent.
- **Needs you:** permission prompts first, then questions agents reported, ranked as the front desk asks them (switched-on floors, then most critical). **Needs support:** agents that reported blocked. The front desk's open question box is not listed: its questions are already there.
- **Your to-do:** what only you can do (log in, open a PR). Agents add items with `report.py --todo "what | why | numbered steps | done when"`
  (files they name are written in full and must exist; sending one again rewords it);
  **Later** on a question (or "Later (my to-do)" in the Claude app) parks it there with steps and a "done when", and a question that is plainly a
  task ("Set up …", "Open a PR …", "Done / Not yet") is sent back to be written up as one. Questions have **Copy** and **Copy link** too. Nothing listed is asked again.
  Click an item to read it, **Done** tells whoever left it, **Message** writes to them and keeps it listed, **Copy** and **Copy link** put its text or first link on the clipboard, and **Open file** opens a text file or picture it names.
- **Inbox:** pick a floor, type, press Enter. Saved to `factory/inbox/<floor>/`; a running manager is told. It passes
  ideas to the analyst, who drafts a ticket beside them, and acts on directions.
- **CI:** a floor turns red when its default branch or an open merge request has a failing pipeline (GitLab through
  `glab`, GitHub through `gh`). Support is told about a broken default branch if the floor is running.
- **Usage:** under the building: how much of your 5-hour and weekly limits is used, and the work rate (percent of
  the 5-hour limit per hour, over the last half hour).
- **Windows** light by agent state (green working, amber `!` needs you, red `✕` blocked, grey-blue idle). Name tags on a
  floor show while you point at a desk.
- **Stuck agents:** one retrying its connection shows under "Needs support".
- **Floors:** "+ Add floor" takes a name and folder, or passes your words to the building manager. A floor's header
  has "Start floor" or "Restart floor"; restarting leaves busy agents alone.
- **Top floor:** the building manager's office, showing whether it is working or needs you.
- **Building** (in the same picker) messages the building manager: set up a floor, or send an idea or improvement.
- **Questions:** clicking one opens the whole question ("Open file" opens a text file or picture in factory/ that it names); tick any of its choices, add your own words, then "Send answer" sends it to whoever asked and closes the question; "Dismiss" closes it and tells the asker no answer is coming.
  Nothing is typed into an agent that is showing a prompt: the question stays open to send again.
  The front desk's box is closed when a question in it is answered somewhere else.

## Tickets and board
Floors keep one markdown file per ticket in `docs/tickets/` (front matter `id`, `title`, `status`) and a
`docs/roadmap.md`, with diagrams as `mermaid` blocks; a project that has its own format keeps it
(`factory/roles/_tickets.md`, given to a floor's BA and manager). It reads in VS Code, Obsidian, GitHub and GitLab
(VS Code may need a Mermaid preview extension).

Every five minutes the timer runs `factory/board.py`, which uses no tokens. The **Tickets** box in the inbox column
shows the floor you are looking at: doing, todo and done, and what is in hand and next. **Open board** opens
`factory/state/board.md`, all floors with links. Tickets are read from the main branch as last fetched; messages you
sent a floor that are still `new` count as todo; the Building floor reads `factory/backlog.md`. A floor that keeps
tickets elsewhere sets `"tickets": "<folder>"` in `my/floors.json`.

To send an agent a message later, add `{"at": "2026-01-31T21:00", "to": "<terminal>", "message": "…"}` to the list in
`factory/my/schedule.json` (or ask the building manager). The timer sends it once, so the Mac must be awake.

## How agents report
**History:** every floor manager report is kept whole, with its time, in `factory/state/<floor>/history/<day>.md`;
the building manager adds a summary of each finished request with `history.py add building manager done "..."` before it
clears itself. The "History" button (floor header) opens it full screen: newest first, grouped by day, a floor switch
and a search box. At the times in `my/digest.json` (default 18:00) the timer has the building manager send one push notification with what was reported since the last one
(`{"at": ["06:00", "16:00"]}`; `"off"` stops it; only sent when there is news).

Agents keep chat output to a minimum and end each task with `factory/report.py`
(state, result, questions, findings), which writes straight to the panel. The manager is woken only to review
finished work, to unblock someone, or to read an agent that stopped without reporting.
A message for an agent that is showing a prompt is kept and sent once the prompt has gone, so it never answers it.
An agent rewords or combines its listed questions with `report.py --drop "<words>"` and asks again.

**Floor check:** every half hour `factory/health.py` (a script, no tokens) closes questions asking to merge a request
that is already merged or closed, and looks for missing roles or agents, the same thing asked twice, questions over two
days old, failing builds and switched-off floors with questions. The building manager is told only of something new.

## Running agents
```sh
factory/start-floor.sh <id>         # manager, analyst, dev, tester, UX, writer, support, infra, researcher, security, all idle
factory/start-floor.sh <id> --work  # any floor with a git path; ...and the manager picks a ticket straight away
factory/start-building-manager.sh   # looks after the building, this README and factory/ideas.md
factory/restart-floor.sh <id>       # pick up new instructions; busy agents are left (--force)
hc ls --table                       # what is running
hc attach <floor>-manager           # watch or talk; ctrl+\\ to leave
hc kill <floor>-dev                 # stop one
```
Each agent gets a git worktree in the project's `.claude/worktrees/`, started from `origin/main`.
Changes to roles or hooks apply when an agent is next started.

**Permissions:** agents start in auto mode, so Claude Code approves most actions itself. Any prompt it still
raises shows under "Needs you".

**Safety:** only the floor manager may push work branches and open merge requests. It may merge one
once its pipeline is green and it has passed code review, plus UI review if it changes the UI. No agent runs a deploy:
production needs your approval, except where `floors.json` lets a tested merge deploy (see below). `factory/guard.py` refuses the commands that break this (and merging without a green
pipeline). It reads command text, so it is a guard rail, not a sandbox: protect `main` on the server too. The reviews
themselves are not checked by anything. After a `cd`, a merge must name its repository (`-R <group/project>`).

Agents push nothing unless their floor has `"push": true` (or `"branches"`). Only you answer questions and allow
commands, and agents may write only their inbox and state folders inside the factory, not its rules or records. If the
guard itself fails, the command is refused. The building manager runs without this guard, since it does the pushing
and pull requests you ask for.

**One-time permissions:** a floor manager can ask to run one blocked command (`factory/permit.py ask`). It appears as
a question showing the whole command and the reason, with **Allow once** and **No**. Only exactly "Allow once" allows
it, from the panel or from your own tap in the Claude app (read by a hook from the question box, not from what the
front desk says). The manager may then run that exact command once, within 24 hours; `factory/state/permits.log` keeps
every request, decision and use. Anything blocked can be asked for, deploys and deletions included, so read it before
you allow it. Auto mode may still refuse the command, and the permission is spent either way. Like the rest of the
guard, this stops mistakes and shortcuts, not a determined script.

**Pace and budget:** each floor has a pace, changed with the "Pace" button in its header or in `factory/my/budget.json`:

| Pace | New dev work stops at, of the 5-hour limit | `factory/timer.py` nudges an idle manager |
|---|---|---|
| off | always | never |
| manual | 70% | never |
| slow | 70% | at least 2 hours apart, even after work |
| steady | 70% | every 30 minutes |
| fast | 95% | every 5 minutes |

The week is limited apart from the pace, the same for every floor: `week` in `budget.json` has `max` (the ceiling) and
`head_start` (points ahead of an even pace; 100 turns the spreading off). The example sets 95% and 100.

The 5-hour figure is also spread evenly over its window (`five_hour_head_start`, 10 points ahead), so there is work
left for the end of it. This gates only the start of new developer tasks and timer nudges.

The percentages are of your Claude plan's own limits, which your own use also counts against. An unanswered nudge is
repeated half as often each time. Each floor also has a `weight`, which splits the day's tokens once the 5-hour budget
is half used. Work already started finishes. A floor entry may carry `"then": {"pace": "fast", "at": <epoch seconds>}` to change
pace later. An agent left on an error (usage limit, lost connection) counts as idle, so the floor is nudged
again. A floor with only its manager running is nudged too. The timer starts with a floor; stop it with `hc kill factory-timer`.

**Nothing ready, no nudge:** when the board reads a floor's tickets and none can be worked on (all are ideas, blocked
or waiting for you), the manager is not sent `NEXT`; the floor is treated as stalled, once.

**Smaller start:** floor agents load no MCP servers. A floor may also list `"plugins_off"` in `floors.json`.

**Failing builds first:** a floor with a failing build or pull request is told `CI <what is failing>` instead of `NEXT`,
before the other floors, the heaviest `weight` first. When the 5-hour limit resets, the waits after unanswered nudges are
dropped, so this is the first thing to run. Floors on `manual` or `off` are not nudged.

**Treasurer:** every five minutes `factory/treasurer.py` (a script, no tokens) shares the budget out to the floors that
worked in the last half hour: idle floors lend their token share and unused Opus allowance, no floor gets more than
double its own Opus limit, and the total never exceeds the limits added up. The plan-wide percentages don't move.

**Token audit:** `python3 factory/audit.py` (a script, no tokens; `--days 7`) writes `factory/state/audit/<date>.md`:
spend by floor, agent, model and what started the work, the change since the last report, and what is worth acting on.
The timer runs it weekly. For a retrospective, ask the building manager to read the latest report and propose changes;
nothing is changed by the report itself.

**Rewriting branches:** with `"force_push": true` the manager may `git push --force-with-lease` a work branch to fix
commit messages: never `main`, never plain `--force`.

**Floors without push** (`"push"` unset or `false`, the default): agents commit locally and ask before anything is
pushed or posted. With `"push": "branches"` the manager may push branches, pull request branches included, to fix CI:
never main or master, forced or deleting. Pull requests, comments and merges stay yours.

**Local floors** (`"local": true`) have no remote. Branches stay on this Mac and you merge them. A `brief` is a private
file the floor reads but must not copy into its repository.

**Limiting a floor's work:** a floor's `focus` in `floors.json` is added to its agents' instructions when they start,
for example "pipeline fixes only".

**The factory's own floor.** A floor with `"under_building": true` works on this repository. The panel always draws
it directly below Building, and its agents are told that the building manager gives them their work, they change only
their own worktree, they never reload or restart the live building, and guard or permission changes need your OK.
These are instructions to the agents: the guard does not enforce them.

**Meetings.** Work is handed over by default. A floor manager may call a short meeting to refine a ticket, review a
design or crack a stubborn failure: one shared file in `factory/state/<floor>/meetings/`, one turn each from two or
three agents, and the manager decides. Not for building or reviewing.

**Floors with several repositories** give each agent a folder holding a worktree of each.

**Who merges:** only a floor with `"merge": true` in `floors.json`. Elsewhere, on a floor with `push`, agents push
branches and open merge requests and you merge. New floors start with neither: set `push` and `merge` to allow them.
Before you do, check what merging to `main` deploys. A repository listed in a floor's `merge_repos` is one more
exception, meant for what is not deployed: the manager merges there after review, with `-R`; no pipeline is needed, but
one that exists must pass.

**Merging what deploys** (`merge_tested`, a list of repositories). **This lets agents release to production without
you.** The manager merges there once the pipeline is green, it has reviewed the change, and the tester has run it and
signed off the commit they tested (`factory/signoff.py <group/project> <number> <commit>`; refused if the branch has
moved on). The manager may also retry a failed job on such a merge request, never on `main` or a tag. Set the floor's
`"warning"` text so the panel shows it, and remove both before the project has users.

**Caretaker:** `factory/start-caretaker.sh` adds a second agent on the top floor for this Mac. The timer measures disk
(what macOS can make available, as System Settings shows, not just the empty space) and load every ten minutes (shown
under the building) and tells the caretaker when the disk is 90% full or the load is
over twice the cores, or the Go build cache passes 15 GB (Go only drops entries unused for five days). At 90% disk it runs `factory/clean.sh --yes`, which removes only rebuildable caches (CI runners, Docker build, Go build); no agent may delete
anything else in Docker. Run the script without `--yes` to see what it would remove.

**Team:** `floors.json` may list a floor's `roles`; by default it gets all of them. Idle agents use no tokens.

**Merges:** the manager hands each merge or pull request (`glab`, or `gh` for GitHub) to `factory/watch.py`, which tells it when the pipeline ends, and
adds a note and a Mac notification when it merges.

**Models:** each role's model and effort are in `factory/models.json` (support on Haiku, the rest on Sonnet at medium effort or lower, security high). A role
may set a `window`, the context size at which it compacts (300k for QA and security). The
ticket's `model:` is advice, never a gate: Haiku tickets may go to a Haiku helper, and an Opus ticket gets an Opus
plan only where design or security choices are still open. Wide searches and long logs go to Haiku helpers. Developers and infra get a fresh context before each new
task, the tester, designer, writer, security and researcher before each new check, and a manager before each `NEXT`.
A check for a checker that is still busy is kept and delivered, on a fresh context, when it is free. An agent idle for
over an hour is also cleared before your answer or message reaches it. The building manager clears itself ten quiet
minutes after finishing a request (`factory/fresh.py building-manager --when-idle`); say something and it keeps its context.

**Opus:** a manager uses an Opus reviewer when `factory/review_model.py` says so: 400 lines or
15 files of code, or 20 lines in sensitive files (login, personal data, migrations, security, CI, deployment); tests,
docs and generated files don't count. Each floor may use `opus_daily_tokens` (200,000, in `budget.json`; a floor may
set its own) a day; after that the guard refuses Opus reviewers. The check is made as a reviewer starts, so one
review can overshoot.

Needs Claude Code 2.1.228 or later for Remote Control.

**The building manager's chat** compacts at 150k tokens (`start-building-manager.sh`), because every step re-reads the
whole chat.

**Questions on your phone:** `factory/start-front-desk.sh` starts `front-desk`, a chat in the Claude app that asks the
running floors' open questions in the question box, four at a time, each starting with its floor's name, and passes
your answers back as the panel does. Switched-on floors come first, then security, production and failing builds, then
merges and blocks; planning questions last.
The desk also sits in the building manager's office on the panel; ⚠ there means a box is open.
Questions you skip stay on the panel only. If the box is dismissed, it asks again within five minutes. The managers
don't ask this way: the messages they receive end with Enter, which could answer a box. To save tokens it runs on Haiku
with only the shell and the question box: no plugins, connectors or your own settings.

**Stalled floors:** when two nudges start no work, the manager sends one phone notification of the open questions, the
analyst gathers up to six questions for the next epic, and if no other floor can work, the first floor in `backups`
(`budget.json`) that is off is turned on at the same pace. Floors stay on until you turn them off. Nothing is turned on
while the Mac is overloaded.

The Claude app shows the agents' chats. A Herdr mobile app can connect over SSH instead: the Mac needs Remote Login on
(System Settings, General, Sharing) and the phone's public key in `~/.ssh/authorized_keys`.

**From your phone or browser:** manager sessions start with Remote Control and appear in the Claude app (Code)
under their agent name. The Mac must be awake: closing the lid puts it to sleep.

## Files
| Path | What it is |
|---|---|
| `factory/setup.sh`, `examples/` | First-time setup and the files it starts from |
| `factory/start-interview.sh`, `my/profile.md` | The interview, and what it writes |
| `factory/board.py`, `my/schedule.json` | The ticket board, and messages set for later |
| `factory/add_floor.py`, `restart-floor.sh`, `ci.py` | Add a floor, restart one, and check builds |
| `factory/my/floors.json` | The floors. Add an entry with a `path` to a git repository, or ask the building manager |
| `factory/guard.py`, `budget.py`, `my/budget.json`, `limits.py`, `watch.py`, `timer.py` | Safety rules, budget, merge watching and the timer |
| `factory/signoff.py` | The tester's sign-off for `merge_tested` |
| `factory/audit.py` | Where the tokens went, as a weekly report |
| `factory/permit.py`, `front-desk-hooks.json` | One-time permissions, and what stops the front desk answering them for you |
| `factory/check.sh`, `factory/test_rules.py` | The checks to run after a change. Rules for working here are in `CLAUDE.md`. `.github/workflows/check.yml` runs them on every pull request and on `main` (with `CHECK_NO_PANEL=1`: the panel check needs the Herdr app, so run the full `check.sh` on your Mac too) |
| `factory/roles/` | Instructions for each role |
| `factory/report.py` | How agents report to the panel |
| `factory/history.py`, `my/digest.json` | The managers' history (`state/<floor>/history/<day>.md`), and the evening digest time |
| `factory/tokens.py` | Counts today's tokens from Claude Code's session logs into `state/tokens.json` (not committed) |
| `factory/claude-hooks.json`, `factory/on-stop.sh` | Hooks: fallback status, and passing unreported stops to the manager |
| `factory/state/<floor>/` | `questions.md` and `notes.md` shown on the panel |
| `factory/mods/factory/` | The panel. `"demo": true` in the layout's props shows sample data |
| `factory/backlog.md`, `factory/handover.md` | What is left of the original ask, and notes for the building manager |
| `factory/ideas.md` | New ideas not yet in the backlog |
| `private/` | Not committed |

## Not built yet
See [factory/backlog.md](factory/backlog.md).

## Licence
Code: Apache-2.0 (`LICENSE`). Images: CC0 1.0, generated with Google Gemini and ChatGPT (`LICENSE-ART`).
