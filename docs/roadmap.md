# Roadmap

Updated 2026-12-31

Bug fixes (category `fix`) rank high: they go before everything below, at priority 1.

## Done: a break room with settings
Built: [UX-041](tickets/UX-041.md) the Settings page (limits, pace, weight, ignore the weekly limit) and [UX-066](tickets/UX-066.md) the break room with starred answers and reports.

## Done: handle your messages and questions
Accepted by you on 2026-12-21: the question stack (UX-069), snailmail on any message (UX-064), follow up or cancel a held message (UX-068), mark a question out of date (UX-065).

High priority, asked for by you on 2026-12-20: [FA-037](tickets/FA-037.md), `docs/install.md`, a guide an agent can follow to set the factory up on a new machine, tried by a fresh agent.

Also done: [FA-031](tickets/FA-031.md) the proxy product owner; fixes [UX-098](tickets/UX-098.md) the Reload button reloads the panel, [UX-099](tickets/UX-099.md) the chat opens at the newest message, [UX-100](tickets/UX-100.md) the chat fits the pane, [UX-092](tickets/UX-092.md) Send now opens its dialog, [FA-042](tickets/FA-042.md) the community manager's app token is minted on demand, [UX-091](tickets/UX-091.md) the `Send to <floor>` button is no longer squashed.

## Done: a quieter inbox, and not lose or miss things
Accepted by you on 2026-12-22: one line per message and answers out of the list ([UX-049](tickets/UX-049.md), [UX-051](tickets/UX-051.md)), the Floor section ([UX-052](tickets/UX-052.md)), message ages on questions and to-dos ([UX-104](tickets/UX-104.md)), errors that stay until closed ([UX-105](tickets/UX-105.md)). Left out: dropping old messages (UX-050), sounds or phone push, attaching a long file to a question.

## Done: the break room and drafts work
Built: [UX-109](tickets/UX-109.md) a break room item opens whole, [UX-110](tickets/UX-110.md) a star keeps the reply, [UX-111](tickets/UX-111.md) the Drafts screen links the issue or PR, [UX-112](tickets/UX-112.md) draft alerting.

## Done: a full week stops everything
Accepted by you on 2026-12-23: [BL-166](tickets/BL-166.md), with the weekly limit reached nothing wakes or nudges an agent, your messages wait, and the panel says so.

## Done: the larger floor and the gazette page
Accepted by you on 2026-12-23: [UX-107](tickets/UX-107.md) the larger floor in the building view and [FA-046](tickets/FA-046.md) the gazette edition as one fixed page, filled by gazette.build.

## Done: a clearer inbox (2026-12-25)
Built and merged: [UX-093](tickets/UX-093.md) clicking off a dialog, [UX-094](tickets/UX-094.md) NEW and UPDATED marks, [FA-133](tickets/FA-133.md) a local-merge floor's manager runs its one merge command without asking, [FA-132](tickets/FA-132.md) a floor's own ticket statuses win over the role text's list.

## Done: a clean landing commit (2026-12-25)
Built and merged: [FA-134](tickets/FA-134.md) the landing commit carries no Claude attribution line.

## Done: flow fixes (2026-12-25)
[FA-052](tickets/FA-052.md), [FA-053](tickets/FA-053.md), [FA-061](tickets/FA-061.md): one-click merge allow, the timer tells an idle floor's manager what to start, near-duplicate asks refused.

## Done: the store room and break room (2026-12-25)
Built and merged: [UX-158](tickets/UX-158.md) the store room as a basement of cabinets (UX-153 superseded), [UX-154](tickets/UX-154.md) and [UX-159](tickets/UX-159.md) the break room door and room.

## Done: a new instance checks its tools (2026-12-26)
Built and merged: [UX-101](tickets/UX-101.md) `python3 factory/toolcheck.py` lists each tool the role texts expect as present or missing, with how to get it.

## Done: the store room and break room match the human's words (2026-12-29)
Built and merged: [UX-158](tickets/UX-158.md) the store room as a basement of cabinets, [UX-154](tickets/UX-154.md) and [UX-159](tickets/UX-159.md) the break room door and room, [UX-164](tickets/UX-164.md) scrolling in both rooms, [UX-165](tickets/UX-165.md) every path and link in a question clickable, [UX-174](tickets/UX-174.md) the message reader button row, [UX-176](tickets/UX-176.md) the escalate dialog buttons.

## Done: good issues and pull requests, checked by a script (2026-12-29)
Built: [FA-173](tickets/FA-173.md) the rules per forge and per floor with the checker script, [FA-174](tickets/FA-174.md) agents check before opening, the manager sweeps after merging.

## Done: fewer cached tokens, and two fixes (accepted by you, 2026-12-30)
Built: open Usage and see each agent's context, turns and cached against fresh tokens, worst first, with what each role loads at start; old state files move to an archive and can be restored; the test panel never takes focus; the break room's Settings label opens Settings at once; a floor with nothing to do shows `parked` and gets no nudges until something changes.
Not in it: trimming role sheets (a follow-up from the list), deleting anything.
- [FA-161](tickets/FA-161.md) test instances never take focus (fix, done)
- [UX-184](tickets/UX-184.md) the Settings label in the break room opens Settings at once (ui, done)
- [FA-176](tickets/FA-176.md) per-agent token report (cost, done)
- [FA-011](tickets/FA-011.md) old history is archived: state files older than 30 days (set per floor) move to an archive (cost, done)
- [FA-178](tickets/FA-178.md) the startup diet report (cost, done)
- [FA-175](tickets/FA-175.md) the timer parks a floor that reports idle twice on an unchanged board (cost, built, in review, priority 2)

## Now: finish remote floors, Windows and Gitea (the human, 2027-01-01)
Before Monday 4 January 09:00, ahead of the Sunday list. The checklist, who does what and what cannot make it are in [FA-224](tickets/FA-224.md).
- [FA-224](tickets/FA-224.md): the focus block (epic, ready, priority 1)

## Sunday window: 3 Jan, 20:00 to 00:00 UK
24 tickets (22 asked, 2 spare). Number = `order:`. Run the lanes side by side, one ticket at a time in each. FA-196, FA-188 and FA-189 are left out (in flight).
- Panel (`mods/factory/main.js`, `text.js`, `test_panel.py`): 4 [UX-187](tickets/UX-187.md), 6 [UX-188](tickets/UX-188.md), 9 [UX-133](tickets/UX-133.md), 10 [UX-186](tickets/UX-186.md), 15 [UX-178](tickets/UX-178.md), 19 [UX-177](tickets/UX-177.md), 21 [UX-172](tickets/UX-172.md), 23 [UX-181](tickets/UX-181.md), 24 [UX-182](tickets/UX-182.md)
- Guard (`guard.py`, `test_rules.py`): 2 [FA-199](tickets/FA-199.md), 11 [FA-208](tickets/FA-208.md), 16 [FA-218](tickets/FA-218.md)
- Nodes and health (`remote.py`, `sync-nodes.py`, `health.py`): 5 [FA-202](tickets/FA-202.md), 12 [FA-210](tickets/FA-210.md), 17 [FA-211](tickets/FA-211.md), 20 [FA-209](tickets/FA-209.md)
- Timer and reports (`timer.py`, `desk.py`, `report.py`): 3 [FA-201](tickets/FA-201.md), 7 [FA-198](tickets/FA-198.md), 13 [FA-206](tickets/FA-206.md), 18 [FA-213](tickets/FA-213.md)
- Apart: 1 [FA-203](tickets/FA-203.md), 8 [FA-215](tickets/FA-215.md), 14 [FA-204](tickets/FA-204.md), 22 [FA-152](tickets/FA-152.md)

Shared across lanes: `health.py` (FA-201, FA-209, FA-211), `desk.py` (FA-198, UX-172), `sync-nodes.py` (FA-202 with FA-188 in flight).

Can start without approval: FA-203, FA-199, FA-201, UX-187, FA-202, UX-188, FA-198, FA-215, UX-133. The other 15 plans were approved by the human on 2027-01-01, with the OK to change `guard.py` for FA-208 and FA-218.

## Now: fixes and safety (the human, 2026-12-26)
Try it: FA-135: a command that only mentions the desk script's give, answer or dismiss words (a grep, a heredoc) is no longer refused; running the script still is.
Not in it: anything on the never list (merges to protected branches, deploys, secrets, spending, permissions); other guard rules. Everything else with category fix or safety is built and waits on review, QA or the human (FA-056, FA-108, FA-119, FA-107, FA-109, FA-121, FA-122, UX-113, UX-114), so it is not dev work.
- [UX-188](tickets/UX-188.md) fix: a to-do that asks for a plan approval has a button that opens the plan (ready, priority 1; not in this week's plan)
- [UX-187](tickets/UX-187.md) fix: the Gazette scrolls and nothing on it overlaps (ready, priority 1; not in this week's plan)
- [UX-186](tickets/UX-186.md) fix: the roof's top tip is cut off in the Building overview (ready, priority 1)
- [FA-203](tickets/FA-203.md) fix: flaky panel e2e tests (ready, priority 1)
- [FA-204](tickets/FA-204.md) fix: a review send-back is not reported as blocked (ready, priority 1; not in this week's plan)
- [FA-205](tickets/FA-205.md) safety: one setting decides the human's merge approval (refine, waits on sign-off; priority 1; not in this week's plan)
- [FA-201](tickets/FA-201.md) fix: one bad file does not stop the timer (ready, priority 1)
- [FA-199](tickets/FA-199.md) safety: the guard holds Gitea merges (plan waits on approval, priority 1)
- [FA-202](tickets/FA-202.md) fix: the sync check compares node start flags (ready, priority 1)
- [FA-200](tickets/FA-200.md) fix: node managers get the same start flags (ready, priority 1, after FA-199)
- [FA-198](tickets/FA-198.md) fix: a node floor's answered question stays closed (ready, priority 1)
- [FA-206](tickets/FA-206.md) fix: an agent stopped on a pop-up is noticed, then cleared or reported (ready, priority 1; not in this week's plan)
- [FA-208](tickets/FA-208.md) fix: a message that only names a deploy command can be sent (ready, priority 1; guard.py needs the human's OK; not in this week's plan)
- [FA-210](tickets/FA-210.md) fix: a reply given on a node counts in the building (ready, priority 1; not in this week's plan)
- [FA-211](tickets/FA-211.md) fix: a node floor's stale ticket copy is shown and not counted as ready (ready, priority 1; not in this week's plan)
- [FA-213](tickets/FA-213.md) fix: a to-do that is a decision, an unrunnable command or a repeat is caught when filed (ready, priority 1; not in this week's plan)
- [FA-214](tickets/FA-214.md) fix: a to-do already done closes itself (ready, priority 1; not in this week's plan)
- [FA-215](tickets/FA-215.md) fix: a question waiting at the front desk pings the phone (ready, priority 1; not in this week's plan)
- [FA-216](tickets/FA-216.md) fix: a held floor is not reported as idle, and a changed count is not new (ready, priority 1, after FA-167; not in this week's plan)
- [FA-218](tickets/FA-218.md) fix: the guard lets `env` be a plain word (ready, priority 1; guard.py needs the human's OK; not in this week's plan)
- [FA-222](tickets/FA-222.md) fix: a Gitea floor is not warned about a GitLab token (ready, priority 1; not in this week's plan)
- [FA-221](tickets/FA-221.md) fix: a node sends no digest or health message of its own (ready, priority 1; not in this week's plan)
- [FA-226](tickets/FA-226.md) fix: the gate's panel check passes on a busy machine (ready, priority 1; not in this week's plan)
- [FA-227](tickets/FA-227.md) fix: demo.sh honours COMPOSE_PROJECT_NAME and stack-up.sh cannot hang (ready, priority 1; not in this week's plan)
- [FA-209](tickets/FA-209.md) the floor check reports a node on another Claude CLI version (fix, ready, priority 2)
- [FA-135](tickets/FA-135.md) the guard's desk script rule refuses text that only mentions it (fix, ready; guard.py needs the human's OK before it is written)
- [FA-186](tickets/FA-186.md) node floors come back by themselves after a restart or recreate (epic, ready, priority 1): [FA-187](tickets/FA-187.md), [FA-195](tickets/FA-195.md), [FA-212](tickets/FA-212.md), [FA-219](tickets/FA-219.md), [FA-220](tickets/FA-220.md), [FA-196](tickets/FA-196.md), [FA-188](tickets/FA-188.md), [FA-189](tickets/FA-189.md), [FA-193](tickets/FA-193.md), [FA-190](tickets/FA-190.md), [FA-191](tickets/FA-191.md), [FA-192](tickets/FA-192.md), [UX-167](tickets/UX-167.md), [FA-197](tickets/FA-197.md) (merged, in review: idea files still ping)

## Next: one ticket view (the human, 2027-01-01)
- [UX-190](tickets/UX-190.md): one epic view with subtasks and depends-on, in place of Workflow and Backlog (ready, priority 2, after UX-181; not ahead of the week plan)

## Next: the way to v1.0.0 (the human, 2026-12-26)
Gates and a proposed date (2027-01-09) are in [FA-139](tickets/FA-139.md); nothing cuts a version until the human asks.
- [FA-139](tickets/FA-139.md) the v1.0.0 checklist (epic, refine)

## Next: see and check how floors are set (the human, 2026-12-26)
- [UX-166](tickets/UX-166.md) a read-only table of every floor's rules and tools in Settings (ui, ready, priority 3)

## Next: Gitea and GitLab merge requests and tickets work for real (the human, 2026-12-26)
Order: Gitea proof first, then GitLab parity. Decided by the human 2026-12-26: demo forges use throwaway tokens the demo makes; real floors use a bot account the human creates and keeps in the keychain.
- [FA-141](tickets/FA-141.md) forge comment rules and role approvals (flow, ready, priority 1; guard and hooks need the human's OK)
- [FA-157](tickets/FA-157.md) the Gitea demo's pull request page 404s and the agent's reply is not shown in Gitea (fix, ready, priority 1; found by the FA-140 demo)
- [FA-144](tickets/FA-144.md) each agent its own Gitea account and token, the manager may create its floor's repo (safety, done, priority 2; agreed by the human; guard or permission edits still need their OK)
- [FA-142](tickets/FA-142.md) GitLab parity (flow, ready, priority 2)
- assumed: run the existing Gitea flow end to end (tickets FA-075, review FA-076, merge rules FA-077) and fix what breaks, then GitLab parity (from product page)
- assumed: a self-hosted GitLab CE container in the demo, like Gitea; if too heavy for this Mac, GitLab stays fake-tested with a docs note (from product page)
- assumed: the open try-it tickets FA-106, FA-115, FA-116 and FA-129 become one to-do for the human with steps (from product page)
- assumed: other agents' approvals on a forge are a labelled bot comment `approved-by: <role>`, checked by the merge rule; no extra accounts (from the manager, 2026-12-26)
- assumed: an agent acts only on comments that @-mention its role, plus review threads on its own merge request (from the manager, 2026-12-26)
- assumed: proven means Gitea end to end in the demo; GitLab against a throwaway container if it fits this Mac, else fake-tested with a docs note (from the manager, 2026-12-26)
- assumed: merge default on a Gitea or GitLab floor is human approval plus green CI, other agents advise only (from product page)

## Next: what is left of the previous block (the human, 2026-12-24)
Everything built and done was removed on 2026-12-25 (state against `main`); each ticket's `order:` is its place. The grouping is in [the epics audit](epics-audit.md).
- **Built, waiting for the tester (not dev work):** [FA-115](tickets/FA-115.md), [FA-119](tickets/FA-119.md).
- **With the human to try or decide:** [FA-017](tickets/FA-017.md), [FA-035](tickets/FA-035.md), [FA-036](tickets/FA-036.md), [FA-086](tickets/FA-086.md), [FA-116](tickets/FA-116.md), [FA-121](tickets/FA-121.md), [FA-122](tickets/FA-122.md), [FA-123](tickets/FA-123.md), [FA-129](tickets/FA-129.md), [UX-070](tickets/UX-070.md), [UX-077](tickets/UX-077.md), [UX-095](tickets/UX-095.md), [UX-097](tickets/UX-097.md), [UX-113](tickets/UX-113.md), [UX-114](tickets/UX-114.md), [UX-151](tickets/UX-151.md), [UX-155](tickets/UX-155.md), [UX-157](tickets/UX-157.md), [UX-163](tickets/UX-163.md).
- **Ideas and later:** [FA-025](tickets/FA-025.md), [UX-073](tickets/UX-073.md), [FA-014](tickets/FA-014.md).

## Done: remote floors, gateway, Gitea and updater (the human's bundle)
Built and merged by 2026-12-24; QA signs off the last few (FA-097, FA-101, FA-105 to FA-109, UX-143, UX-147). UX-148 (windows for remote teams) and [FA-108](tickets/FA-108.md) (the panel stays responsive when a remote floor is lost) are ready to build and keep priority 1 as fixes, in the Fix line below.
Picked by the human 2026-12-23: land their whole bundle in its own order, nothing we have dropped, each part an addition or an option. The human OK'd the three safety files. FA-071 (auto-update) is refined: tell first, apply on a click.
Try it: a remote floor shows in the panel with its machine and works like a local one; a gateway, Codex, Gitea or GitLab floor is switched on in `floors.json`.
Not in it: anything that replaces what exists.
- [FA-064](tickets/FA-064.md): the epic. All its tickets are priority 1 (P0, the human's word), in this order:
- [FA-066](tickets/FA-066.md) model gateway, [FA-067](tickets/FA-067.md) remote floors and any number of devs, [FA-068](tickets/FA-068.md) Gitea and GitLab floors with local merge, [FA-069](tickets/FA-069.md) small fixes
- [FA-070](tickets/FA-070.md) Codex agents, [FA-071](tickets/FA-071.md) auto-update, [FA-072](tickets/FA-072.md) ADR 0004 and upstream prompts, [FA-073](tickets/FA-073.md) three-node demo
- [FA-074](tickets/FA-074.md): a remote floor has every feature a local one has
- [FA-081](tickets/FA-081.md): fix, the demo floors show empty: readiness asks only for the forge's CLIs, adding a machine floor gets the full set-up, the card says why (priority 1, after FA-067)
- [UX-132](tickets/UX-132.md): remote-floor slabs (fine and broken) in the building view, part of the remote-floors epic (after FA-067, FA-074, FA-081); the window panes of UX-129 are optional on top
- The human's order (2026-12-24), `order:` on each ticket: (1) hitboxes and roof: [UX-131](tickets/UX-131.md) done, [UX-143](tickets/UX-143.md) in review (the roof is reopened as [UX-147](tickets/UX-147.md)); (2) terminals and chat logs for remote floors: [FA-082](tickets/FA-082.md) and [FA-083](tickets/FA-083.md) are done, [UX-140](tickets/UX-140.md) done, [FA-084](tickets/FA-084.md) live attach is the last one (order 1, in review); chat read and type already go through the via, no new ticket; (3) new sprites for remote floors:
  - [UX-142](tickets/UX-142.md) BA, floor manager and dev characters (order 2). Done, merged in v0.102.0.
  - [UX-108](tickets/UX-108.md) break room and store room doors (order 3), sheet `doors-storeroom-breakroom.jpg` already given.
  - [UX-132](tickets/UX-132.md) remote floor slabs, fine and broken (order 4), sheet `remote-floors.jpg` already given.
  - [UX-138](tickets/UX-138.md) three more meeting-room characters (order 5), sheets already given.
- [FA-082](tickets/FA-082.md): fix, the panel reads a machine floor's agents through its via, so they no longer show as "empty" (in review, priority 1)
- [FA-083](tickets/FA-083.md): fix, the panel's Terminal button opens a machine floor's agent through its via (in review, priority 1)
- [FA-084](tickets/FA-084.md): fix, Terminal on a machine floor's agent opens a live attach (in review, priority 1)
- [FA-087](tickets/FA-087.md): fix, chat, typing and Terminal on a machine floor work from the panel, which has no shell PATH (in review, priority 1)
- [FA-097](tickets/FA-097.md): fix, a Terminal press that cannot open anything says so, and a command presses it (in review, priority 1)
- Fix, the human's 2026-12-24 messages, priority 1, in this order: [UX-144](tickets/UX-144.md) the demo bar above the floor in the panel can be selected and copied (rewritten: the first build was the wrong target), [UX-147](tickets/UX-147.md) the roof still not aligned in the live Building, shown with the code and a live shot, [UX-148](tickets/UX-148.md) remote floors show windows for their team and no empty desk. Then [FA-107](tickets/FA-107.md) the Terminal button on a remote floor shows over the panel (or reuses one tab) and leaks no shells. The node `*-manager` terminals and Claude `/login` on node1 to node3 are the human's, noted only.
- Parity, the human's high priority (2026-12-24), priority 1, epic FA-064, in this order after FA-084 (FA-080, FA-100, FA-102, FA-103, FA-104 are done and merged; FA-101 is merged and waits for the human's check): [FA-080](tickets/FA-080.md) change a node floor's tickets from the panel, [FA-100](tickets/FA-100.md) a test fails when a feature reads a floor's files directly, [FA-101](tickets/FA-101.md) Start floor, Product page, Pace and CI buttons, [FA-102](tickets/FA-102.md) fresher or live state, [FA-103](tickets/FA-103.md) spend without tokens.py on the node, [FA-104](tickets/FA-104.md) read the node's main branch; then [FA-105](tickets/FA-105.md) fix, a floor whose machine is not added or not connected says why and how to fix it on the card, Terminal button and chat; then [FA-106](tickets/FA-106.md) one command (`demo/nodes-demo/scripts/setup-all.sh`) sets up the three demo instances so they work end to end on this Mac
- [FA-085](tickets/FA-085.md): fix, a node agent's first start skips the trust and autocompact prompts (priority 2)
- The human's acceptance criteria (2026-12-23), priority 1: [FA-075](tickets/FA-075.md) tickets and assignment in Gitea, [FA-076](tickets/FA-076.md) PR review in Gitea, [FA-077](tickets/FA-077.md) merge rules and the human gate option; after the epic is tested: [FA-079](tickets/FA-079.md) shrink to one node, [FA-078](tickets/FA-078.md) second machine and EC2 (needs the human's machine and an AWS account)

## Done: fixes after the larger floor (some wait for the tester)
Try it: the tower reads as one building with a pane per seat (UX-119, UX-120), the Board opens (UX-121), the floor dropdown is gone (UX-122).
Not in it: the Copy button and manager notes (Next).

- [UX-123](tickets/UX-123.md), [UX-124](tickets/UX-124.md), [UX-125](tickets/UX-125.md), [UX-126](tickets/UX-126.md), [UX-127](tickets/UX-127.md), [UX-128](tickets/UX-128.md): UI cleanup from [the audit](research/ui-audit.md), one button per thing (fix, ready, priority 2; parallel, see the audit)
- [UX-136](tickets/UX-136.md): fix, after a reload the inbox is on the lowest floor, not the Building (priority 1)
- [UX-139](tickets/UX-139.md): fix, Check for updates shows "cx is no longer valid" (priority 1)
- [UX-140](tickets/UX-140.md): fix, hovering a machine floor's sprite shows "child(value) expects an element" (priority 1)
- [UX-141](tickets/UX-141.md): fix, Send now on a queued message: say why it failed, wrap the error in full (priority 1)
- [UX-146](tickets/UX-146.md): fix, the tower's top storey sits down on the floor below so the roof is joined (in review, priority 1)
- [UX-144](tickets/UX-144.md): fix, the demo bar in the panel can be selected and copied (the web-view part is merged; the panel part is rewritten and in the fix list above) (priority 1)
- [UX-137](tickets/UX-137.md): Check for updates, Undo update and Changelog move from the header into the Settings pane
- [UX-122](tickets/UX-122.md): the floor dropdown goes; Tokens today opens the metrics graphs (priority 3)
- [UX-121](tickets/UX-121.md): fix, the Board opens again (tickets.json over 1 MB) (priority 1)
- [UX-120](tickets/UX-120.md): fix, tower fit round 2: roof, panes on every hole, red floors, foundation line, the Building storey (priority 1, depends on UX-119)
- [UX-119](tickets/UX-119.md): fix, the tower reads as one building and a window pane per seat shows its state (priority 1, epic UX-107, defect on UX-107)


**Then, building art:** UX-133 is ready (week plan); UX-129 and UX-130 stay parked until the human has judged the demo.
- [UX-133](tickets/UX-133.md) demo view of the new window panes and lanterns (throwaway mockup). UX-129 and UX-130 below are polish after it.
- [UX-135](tickets/UX-135.md): a separate design-sandbox Herdr window with dummy floors, so design is judged outside the live panel
- Building art from the human's four sheets (epic UX-107): [UX-129](tickets/UX-129.md) window panes, [UX-130](tickets/UX-130.md) balcony lanterns

## Future
Not refined, nothing asked about them. Order of work is each ticket's `priority:` (1 first): after the above, (community manager FA-020 and FA-022, files UX-073), then the rest; parked last: themes and office life, art, the PWA, Linux, videos, sponsor link, charts, counts. The full list is [the ticket list](tickets/README.md).

- [FA-225](tickets/FA-225.md): an AWS EC2 instance as a remote floor (later, nice to have)
- [FA-217](tickets/FA-217.md): the nodes demo's web view on :8080 has no login, so a node can read other floors' terminals (safety, idea)
- [UX-189](tickets/UX-189.md): needs-you items stand out in Your messages with their own mark as read; maybe a full-screen view of the panes (idea)
- Backlog ideas from the human, 2026-12-23, not for now (see options T): send all for the messages and for one floor; a button that runs the start-all script when the app loads; a better kick-off for a new floor or a large piece of work (give everything upfront, fewer questions); a review of how we ticket and the BA/scrum-master role (refined work gets picked up, show what is accepted and the dependencies).
- [UX-168](tickets/UX-168.md): Send later as an icon button inline, right of Send (ui, ready, priority 5; after Now)
- [UX-169](tickets/UX-169.md): a message box with Send and Escalate in the open to-do dialog (ui, ready, priority 7; after Now and UX-095)
- [UX-170](tickets/UX-170.md): an Open in <forge> button on a ticket kept in Gitea, GitLab or GitHub (ui, ready, priority 8; the read-only list of foreign issues comes later)
- [UX-171](tickets/UX-171.md): new store room and break room door sprites from the human's reference, mockup first (ui, ready, priority 2; epic UX-107, after UX-133)
- [FA-143](tickets/FA-143.md): `remote.py provision` brings a remote host up to one baseline, so the BA runs on the Windows node with no Windows-only code (flow, ready, priority 3; the human confirms each host)
- [FA-145](tickets/FA-145.md): the demo floors' restart steps are true: setup-all.sh logs nodes in with a supplied token (docs, human, priority 3)
- [FA-146](tickets/FA-146.md): the front-desk box can escalate a question, never lists an id twice, and can close a moot one (flow, ready, priority 4; needs the human's OK for any `permit.py` change)
- [FA-147](tickets/FA-147.md): the manager's stop hook counts only the human's own messages (fix, ready, priority 3; needs the human's OK for the hook change)
- [FA-148](tickets/FA-148.md): a pre-commit hook refuses conflict markers, on every floor (safety, ready, priority 1; the human OK'd the hook; the building manager runs the cross-floor install)
- [FA-149](tickets/FA-149.md): floor-info.py prints a floor's safe facts so agents stop asking for floors.json (fix, ready, priority 2)
- [FA-150](tickets/FA-150.md): A floor-do.py script does the allowed push or merge form, or refuses in one line (flow, done, priority 3)
- [FA-151](tickets/FA-151.md): Find what agents were refused when changing the factory's rules or records, and give them a script or path (fix, ready, priority 3)
- [FA-152](tickets/FA-152.md): new-task-branch starts each task from a fresh branch off main, so no merged branch stays held (fix, ready, priority 3)
- [FA-153](tickets/FA-153.md): The landing gate wrapper is in the package with a one-line result (flow, ready, priority 4)
- [FA-154](tickets/FA-154.md): a gate run cannot fail because another run holds the panel test sandbox (fix, ready, priority 1)
- [FA-155](tickets/FA-155.md): starting a floor installs the conflict-marker hook in each of its repositories, and health flags one without it (safety, ready, priority 2; after FA-148)
- [FA-156](tickets/FA-156.md): no Claude session link or attribution lands on a floor's commits and pull requests (safety, ready, priority 2; after FA-148; from BL-183)
- [UX-172](tickets/UX-172.md): the question dialog shows the question's id with a copy button (ui, ready, priority 3)
- [UX-173](tickets/UX-173.md): a full worktree path to any file or folder in a question is clickable (fix, ready, priority 2; UX-165 covers md, txt and images only)
- [UX-175](tickets/UX-175.md): the tower's manager storey uses the new floor sprite, squashed to match the slope (ui, ready, priority 3)
- [FA-158](tickets/FA-158.md): a compose run from a worktree never recreates the human's demo nodes; the demo floors start with real DEV and QA agents (fix, ready, priority 1; from BL-184)
- [FA-159](tickets/FA-159.md): the tool check says more, runs by itself and fixes what it safely can (flow, ready, priority 2; follow-up to UX-101)
- [FA-160](tickets/FA-160.md): the guard and hooks run on a Windows node so a Windows floor can run agents (safety, ready, priority 2; the human OK'd the guard and hooks change 2026-12-27)
- [FA-161](tickets/FA-161.md): the design sandbox opens without taking focus from the human (fix, ready, priority 1; follow-up to UX-135)
- [UX-177](tickets/UX-177.md): the Needs you section of the side column can be folded (ui, ready, priority 2; like UX-049 and UX-052)
- [UX-178](tickets/UX-178.md): the manager's desk moves to the human's new office layout position (ui, ready, priority 1; two numbers)
- [UX-179](tickets/UX-179.md): the treasurer's budget list is shown in full, not cut off; UX proposes the layout first (ui, ready, priority 1)
- [FA-162](tickets/FA-162.md): the panel never reloads without the 30-second banner except from the human's Reload button; land.py and shots.py are the paths found (fix, ready, priority 1)
- [FA-163](tickets/FA-163.md): the community manager drafts a close (comment, then close) for issues and pull requests; the human approves it in the panel; autopost stays off (flow, ready, priority 1)
- [FA-170](tickets/FA-170.md): escalate makes a message in Your messages, so the managers' reply shows (flow, ready, priority 2; build before UX-180)
- [UX-180](tickets/UX-180.md): add a comment when escalating from Needs you (ui, ready, priority 2; after UX-174, UX-176)
- [FA-164](tickets/FA-164.md): health check flags work outside an open epic and a block reported done with items left (flow, ready, priority 2)
- [UX-181](tickets/UX-181.md): the board shows how far each open block (epic) is, e.g. 4/7 (ui, ready, priority 2)
- [FA-165](tickets/FA-165.md): the demo poller stops crashing under qemu, and a crash loses no reply (fix, ready, priority 2; after FA-141)
- [FA-166](tickets/FA-166.md): a ticket script refuses a status outside the floor's own list, before commit (fix, ready, priority 2; the hook step waits for the human's OK)
- [FA-167](tickets/FA-167.md): bring the public repository level with the private tree, in themed pull requests of 20 files or fewer (fix, ready, priority 1; building manager; guard files need the human's OK)
- [FA-168](tickets/FA-168.md): a health finding when the private tree drifts from the public repository (flow, ready, priority 2; after FA-167)
- A manager's answer to a human's question may not be only a pointer to the panel (idea)
- Floors stop asking for merges the human has already allowed (idea)
- A to-do can carry its own check, so "done, try again" is not needed (idea)
- A blocked agent shows in the panel as flagged, with who handles it (idea)
- Review sign-offs name the commit and checks, and merging refuses without them (idea; in progress in the private tree)
- Effective-role view per manager (idea)
- Release commit and pull request named after the change (idea)
- Sandbox and deny rules trialled on one floor (idea; ADR 0004 exists in the private tree)
- Guard allows `gh run watch` (idea; needs the human's OK for a guard change)
- Every file an agent names opens from the panel (idea)
- Floors feed a section into the newspaper (idea)
- Fix stale backlog path and no-remote text in package docs (idea)
- Create a game (idea)
- [FA-169](tickets/FA-169.md): every agent on a node starts with Remote Control unless the marker, a gateway or a token-only login rules it out (flow, ready, priority 2)
- [FA-171](tickets/FA-171.md): move the Gitea floors from tea to the current Gitea CLI (v2) (fix, ready, priority 2; after FA-144 part 1)
- [UX-182](tickets/UX-182.md): each floor shows pace against actual use and why it is stopped (tokens or no work)
- [UX-183](tickets/UX-183.md): Layout button on every floor behind a Settings switch, off by default
- [FA-172](tickets/FA-172.md): new issues, pull requests and comments show in Your messages, new → picked up → dealt with
- [FA-045](tickets/FA-045.md), [FA-043](tickets/FA-043.md), [FA-044](tickets/FA-044.md): run through a model gateway, its usage numbers, skip remote control without a claude.ai login (flow, ready, priority 9 to 11)
- [UX-160](tickets/UX-160.md): drag and drop or paste an image into the inbox or chat bar (ui, idea, priority 20)
- [UX-097](tickets/UX-097.md): an animated typing dev at a working agent's desk (ui, ready, priority 3)
- [UX-096](tickets/UX-096.md): a to-do is one title line, a click opens it, no Read button (ui, ready, priority 4)
- [UX-095](tickets/UX-095.md): an Escalate button on questions, to-dos and messages; a WAITING message gets Escalate and Close (ui, ready, priority 6)
- [FA-035](tickets/FA-035.md): The community manager's app token is minted at Send time (ready, priority 15)
- [FA-038](tickets/FA-038.md): The my folder ignores itself, so a private backup tracks it without -f (flow, ready, priority 3; decided)
- [FA-039](tickets/FA-039.md): Docs that do not assume one provider, and a page on what is Claude-specific (docs, merged, in check, priority 6)
- [FA-041](tickets/FA-041.md): A clean seam for swapping the usage tracker, and a page on where things can be changed (docs, merged, in check, priority 4)
- [FA-040](tickets/FA-040.md): A guide to which tool and model suits each agent role (docs, merged, in check, priority 7)
- Remote herdr instances that provide floors, told apart from local and from each other: idea only. See [options O](options.md).
- [UX-116](tickets/UX-116.md), [UX-117](tickets/UX-117.md), [UX-118](tickets/UX-118.md): hide names, go to the longest-waiting question, review a branch read-only (ui, ready, priority 8 to 10; see [options S](options.md))
- Review plans before the dev builds, our own version (no Node or d2): ready, [FA-050](tickets/FA-050.md); see [options P](options.md).
- [FA-059](tickets/FA-059.md): the community manager sets labels through `community.py label`, audited (flow, ready, priority 3; the human OK'd the guard rule)
- [FA-086](tickets/FA-086.md): the community manager posts its own replies and closes answered issues on floors that switch it on (flow, built and merged in v0.91.0, waiting for the tester; priority 3)
- [FA-060](tickets/FA-060.md): prune_branches also deletes local branches already in main (fix, ready, priority 3)
- [FA-061](tickets/FA-061.md): report.py refuses a to-do or question that nearly matches one open on any floor; worker asks go to their manager (flow, ready, priority 2)
- [FA-063](tickets/FA-063.md): one shared script makes every floor credential into keychain and 1Password, health check, agents denied `op` (safety, ready, priority 2)
- [FA-055](tickets/FA-055.md) (in review): the timer chases a blocked agent with nothing open, and an unanswered message twice (flow, ready, priority 2; FA-054 is done)
- [FA-056](tickets/FA-056.md): a Stop hook makes an agent continue once when a message is unanswered or it is blocked with nothing asked (safety, ready, priority 2; after FA-054; the human OK'd the hook change). See [options R](options.md).
- [FA-057](tickets/FA-057.md): `public.py publish` stops over 20 changed files and takes `--only <path>` (safety, ready, priority 2)
- [UX-113](tickets/UX-113.md): a new message while the chat is open does not make the list jump (fix, ready, priority 2)
- [UX-114](tickets/UX-114.md): a reply typed in a message's reading box is kept through a reload (fix, ready, priority 1); [UX-115](tickets/UX-115.md): the reload banner shows above whatever is open (fix, ready, priority 2)
- Triage sees comments on closed issues and merged or closed PRs (14 days): ready, [FA-051](tickets/FA-051.md).
- Allowing a merge takes one click, not two (flow, ready, priority 2): [FA-052](tickets/FA-052.md), role text only.
- The timer tells an idle floor what to start, or has the BA find work (flow, ready, priority 2): [FA-053](tickets/FA-053.md).
- Gazette layout: picked 2026-12-24 (A with a small paper), now [UX-161](tickets/UX-161.md).
- [UX-101](tickets/UX-101.md), [UX-102](tickets/UX-102.md): the new-instance tool check; gazette timer defaults to the work day (flow, ready, priority 15 and 16)
- [FA-065](tickets/FA-065.md): merge requests and forge issues as the way to talk and track work (flow, later, priority 8; not ready, the human said not to work on it)
- GitLab as the default forge: idea only, not refined. See [options M](options.md).
- A port to other coding tools: not refined; the work is mostly the safety hooks. See [options L](options.md).
- [FA-034](tickets/FA-034.md): Saving the app token no longer cuts it at 128 characters (done)
- [FA-033](tickets/FA-033.md): A path that does not exist is plain text, not a link (fix, merged, in check)
- [UX-089](tickets/UX-089.md): Investigate: sprite sizes look off (done)
- [UX-090](tickets/UX-090.md): New floor manager, BA and developer desk sprites (done, delivered by UX-142)
- [FA-036](tickets/FA-036.md): The floor manager keeps the human's checkout clean and up to date (flow, done, priority 3)
- [FA-032](tickets/FA-032.md): A script that prunes merged branches, dry-run by default (ready, priority 14)
- [FA-012](tickets/FA-012.md): Screenshots in release notes
- [FA-013](tickets/FA-013.md): Videos of finished features
- [FA-014](tickets/FA-014.md): Sponsor link on the public repository
- [FA-015](tickets/FA-015.md): Linux
- [FA-010](tickets/FA-010.md): Time estimates from real durations
- [FA-018](tickets/FA-018.md): Ways of working are the same on every floor
- [UX-025](tickets/UX-025.md): Merge queue count per floor
- [UX-055](tickets/UX-055.md): Caretaker desk shows the metrics graphs
- [FA-016](tickets/FA-016.md): Reference copy of the app
- [FA-017](tickets/FA-017.md): Video of the office (merged, in check)
- [UX-027](tickets/UX-027.md): Office life and themes
- [UX-029](tickets/UX-029.md): Counts on History and Meetings
- [UX-030](tickets/UX-030.md): Floor order shown
- [UX-031](tickets/UX-031.md): Floor warnings sit on the floor
- [UX-032](tickets/UX-032.md): History you can follow
- [UX-034](tickets/UX-034.md): Charts of work and tokens
- [UX-036](tickets/UX-036.md): A web app that installs (PWA)
- [UX-037](tickets/UX-037.md): Notes button
- [UX-038](tickets/UX-038.md): Light and dark
- [UX-039](tickets/UX-039.md): Live pill and profile button
- [UX-040](tickets/UX-040.md): Floor status panel
- [UX-041](tickets/UX-041.md): Settings page
- [UX-042](tickets/UX-042.md): Needs you pops out
- [UX-043](tickets/UX-043.md): History shows what is still open
- [UX-044](tickets/UX-044.md): Needs you keeps its place
- [UX-045](tickets/UX-045.md): Feedback on a question
- [UX-047](tickets/UX-047.md): Send receipts
- [UX-048](tickets/UX-048.md): Answer permission prompts from the panel
- [UX-049](tickets/UX-049.md): Sidebar: one line per message, collapsible
- [UX-050](tickets/UX-050.md): Flag messages with no reply after a day to the floor manager
- [UX-051](tickets/UX-051.md): Leave your answers out of the message list
- [UX-052](tickets/UX-052.md): Move tickets, notes and tokens out of the inbox
- [UX-053](tickets/UX-053.md): Triage columns: needs you, to review, in flight
- [UX-070](tickets/UX-070.md): Every button shows a pressed and working state (built, waits for you to try it)
- [UX-077](tickets/UX-077.md): Undo inline (built, waits for you to try it)
- [UX-082](tickets/UX-082.md): Floors feed a section into the newspaper (see options)
- [UX-083](tickets/UX-083.md): The newspaper also on the building view (see options)
- [UX-087](tickets/UX-087.md): Read a role's text and the project's CLAUDE.md in the panel
- [UX-084](tickets/UX-084.md): A question links to the ticket it is about
- [UX-085](tickets/UX-085.md): Questions with the same answer are grouped
- [UX-086](tickets/UX-086.md): A notepad per floor, sent as a batch
- [UX-054](tickets/UX-054.md): Single "To: floor" picker
- [UX-064](tickets/UX-064.md): send snailmail at any time, with a clear mark
- [UX-065](tickets/UX-065.md): mark a question out of date and record why it lingered
- [UX-066](tickets/UX-066.md): a break room for reference and pinned answers
- [FA-019](tickets/FA-019.md): every floor suggests its own next ideas
- [FA-020](tickets/FA-020.md): a community manager for public repositories
- [UX-068](tickets/UX-068.md): Follow up on, or cancel, a held message
- [UX-069](tickets/UX-069.md): NEEDS YOU opens as a stack with previous and next
- [UX-072](tickets/UX-072.md): Full role names, and read a role's text and the project's CLAUDE.md in the panel
- [UX-073](tickets/UX-073.md): Open in Finder on a file shown in the panel
- [UX-074](tickets/UX-074.md): Herdr over more than one window
- [FA-022](tickets/FA-022.md): Sprites for the community manager role
- [FA-023](tickets/FA-023.md): One name for the caretaker and for the building manager
- [FA-024](tickets/FA-024.md): A message tells the manager its text, not just a file path
- [FA-025](tickets/FA-025.md): a monthly release-notes summary in the newspaper (after UX-033)

- [UX-023](tickets/UX-023.md): Keep an agent's chat after /clear
- [UX-019](tickets/UX-019.md): Chat messages show who sent them and when
- [UX-008](tickets/UX-008.md): Reply from the message dialog
- [UX-060](tickets/UX-060.md): Send a comment to the business analyst from a ticket
- [UX-059](tickets/UX-059.md): The panel shows its version and links to the changelog
- [UX-061](tickets/UX-061.md): A setting for the desk shuffle
- [UX-035](tickets/UX-035.md): Art fixes

Pick a letter for after this. [What is in each](options.md).

| | You will be able to | Size |
|---|---|---|
| **A** | Reply where you read a message | small |
| **B** | Not slip up or miss that a floor is waiting | small (now) |
| **C** | Clear all your questions in one sitting | big |
| **D** | See what needs you without scrolling past clutter | big |
| **E** | Not lose or miss things: drafts, alerts, age, errors | big |
| **F** | Watch and steer agents from the panel | more than one increment |
| **G** | Stretch the usage limit further | big |
| **H** | Hand the factory to someone new | small |
| **I** | Enjoy the office: themes, meeting room | more than one increment |
| **J** | Use the herdr-world ideas: send receipts, prompts, triage | more than one increment |

Small is about 1 day, big about 3. Parked: deploy approval, other machines.
