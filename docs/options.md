# What you can pick next

One section per letter in the [roadmap](roadmap.md). Nothing here is refined except where a ticket is linked.
"UX 2" to "UX 11" are the findings of the panel audit; #numbers are rows in the
[tickets](tickets/). Sizes: S under an hour, M half a day, L more.

## A. Reply where you read a message (small)
- [UX-008](tickets/UX-008.md), ticket ready: reply from the message dialog. M

## B. Not slip up or miss that a floor is waiting (small)
All four already built: [UX-015](tickets/UX-015.md), [UX-016](tickets/UX-016.md), [UX-017](tickets/UX-017.md), [UX-018](tickets/UX-018.md). Nothing left to pick here.
The audit's own suggestion for what to do first.
- UX 2: Dismiss and Done take one click with no way back; ask for a second press. S
- UX 3: a floor's sign shows one state, so "blocked" hides "for you"; show both, with a total in the header. S Decided 2026-12-12: "for you" first, the rest after (e.g. "2 for you · 1 blocked"); no colour-only marker.
- UX 4: a desk's NEEDS YOU bubble opens the terminal; open the question instead. S
- The answer box's Cancel button keeps what you typed; call it Close. S

## C. Clear all your questions in one sitting (big)
- UX 5: "1 of 3", Skip, Later, Terminal and Copy inside the answer box. M
- UX 9: close with Escape, tick choices with number keys (first check the panel toolkit can). M
- Answer an agent's permission prompt from the panel.

## D. See what needs you without scrolling past clutter (big)
- UX 6: the side column is narrow, with small text and five buttons on each question. S-M, after UX 5
- UX 8: NEEDS SUPPORT sits below messages and to-do, and shows when empty. S
- UX 11: ticket, note and token boxes mostly cannot be clicked or folded. S
- One line per message, collapsible like to-do.
- Move tickets, manager notes and tokens out of the inbox, to the floor view or a "Floor" tab.
- Replace the floor buttons above the message box with one "To: floor" picker.
- Do not list your answers as messages unless the reply says something new.
- Drop a message that has had no reply after a day.
- Triage columns: Needs you, To review, In flight.

## E. Not lose or miss things (big)
- Keep typed drafts across a panel restart. Already built (UX-057 and `saveDrafts`).
- Sounds or phone push when a reply arrives.
- UX 10: show how old each question, to-do and message is. M ([UX-104](tickets/UX-104.md); messages by UX-049)
- UX 7: errors in red that stay; success notes that clear by themselves. S ([UX-105](tickets/UX-105.md))
- Attach a longer file of detail to a question.

## F. Watch and steer agents from the panel (more than one increment)
- The Board button opens the board inside Herdr, not in a text editor. S
- Manager notes full screen, with key lines highlighted (#25).
- Check that a message sent to an agent arrived, and say so if unsure.

## G. Stretch the usage limit further (big)
- One floor at a time spends the 5-hour window (#60).
- Roles start only when needed (#61).
- Hold messages when the limit is high (#26).

## H. Hand the factory to someone new (small)
- Retake the README screenshots; best after B to D change the panel. S
- A new project's brief written by interview (#30).

## I. Enjoy the office (more than one increment)
- Office life and seasonal themes (#27).
- A meeting room where you can watch a problem being talked through (#33).

## J. The herdr-world suggestions (more than one increment)
From https://github.com/IvoryHeart/herdr-world (MIT). The first ones are also listed under F, C or D above.
- **Chat view**: picked, now UX-009 to UX-011 in the [roadmap](roadmap.md).
- **Send receipts** (F): after a send, check the agent's transcript and mark it arrived, unsure or misdelivered.
  Never resend by itself.
- **Permission prompts** (C): answer them from the panel. Recognised menus only, whole request shown, answer tied to
  that exact prompt and refused if stale.
- **Triage columns** (D): Needs you, To review, In flight.
- A "Next needing you" button that steps through waiting agents.
- A "To review" list of the last 12 hours' finished work, each marked reviewed, with follow-up in chat.
- Attach screenshots or files to an answer.
- A focus timer that holds alerts and then recaps, and a "what happened since you left" summary.
- Mark a working agent "quiet" when its session has not moved for 10 minutes.
- One search and command box for agents, floors and actions.
- Usage limits with their reset times.
- Pull request cards under the message that announces them.
- Phone access as an installable web app. It needs a login and secure remote access, so weigh the risk first.

## Parked
- Deploys with an approval button, per project: until a project has users (#12).
- Agents on other machines (#16).

## Newspaper and roles (refine or idea)
- [UX-082](tickets/UX-082.md), being refined: floors drop a markdown item in their folder and it shows once as a section in the next edition. M
- [UX-083](tickets/UX-083.md), being refined: the newspaper also shows as an item on the building view. S
- [UX-087](tickets/UX-087.md), idea: Role text and project CLAUDE.md buttons in the panel (split from full role names). S

## K. Where an instance's own files live (decided 2026-12-20: option C, ticket [FA-038](tickets/FA-038.md))
Problem: `factory/my/` (config, floors, budget, profile) must never reach a public repository, yet an instance that backs itself up in a private repository wants it tracked. Today `factory/my/` is one line in the package's `.gitignore`. Result: edits to tracked files save, but a new file is silently untracked until `git add -f` (a trap), and editing `.gitignore` in the instance conflicts with every package pull. `factory/state/` and `factory/inbox/` are runtime files that are never tracked anywhere (the gate fails if `state/` is), so they stay in `.gitignore`; only `my/` is in question. About 20 scripts and 10 docs refer to `factory/my/`.

| Option | Safe for a public-repo user | Convenient with a private backup | Cost and trade-offs |
|---|---|---|---|
| A. Keep the shared `.gitignore` line | yes, in every clone | no: `-f` trap and pull conflicts | none; it is the problem |
| B. `setup.sh` writes `.git/info/exclude` | only in clones where setup ran; a second clone or a manual `mkdir` is unprotected | yes: owner just leaves it out, nothing tracked to conflict | small; the safety is per clone, not per repo |
| C. A self-ignoring folder: setup (and anything that creates `my/`) writes `factory/my/.gitignore` holding `*`; the package's `.gitignore` drops the `my/` line | yes once `my/` exists through the factory's own code; the gate also fails if a `my/` file is tracked while no private marker is set | yes: the owner deletes that one untracked file, then new files show up as ordinary untracked files, no `-f`, and no tracked file of the package changes, so no pull conflict | small: one helper called from `setup.sh`, `check.sh` and the writers; one test; docs |
| D. `my/` as its own nested repo or submodule | yes (parent ignores it) | yes, and the backup is exactly `my/` | two repos to commit, submodule friction, agent worktrees do not contain it; more than the problem needs |
| E. Move `my/` outside the package tree (for example a `HERDR_HOME` folder, default beside the checkout) | the safest: a public repo cannot contain it | yes: back that folder up however you like | largest: about 20 scripts, 10 docs, the panel, every worktree lookup; needs a migration and a symlink for the old path |
| F. Pre-commit or pre-push hook that refuses `factory/my/` paths on a public remote | only where the hook is installed (hooks are not cloned) | no change | a good extra layer on top of any of the above, not a replacement |

**Recommendation: C**, with F's check added to the gate we already run. Why: it fixes both complaints (no `-f`, no conflict) with one small change, needs no new dependency or second repository, and keeps safety in the folder itself so it travels with every clone. E is cleaner in the long run but is a week of path changes for the same day-to-day gain; revisit it only if more of the private files move out. Residual risk of C: someone creates `factory/my/` by hand before ever running the factory; the gate catches it (it already fails on tracked `state/` and on tokens), and the public copy is cut by `export.py`, which already leaves `my/` out.

Migration:
- Public-repo user (nothing tracked): update the package; `setup.sh` (or the first gate run) writes `factory/my/.gitignore`. Nothing else changes. Until then the folder is unprotected, so the same change makes `check.sh` and the writers create it too.
- Private-backup instance (like the building): after the update, delete the untracked `factory/my/.gitignore`; run `git add factory/my` once for new files (already tracked ones are untouched); `.gitignore` no longer has the `my/` line, so a package pull has nothing to conflict on. Keep `factory/state/` and `factory/inbox/` ignored.
- Nothing is moved, so nothing needs a symlink and no agent loses its files. Going to E later would be a separate, ticketed move.

## L. Not tied to one provider (research; tickets FA-039 and FA-040 ready, a port is an idea)
The human has several models and tools from different providers at work and wants the docs not to assume Claude. Nothing in `docs/` or the tickets covers this yet (searched for provider, agnostic, codex, gemini, openai: only the art licence mentions other tools).

**What is Claude-specific today** (read from the code, 2026-12-20):

| Area | Where | What it relies on | Port would take |
|---|---|---|---|
| Starting an agent | `factory/start-floor.sh` and the other `start-*.sh` | the `claude` command and its flags: `--model`, `--effort`, `--permission-mode auto`, `--settings`, `--strict-mcp-config`, `--name` | a launcher per tool; the flags differ or do not exist |
| Safety rules | `factory/claude-hooks.json` (from `examples/`), `guard.py`, `permit.py` | Claude Code hooks: PreToolUse, PostToolUse, UserPromptSubmit, Stop, Notification, statusLine; this is the main safety layer | the biggest part: a tool without such hooks cannot be fenced the same way; unknown for other tools |
| Chat, tokens, audit | `chat.py`, `tokens.py`, `audit.py`, `promptlog.py` | Claude Code's transcript files under `~/.claude/projects/` | a reader per transcript format |
| Budget and pace | `limits.py`, `budget.py` | the plan's usage limits, which Claude Code hands to its status line | another source of limits per provider, or a per-token budget instead |
| Models | `factory/models.json`, role texts | names `sonnet`, `haiku`, `opus`; effort; context window; the roles tell an agent to start a subagent with a given model | a mapping from role to a model name per provider |
| Project instructions | `CLAUDE.md` in every project, named in the role texts | Claude Code reads it on start | some tools read another file name (for example `AGENTS.md`); this is unverified here, check the tool's own docs |
| Front desk | `desk.py`, Remote Control | the Claude app | out of scope for a port at first |
| Not Claude-specific | Herdr, `hc`, the panel, tickets, roadmap, git flow, the role texts' content | | none |

Plain reading: the workflow and documents are neutral; the launch, the hooks, the logs and the limits are not. A real port is large, mostly the safety hooks, and is not ticketed. It is one line in the Future list.

**Work that can be done now (ready):**
- [FA-039](tickets/FA-039.md): docs wording that says "the coding agent" and keeps Claude as the one supported tool, plus a page that lists the table above (what is tool-specific and what a port would take).
- [FA-041](tickets/FA-041.md): the usage numbers are already a seam (two files in `factory/state/`); it documents them as a contract, adds a check and a page on where each part can be changed. This is the first step of a port.
- [FA-040](tickets/FA-040.md): a role-to-model and tool guide, with each claim sourced and unknowns marked.

## M. GitLab as the default forge (idea only, not refined)
Make GitLab the forge the factory talks to by default, instead of GitHub. Only an idea: nothing changes in how the factory works today, and nothing is ticketed or asked about. A draft design (ADR 0003, still Proposed, on the research floor's branch) compares polling `glab api` with the GitLab MCP server, GitLab CI and channels. The human's open question, for when it is picked: can a comment such as "@agent, look at changing X" route to the right agent, so a person does not pick up every comment?

Related idea 2026-12-23: use merge requests as the place agents and humans review and talk, and the forge's issues as the ticket tracker ([FA-065](tickets/FA-065.md), later: not ready, do not work on it). It needs the forge and the ticket home decided first.

## N. Rethink the gazette's layout and content (decided 2026-12-24: layout A with a small paper, see UX-161)
Not refined and nothing asked. Related and already ticketed: [UX-033](tickets/UX-033.md) (digests like a newspaper), [UX-082](tickets/UX-082.md) (floors feed a section), [UX-083](tickets/UX-083.md) (the newspaper on the building view). Fold into them or start a new ticket when the human has decided what it should look like and say.

## O. Remote herdr instances that provide floors (idea only, not refined)
The human's words: a remote instance of herdr should be able to provide floors, and there should be a way to tell a local herdr repo from a remote one, and one remote from another. Parked: nothing asked. Open for when it is picked: how a remote is reached and trusted (a safety and secrets matter, so the human decides), whether its floors show in the same panel, and a label or colour per instance. Related: [options L](#l-not-tied-to-one-provider-research-tickets-fa-039-and-fa-040-ready-a-port-is-an-idea) (one provider is not assumed), the building view [UX-083](tickets/UX-083.md).

## P. Review plans and designs before the dev builds (idea; assessed, not refined)
Seen: a third-party Herdr mod, `herdr-architect` on GitHub (MIT, macOS, small: 13 stars, no releases at 2026-12-21). The agent writes a plan as one Markdown file with D2 diagrams; a Plan tab shows it; the human comments on boxes and answers decisions; one button sends the review back; the plan is revised with the changes marked.
- Fit: the loop is what the factory lacks before a dev starts (the human sees a design only as a finished change). It is also close to what the panel already does for questions and answers.
- Cost against "avoid heavy dependencies": needs Node 20, `d2` and (optionally) `librsvg`, all new to this repository (Python, sh and the panel only). No npm packages, no network. Heavy for what it adds, and it is a second panel mod beside ours.
- Options when picked: (a) try it as-is on one floor, per machine, like the tool check in [UX-101](tickets/UX-101.md) (nothing in the repository); (b) build the small part ourselves: the plan is a Markdown file in the ticket, the panel shows it, comments go back as a message, no diagrams or mermaid only (docs already use mermaid); (c) skip.
- Recommended when picked: (b), or (a) as a trial first. Nothing here is asked now.

## Q. Small panel asks waiting in Future (not refined, nothing asked)
From the human's ideas on 2026-12-21: [UX-093](tickets/UX-093.md) click off a dialog opens what you clicked; [UX-094](tickets/UX-094.md) New and Updated marks on NEEDS YOU and to-dos; [UX-095](tickets/UX-095.md) an Escalate button on a question, to-do or message. They are tickets in `refine`; they join Next only when the human picks an increment that holds them. Cut: UX-095 is the biggest (it reaches the floor and building managers).

## R. A Stop hook against unanswered messages (decided: go, one retry)
From `docs/research/unanswered-and-unflagged.md` option D: [FA-056](tickets/FA-056.md), ready. The human OK'd the hook change (one retry, `stop_hook_active` loop guard) on 2026-12-22. It catches an agent that stops without reporting, which [FA-054](tickets/FA-054.md) and [FA-055](tickets/FA-055.md) cannot.

## S. Ideas taken from a third-party Herdr mod pack (idea; tickets drafted, not refined)
Ideas only, no code (it is untrusted and built for another version). In order: [UX-116](tickets/UX-116.md) hide names, [UX-117](tickets/UX-117.md) go to the longest-waiting question, [UX-118](tickets/UX-118.md) review a branch read-only. Not wanted: editor, file explorer, search, database explorer, music, machine stats. Usage and cost per agent we already have (budget, Settings).

## T. Four backlog ideas (2026-12-23; the human says not for now; not refined, nothing asked)
- Send all: one action that sends the messages for every floor, and one for just this floor.
- A button that runs the start-all script when the app loads.
- A better kick-off, for a new floor and for a large piece of work, so the human gives all the information early and is asked less.
- Review how we ticket and the BA/scrum-master role, which feels clunky: floors should get on with any refined work, and the process should show what is accepted, what depends on what, and so on.
- [UX-134](tickets/UX-134.md), dropped (status later): ids and names for every sprite; `design/` is private and the building manager indexes the sprites there.

## U. Team access to remote floors (the human, 2026-12-23: later, not now; not refined)
Each remote is a project; a team member may have read, write or no access, set by their ssh keys. With more than one human, each sees their own view of the factory.

## V. Change a node floor's tickets from the panel (idea; not refined)
[FA-080](tickets/FA-080.md): Up, Down, Park and Comment on a remote node floor's ticket change a copy that the next copy overwrites. Waits on FA-074 (parity) and FA-075 (tickets held in Gitea), which may settle it.

## W. Host idea: an "ignore detection" label for the attach shell (later; not refined)
[FA-130](tickets/FA-130.md): the host app shows a "finished" pop-up for the shell the Terminal button opens, and has no way to mark a terminal as not an agent. Needs a host change (a label such as `detect=ignore`); FA-119 stays parked until then.

## X. Edit a floor's rules from the Settings table (idea; not refined)
[UX-167](tickets/UX-167.md): after the read-only table (UX-166), cells become editable and the building manager applies the change. Editing who can push or merge changes what the guard allows, so it needs the human's OK; which cells are safe from the panel, and a before-and-after with a way back, are open.

## Y. A read-only list of a forge's own issues in the panel (idea; not refined)
After [UX-170](tickets/UX-170.md) (the Open in forge button): show issues that have no ticket file, for a GitHub or GitLab floor without the Gitea mirroring of FA-075. Needs a read path per forge and a read-only token; which forges and how fresh are open.

## Z. The red "interrupted" banner (withdrawn; not refined)
[FA-179](tickets/FA-179.md): the red banner in the live panel is the host app's own, so no work is done here. Reopen only if the human asks.

## AA. Go offline holds this Mac's agents only (later; priority 2)
[FA-182](tickets/FA-182.md): going offline holds the agents on this Mac and its Docker demo nodes; floors on remote machines carry on.

## BB. The roof's back corner is cut off (idea; priority 3)
[UX-186](tickets/UX-186.md): in the Building overview with many floors, the roof's top tip is clipped under the header. Follow-up to UX-147.

## CC. Sync a node's floors.json settings from the building (idea; priority 3)
[FA-185](tickets/FA-185.md): follow-up to FA-184, which syncs guard, permit, hooks and budget but not `floors.json`.

## DD. Enforce that only the manager merges on a node (later; priority 3)
[FA-194](tickets/FA-194.md): the node manager runs as its own system user; get the security view before refining.
