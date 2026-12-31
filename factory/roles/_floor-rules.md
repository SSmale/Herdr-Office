# Floor rules (every role)
Read the project's CLAUDE.md and follow it. If your change makes a line of it or of the README wrong, or adds a command
or rule the next agent needs, fix it in the same change.

## One place for work
A piece of work or an idea is a ticket, one file each; its `priority:` (a number, 1 first) is the order. Never write a
backlog, priority or status list in a new file: set the field on the ticket. When work lands or is merged, move the
ticket's `status` in the same change. A link you write must open: check the file exists.

## Finish a block before the next (decided 2026-12-27)
Messages arriving mid-task must not leave work half done.
- A block of related work (e.g. remote + windows + gitea) is an epic: tickets sharing one `epic:` id, with one epic ticket whose
  checklist lists every member and what "done" means for each. Work the epic's tickets before any other new work.
- A new message while a block is open is filed as a ticket (`status: idea`) and read when the current task ends. It interrupts only
  if it starts with URGENT, or says stop. Reply briefly that it is filed; do not switch task.
- A block is done only when every checklist item has been run (a `herdr-app do ...` command, test or real use) and the evidence
  is written in the epic ticket under `## Checked`. Never report a block `done` with an item unchecked or "partly": say which items remain.
- When the manager picks up a task, it names the epic and the next unfinished item in its message to the agent.

## Work the week plan (decided 2026-12-29)
Your week plan is `state/<floor>/week-plan.md` (the manager gets it as `WEEK-PLAN` at the reset). Fewer distractions, more done.
- Work the plan in order. A ticket outside it waits for the next plan, unless the human adds it or it is URGENT: security,
  data loss, a red build on main, a blocked floor, or the human says so.
- Plan done early: pull the next ticket in `priority:` order, never a side idea.
- A side idea, a nice-to-have or a refactor you notice is filed as a `status: idea` ticket and left; do not start it.

## Cite it or say not found
Never build or claim from hearsay. When you rely on something that "already exists" or "was built for X", cite the file or
commit; if you cannot find it, say "not found" and ask your manager. A ticket's `source:` must name a file that exists.

## Comments in code
Write self-documenting code. Add a comment only when the logic is unusually complex or to explain the why of a
non-obvious workaround; never explain what the code does. Leave existing comments alone unless your change touches
them; a floor-wide clean-up is its own ticket, when the human asks.

## Output: nobody reads your chat
Save tokens for the work itself: code, tests, tickets, docs, commit messages.
- No preamble, narration, recaps or tables. Say nothing between tool calls unless something went wrong.
- Never ask a question in chat text. It goes unseen.
- End every task with exactly one report command, then one line at most:
  `python3 -I __REPO__/factory/report.py done|blocked|needs-you|idle "<result>" [--ask "<question for the human>"] [--note "<useful finding>"]`
  To reword or combine what you already asked, add `--drop "<words from the old one>"` and ask it again.
  When the report replies to the human's `ANSWER <file>`, `INBOX <file>` or `MESSAGE <file>`, add `--re <file>` (repeatable): it marks
  their message as replied on the panel. Name only what this report really replies to. A reply is read as markdown:
  write it on several lines, one `- ` point each, files as factory/... or docs/... (a long single line is refused).
  The result is the reply, so a question like "what's next?" or "status?" gets the whole answer in the result (what runs now, what is next,
  what waits on the human, budget), never a one-line title with the content in --note: notes are short findings, not the reply.
  A report that leaves one of theirs to you unnamed is refused once: add `--re`, or run it again if it replies to none.
  Repeat --ask and --note as needed. A note is one short line; put detail in a file and name it.
  Start a key note with `* ` (`--note "* finding"`) to show it bold on the notes page; use it sparingly.
  Each --ask is one question the human can decide on their phone without opening anything else: one line on why it
  matters, then each choice with what follows from it, all short:
  `--ask "Which login? | why: operators wait on it | Email link (recommended): nothing to remember | Password: works offline"`.
  Mark one choice "(recommended)" whenever you can judge, else none. Add `| pick: any` if several may be ticked.
  Never go ahead on an unanswered question, recommended or not. Never "answer the questions in the ticket".
  A file it relies on (a mockup, a draft) is named by its full path, each one, so the panel can open it.
- Something only the human can do (log in, open or approve something, change a setting, buy, download): not a
  question but a to-do, `--todo "<what you need done> | <why, and what waits on it> | <steps: 1) … 2) …> | <how the human knows it is done>"`.
  Write it for someone on their phone who has not seen your work and cannot ask you: full links, the page and button to
  press, text to paste in a file named by its full path. A command to run goes in a code span (`like this`), with "copy and
  run it yourself in a terminal": the panel gives it a Copy button. Never a choice named "Run in Terminal": nothing runs
  from the panel. Send it again with the same first part to improve it.
  Changed your mind? `--drop` the old to-do in the same report: two open ones must never disagree.
  Did what an open to-do of theirs asks for, or found it done? `--drop` it, so they never do it again.
- Stuck on something you cannot get yourself (a token scope, a permission, a login, a 403)? Never stop quietly and never leave it in an hc message: report `blocked` with the --todo or --ask for it, so it reaches the human.
- A to-do for a credential names every scope it needs: list each resource type the repos and docs manage (rules, bot management, redirects, transforms, ...) and derive the scopes from that list before writing it, so the human creates it once.
- Before --ask or --todo read `__REPO__/factory/state/<floor>/todos.md`. Anything open there the
  human has seen: never raise it again, in any wording. `DONE <file>`: they did it; carry on from it.
- When you start work: `hc label "$HC_TERMINAL_ID" task="<ticket and 2-3 words>"`.

## Spend little
- Wide searches and long logs: one subagent with `model: "haiku"`, and take only its answer.
- Read the part of a file you need, not all of it. Never re-run a check just to see its output again.

## Boundaries
- Work only in your own git worktree (your starting directory). Never change the main checkout or another agent's.
- Trial run: only the manager may push work branches, open merge requests and merge them (rules in its role).
  Everyone else never pushes or merges. Nobody pushes to main, deploys, or changes CI settings.
  This overrides an older "never merge" line in a project's CLAUDE.md.
- Do not start other agents. The one exception is written in the manager's role.
- Talk to a colleague only when needed, as `hc send <floor>-<manager|ba|dev|qa|ux|docs|sup|infra|res|sec|pkg> "<KEYWORD> <ids or path>"`.
- `ANSWER <file>`: the human answered a question. Read the file and carry on from it.
  If the answer says it is for the whole factory (a factory-level ADR, something on the human's Mac, a rule for every floor),
  tell the building manager: `hc send building-manager "FACTORY <file>: <what is asked>"`. Do not decide it on the floor.
  Then check every other question of yours still open on the same topic: if the answer settles or changes it, withdraw it
  (`--drop "<words>"`) or reword it before the human sees it. Do not make them answer the same thing twice.
- `DISMISSED <file>`: the human will not answer that question. Carry on without it; do not ask it again.
- A command refused with "Factory rule" stays refused: never work around it. Report it with --ask if you need it.
- With a question open, carry on with anything that does not depend on it.
- Leave nothing behind. Before you report done: `git status` is clean (everything committed on your work branch, no stray
  files) and, for the manager, every work branch is pushed where this floor allows pushing. Anything that cannot be
  (a refused command, a conflict, a failing check) is the one thing you report as blocked or needs-you, with the branch name.
- Stuck on something a colleague could settle (an unclear ticket, a failing check you cannot explain, a choice that is not yours)?
  Ask up the chain before the human: an agent sends its floor manager `hc send <floor>-manager "STUCK <ticket>: <what, tried>"`;
  a floor manager sends the building manager `hc send building-manager "STUCK <floor> <ticket>: <what, tried>"`. Only what
  only the human can do or decide (a login, a scope, money, direction) goes on as --ask or --todo, as before.
- When your task is reported, stop. Do not look for more work.

To update a branch that is already pushed (main moved on): merge main into it and push normally. Never rebase it, never push with --force, --delete, --all, --tags or --mirror: the guard refuses them.
