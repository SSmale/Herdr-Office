# Using the office

The panel, your profile, tickets and how agents report. [Back to the README](../README.md).

## Product page
**Product page** (on a floor's controls) opens the page as a document once it exists; the first time it starts an interview for that floor, about eight questions, and writes
`factory/my/briefs/<floor>.md`: who it is for, the goal, v1 scope, non-goals, principles, hard limits and defaults for common
choices. The first time, the page is seeded as a draft from the floor's answered questions; a page that exists is kept.
`herdr-app do factory.product-<floor>` always starts the interview (to update the page). Every answer you give in the panel is also appended to
`factory/my/briefs/<floor>.decisions.md`. The manager and BA read both (`proxy.py show <floor>`) and answer from them
what the page already settles; `report.py` refuses an `--ask` that repeats an open or answered question or logged decision
(`proxy.py similar`), unless it carries `--reword-of "<words>"` or drops the old one. Money, security, privacy and
anything hard to undo still always go to you (`proxy.py gate`). Both files are personal and never committed.

## Your profile
**Your profile** (top of the panel) starts a short interview and shows it over the panel: what you know, your tech
stack, what you want to learn and avoid, how much you want explained, and your ways of working (commits, branching,
standards, tests, diagrams, docs). It asks one thing at a time. Away from the Mac,
the same chat is `interviewer` in the Claude app. Press it again to open it, or to update the profile later.
The result is `factory/my/profile.md`: yours to edit; backed up in the private repository, never in the public copy. The BA, researcher and manager are given it
when they next start, to fit their suggestions to you, and are told never to copy or send it. The interviewer has no
shell, and writes nothing but the profile without asking.

## The panel
![The building, a floor and the inbox](../screenshots/office.jpg)

The panel is the whole window: building on the left, the selected floor in the middle, inbox on the right.
- **Building:** a window per role, showing state by colour and shape. Click a storey or its sign.
- **Role names:** wherever you read a role (desk tags, chat bars, messages, questions, History, meetings) it shows in full, such as `support` or `business analyst`, from the one list in `factory/role_names.json`. A role missing from it shows its raw name. Codes in files, commands and `hc send` addresses stay short.
- **Space:** `‹` shrinks the building to a list of floors (`›` brings it back); `✕` closes the floor panel, and
  clicking any floor reopens it. To start that way, add `"slim": true` or `"closed": true` to the layout's props.
- **Tokens today:** per floor, input plus output of that floor's factory agents; cache reads are totalled apart.
- **Floor:** desks are shuffled each time the panel starts, and a small team sits in tidy rows and columns spread over the room. Only desks with an agent are labelled. Click a desk to read that agent's conversation as a chat in the right two-thirds of the panel (the floor stays in view on the left; the boss, caretaker and front-desk bubbles open it too): what was said to it, what it wrote and one line per tool call (✗ marks a failed one), newest at the bottom, the last 200 entries of its current session, updating while open. The chat opens at the newest message (also when you switch to another agent's chat; the scroll position is not remembered). A new message keeps the view down only if you were at the bottom; scrolled up to read, the view stays and a **New messages** button appears to jump down. A **Now bar** at the top shows the agent and floor, its status (the same as its desk), its task label and the tool it is running with the time it has run, counting up until the result arrives. A waiting agent's bar says what for: **Answer** opens a reported question, **Terminal** a permission prompt. Text in the chat can be selected and copied (the panel's text view, so no Copy buttons are needed); a file a message or tool line names, relative to the agent's folder or absolute, is a link when the file exists (plain text when it does not; the panel links only full paths, and `report.py` refuses once a relative path that is no file here, asking for the full path) and opens in the machine's editor, or its viewer for a picture or PDF. Nothing is cut below 20000 characters: long lines wrap, and a tool's result shows its first 3 lines with **Show all (n more lines)** (at most 200 lines; at most 20 open results are drawn at once, more say "Hide some"). Messages show as written, not as formatted markdown. Thinking is not shown. **Terminal** there opens its terminal, and so does a desk showing a permission prompt, which can only be answered there. Click a bubble to open the chat, or the terminal at a permission prompt (✕ closes the terminal; the agent keeps
  running). The chat is read from Claude Code's own session file and also kept on this machine only, in `factory/state/<floor>/chat/<agent>/` (gitignored, never exported or published, tool lines and results with any GitHub token taken out), so it still shows after `/clear`; entries not written to for 30 days (`CHAT_KEEP_DAYS` sets it) are removed. Under the chat, a box and **Send** type to that agent (through `factory/desk.py type`; line breaks become spaces). Nothing is sent while the agent shows a permission prompt or other dialog, because the Enter would answer it: the text stays and the chat says why. A failed send keeps the text too. Each agent keeps its own draft until sent. What was sent shows as "sent, not yet seen" until the transcript has it; nothing is resent by itself. These messages are not listed under YOUR MESSAGES. "Keep" turns it into a tab, and closing that tab ends the agent.
- **Needs you:** (a row opens that agent's chat, or its terminal at a permission prompt) permission prompts first, then questions agents reported, ranked as the front desk asks them (switched-on floors, then most critical). **Needs support:** agents that reported blocked. The front desk's open question box is not listed: its questions are already there.
  Needs you stays in place under the message box, with a long list scrolling inside it; everything below it (needs support,
  your to-do, your messages, tickets, notes, tokens) scrolls on its own.
- **Your to-do:** what only you can do (log in, open a PR). Agents add items with `report.py --todo "what | why | numbered steps | done when"`
  (files they name are written in full and must exist; sending one again rewords it;
  a new one naming the same branch, pull request or issue as an open one is refused once, so the old one is dropped
  rather than left to disagree with it);
  **Later** on a question (or "Later (my to-do)" in the Claude app) parks it there with steps and a "done when", and a question that is plainly a
  task ("Set up …", "Open a PR …", "Done / Not yet") is sent back to be written up as one. Questions have **Copy** and **Copy link** too. Nothing listed is asked again.
  Click an item to read it, **Done** tells whoever left it (see Undo below), **Message** writes to them and keeps it listed, **Copy** and **Copy link** put its text or first link on the clipboard. A text file or picture it names (in `factory/`, `docs/` or `design/`) shows as a link: click it to open it.
- **Inbox:** pick a floor, type, press Enter. This box and the answer box wrap and grow to 8 lines; Shift+Enter starts a new line, and line breaks reach the agent as typed. While the box holds text, clicking a floor shows it but does not change who you are writing to; the floor buttons above the box do. Saved to `factory/inbox/<floor>/`; a running manager is told. It passes
  ideas to the analyst, who drafts a ticket beside them, and acts on directions.
- **Queued messages:** every message or answer you send from the panel is queued by default (`queue_panel` in `factory/my/budget.json`, default true; `false` sends at once unless the floor is off or usage is over the limit setting `hold_over`, default 75%). It is saved and shown in Your messages as QUEUED with its age, and no agent is woken. The timer sends it on its next minute, once the floor is on and usage is under the setting; everything queued for one agent goes as one message, in send order, each with its age, and a failed delivery leaves all queued; **Send now** (or `herdr-app do factory.send-now-<n>`) sends it at once. The inbox **SEND** and the answer dialog's send button show the pressed and working states like every other button; `herdr-app do factory.inbox-send [text]` (types the text, if given, then presses SEND) and `factory.answer-send` press them. An agent's own `hc send` to another agent is held the same way while usage is at or over the setting (the guard stores it and tells the sender "Not an error ... held"); they are released in send order. **Send later (snailmail, UX-064):** beside the floor message box's SEND and the answer dialog's send button is a `✉ Send later` toggle (under the button) (remembered per box type while the panel is open). While on, the button reads `HOLD FOR LATER` / `Hold for later`, a line says `Will be held in the mailbox, not delivered now`, and the message is held whatever the floor and the limit, shown as `✉ QUEUED` in Your messages until the timer or **Send now** delivers it. The `--hold` flag on the `post` and answer commands of `desk.py` does the same; `herdr-app do factory.later-floor` / `factory.later-answer` press the toggles. The chat box has no toggle yet. Never held: `TASK CI`, `FIX`, `HUMAN DIRECTION`, and anything to the building manager or caretaker.
- **Cancel or follow up on a queued message:** in Your messages a queued message has `Cancel` and `Follow up` beside Send now. Cancel stops it for good: the timer and Send now never deliver it, the file stays as a record (`status: cancelled`), and `Undo` for 10 seconds puts it back as queued. Follow up opens the box to the same recipient with the queued message quoted; it is a new message (the queued one is not edited), and Send later keeps it queued too. Commands: `herdr-app do factory.cancel-held-<n>`, `factory.undo-cancel`, `factory.follow-held-<n>`.
- **Your messages:** what you answered or sent from the panel, or typed straight into a manager in the Claude app or a terminal (the `factory/note.sh` hook saves it like an inbox note and lists the floor's open questions and to-dos, so the manager closes the ones you answered), listed above your to-do. When an agent's report names one
  (its `--re` option), it is marked REPLIED and its floor carries a count (sign, side list and the inbox's floor buttons).
  Click a message to read it and its reply in full (markdown; it scrolls, the text can be selected and copied, and a file
  the reply names under `factory/`, `docs/` or `design/` opens on a click; a long single-line reply is refused by `report.py`); opening a message does not change it: **Mark as read** (`herdr-app do factory.reader-seen` presses it in the open dialog; or sending a reply to it) removes it and its badge (`herdr-app do factory.open-message-<n>` opens the n-th message, from 1), **Close** changes
  nothing; a message with no reply yet stays listed. **Mark all as read** in the list's heading removes every replied message; those still unanswered stay. A report that names no message marks nothing; an agent's report that leaves one of your messages to it
  unnamed is refused once, as a reminder. After 15 minutes with no reply it shows WAITING (`◌` on its
  floor) and the timer asks the floor's manager once to review it: answer it, nudge the agent, or close it as "no answer needed"; **Stop waiting** removes that marker for good and keeps the message. The panel cannot tell whether an agent has
  read it.
  Once a message has a reply, its reading dialog gets a box and **Send reply** (`herdr-app do factory.reply-send [text]`). The reply goes to the agent the message was sent to, or that floor's manager if it cannot be reached (`desk.py followup`); the inbox file holds your earlier message, the agent's reply and your new text. The new message is listed under YOUR MESSAGES and the dialog closes. If nobody could be reached the dialog stays open with your text and says so. Each message keeps its own typed text while the panel runs.
- **CI:** a floor turns red when its default branch or an open merge request has a failing pipeline (GitLab through
  `glab`, GitHub through `gh`). Support is told about a broken default branch if the floor is running.
- **Usage:** under the building: how much of your 5-hour and weekly limits is used, and the work rate (percent of
  the 5-hour limit per hour, over the last half hour).
- **Floor signs and the header:** a floor's sign (and its button in the narrow rail) lists every state that applies, "for you" first, then blocked, CI failing, then working, and leaves out any with a count of 0, for example `2 for you · 1 blocked`; an idle floor says `idle`. The sign's text colour follows the most urgent state. The header shows the total of "for you" over all floors (`3 for you`, or `none for you`); pressing it opens the questions waiting for you as a stack in the answer box, on the one at the top of NEEDS YOU, with `2 of 5`, **Previous** and **Next**. Answering or dismissing one opens the next open one; the box closes after the last (or on **Close**). **Previous** shows an answered one read-only (a dismissed one has **Undo** for a few seconds); one answered elsewhere drops out and the count adjusts. Commands: `factory.stack-prev`, `factory.stack-next` (after `factory.top`).
- **Windows** light by agent state (green working, amber `!` needs you, red `✕` blocked, grey-blue idle). Name tags on a
  floor show while you point at a desk.
- **Stuck agents:** one retrying its connection shows under "Needs support".
![Adding a floor](../screenshots/add-floor.jpg)

- **Floors:** "+ Add floor" takes a name and folder, or passes your words to the building manager. A floor's header
  has "Start floor" or "Restart floor"; restarting leaves busy agents alone.
- **Demo:** try a floor's app on this machine with made-up data. A floor with
  `"demo": {"url": "http://localhost:8082", "script": "factory/my/demo/<id>.sh"}` in `my/floors.json` has a **Demo**
  button: it starts the app, opens it when it answers (the first time can take minutes) and shows the address and
  anything the script printed as `NOTE: …` (the sign-in, say) above the floor. **Demo** again reopens it, **Stop demo**
  ends it. The script is yours: it runs in the floor's checkout, as that checkout is now, and stays in the foreground.
  Give each one a port of its own; a database container it starts stays up after Stop. Output goes to
  `factory/state/demo/<id>.log`. Ask the building manager to write one.
- **Raised hand:** an agent that reported a question and stopped keeps its hand up until the question is closed; clicking its
  bubble opens the question in the answer box, also while its desk shows a permission prompt; with no reported question the bubble opens the agent's chat, whose Terminal button opens the terminal. The terminal is reached only by a **Terminal** button, a permission prompt (a line says why) and the interview; a row in NEEDS YOU or NEEDS SUPPORT without a question opens that agent's chat. Clicking the desk itself always opens the chat. `herdr-app do factory.bubble-<agent name>` presses that bubble.
- **Tickets / Board:** the header's **Tickets** button and a floor's **Board** button open the same screen for the floor you are looking at (the picker at its top also has **All floors**, each row then marked with its floor). It has three views. **Workflow**: one lane per status (Idea, Refine, Ready, Doing, Review, Check, Human, Done, Later), each with its count; Done and Later start folded; Now and Next tickets carry a tag. **Park as later** on a ticket writes only its `status: later` line by script (no agent message); it is not offered on Doing, Review, Check, Done or Later tickets. A ticket's status shown on its row is in Title Case (the front matter stays lower case). **Backlog**: the open tickets in sections Doing, Now, Next, Backlog and Review, each in `priority:` order; the Backlog section is grouped by the `epic:` (or `group:`) in the front matter, ungrouped last, and every ticket has **Up** and **Down** buttons (not on All floors): in the Backlog they move it one place in its group (the `order:` line), in Now, Next, Doing and Review they swap `priority:` numbers with the neighbour's; a press that cannot move shows why in red. **Docs**: the floor's roadmap, options, product and operations text, one at a time, chosen by a small tab row (a missing file just has no tab), drawn as plain selectable text with headings kept and no links or markdown rendering. **Comment** on a ticket closes the list and opens the message box addressed to that floor's business analyst (its send button reads SEND TO <FLOOR> ANALYST), started with `Comment on <id> (<title>): `; a half-typed message is kept and the start is added below it. Sending is the ordinary send (`desk.py post-ba`): nothing is written to the ticket. A ticket number opens the ticket (**Close** returns). Press a heading to fold it; a heading draws its first 25 rows, **Show all** the rest. The panel runs `factory/reorder.py`, which rewrites only that one front matter line, in the floor's working checkout; the floor commits it. Commands: `herdr-app do factory.tickets` (current floor), `factory.board-<floor>`, `factory.backlog` (Backlog view), `factory.tickets-floor-<floor|all>`, `factory.tickets-view-<workflow|backlog|docs>`, `factory.tickets-doc-<n>`, `factory.tickets-fold-<lane or section>`, `factory.tickets-more-<lane or section>`, `factory.tickets-open-<number>`, `factory.tickets-up-<number>`, `-down-`, `factory.tickets-comment-<number>` and `factory.tickets-park-<number>`. `herdr-app do` answers ok once a command is delivered, so the outcome of the last Up, Down or Park is also written to `factory/state/ticket-move.json` (`ok`, `way`, `id`, `error`); read it after `do`. The list is gathered with the board every five minutes (`state/tickets.json`) and again after a move.
- **Buttons:** every button darkens while it is pressed. A button whose action takes over 300 ms (Start floor, Demo, Pace, Up/Down, Send, Later/Dismiss through the desk) dims and shows `…` until it finishes, ignores a second press meanwhile, and shows a failure in red on the button until the next press. All buttons come from one helper in `factory/mods/factory/main.js`.
- **Drafts:** a floor that lists `CM` in its roles has a **Drafts** button (`herdr-app do factory.drafts` for the floor in view). It lists the community manager's drafts (`state/<floor>/community/`), each with its link and reply; **Send** (`herdr-app do factory.drafts-send-<n>`, n from 1; the first press asks "Confirm send", the second posts, **Cancel** backs out) runs `factory/community.py`, which posts the reply as a comment with the floor's GitHub App token (`app_token` in `factory/my/floors.json`, a `keychain:` or `op://` reference like `gh_token`) and moves the draft to `community/sent/` first (so it cannot post twice); Send posts only the reply that was listed (a draft edited since is refused until Drafts is opened again), and a redirect is never followed. Without the token nothing is posted and the screen says so; the human's own login is never used. Creating the app and its token: `docs/running-agents.md`, *A GitHub App for the community manager's posts* (`community.py check <floor>` tries the token).
- **Version and Changelog:** the header shows the running version (the `VERSION` file, e.g. `v0.34.0`) next to the **Changelog** button, which opens this machine's `CHANGELOG.md` in the panel (**Close** returns); it works offline and always matches what runs. Command: `herdr-app do factory.changelog`. There is no settings page yet, so the header carries it.
- **Reloading the panel:** what you have typed and not sent (message box, answer boxes, chat drafts) is saved to `factory/state/drafts.json` every few seconds and put back when the panel starts; sent or dismissed text is dropped from it. The file is gitignored and stays on this machine. The building manager asks for a reload with `herdr-app do factory.reload`. With every box empty the panel answers `go` at once. Otherwise a bar shows a 30 second countdown with **Not now** (`herdr-app do factory.reload-not-now`); when it ends the drafts are saved and the answer is `go`. **Not now** cancels this reload: the manager asks again after 10 minutes, at most 3 times, then waits until you press the header's **Reload** button (`herdr-app do factory.reload-now`), which saves the drafts and answers `go` at once. The answer is in `factory/state/reload.json`: `answer` (`go`, `counting`, `refused`, `later`, `never`), `at`, `refused` and `again_after` (epoch seconds).
- **Opening a screen from a terminal** (how an agent looks at a UI change): `herdr-app do factory.<screen>-<floor id>`,
  where screen is `floor`, `board`, `history` or `ask` (the floor's first question), then `herdr-app shot x.png`.
  `herdr-app do factory.chat-<agent name>` opens that agent's chat, and `herdr-app do factory.chat-send <text>` types the text
  into the open chat's box and presses Send (it really types to the agent, so QA uses it only on a test agent);
  `herdr-app do factory.test-slow-<ms>` and `factory.test-fail` press a test-only button (no screen shows it) through the shared button helper: read its look with `factory.button-state-test-slow` or `-test-fail` (working after 300 ms, `failed: test failure`, `failed: no reply` after 30 s with `test-slow-35000`)
  `herdr-app do factory.chat-up` scrolls the open chat to its oldest message and `factory.chat-new` presses its New messages button; `factory.chat-tools` (Show tool calls) opens only the newest 5 runs of tool calls and `factory.chat-runs-more` (Show more runs) opens 5 more, and a chat draws at most 150 tool rows in all; `factory.chat-earlier` presses Load earlier (the chat shows the agent's whole history, every session, newest 200 first); `factory.chat-tools` presses the header's Show tool calls (tool calls are folded into one `ran n commands` row per run; `factory.chat-run-<n>` opens or closes the nth run; an open run is one plain line per call (cut at 160 characters, its first 30 calls, `factory.chat-more-<n>` shows the rest) and `factory.chat-call-<i>` presses Show on a call, which draws its command and result, and every chat opens folded); `factory.chat-all` opens every run and presses Show all on every folded result and `factory.chat-link-<n>` presses the nth file link; `factory.inbox-send`, `factory.answer-send` and `factory.chat-send` press their button through the same handler as a click, so `factory.button-state-<button id>` (ids `send`, `dialog-send`, `chat-send`) shows the look; it puts that button's look on the clipboard (`idle`, `pressed`, `working` or `failed: <its red text>`; read it with `pbpaste`); `factory.chat-copy-<n>` copies the nth message's text to the clipboard (then read it with `pbpaste`); `herdr-app do factory.close` closes it. `factory.read-todo-<n>` opens the nth to-do whole in the reading window (the **Read** button), where it scrolls and can be selected and copied; `factory.dismiss-<n>` and `factory.done-<n>` (n counts the cards as drawn, a card waiting on Undo included but not pressable) press Dismiss on the nth card of NEEDS YOU or Done on the nth of YOUR TO-DO, `factory.undo` undoes the latest and `factory.top` presses the header's "for you" total; apart from these and `chat-send`, nothing is sent or changed. The panel runs your own checkout, so this shows merged
  work, not another branch.
- **Top floor:** the building manager's office, showing whether it is working or needs you.
- **Building** (in the same picker) messages the building manager: set up a floor, or send an idea or improvement.
- **Questions:** clicking one opens the whole question (a file it names in `factory/`, `docs/` or `design/` shows as a link that opens it); it shows why it matters, what follows from each choice and the one the asker recommends (green, with "recommended ★" on the right), which is already ticked when it opens (nothing is sent until you press "Send answer"; change the tick if you disagree). Pick one, or several where it says so, or "Other" (which needs your words); add your own words; "Send answer" sends it to whoever asked and closes the question; "Dismiss" closes it and tells the asker no answer is coming.
  **Undo:** Dismiss and Done turn the card's buttons into a slim row in the same place: "Dismissed. 10s" (or "Done. 10s") with an **Undo** button under the pointer. Undo inside 10 seconds brings the card back with its typed text and ticks and the asker is never told; otherwise the row goes, the status line says "Dismissed" or "Done" and it is applied after the 10 seconds. Several can wait at once, each with its own Undo. Restarting the panel inside the window drops the pending action: the item stays open and nothing is sent. Close, Skip and Later are not undoable.
  Each question and to-do message keeps its own typed text and ticks if you close it, until you send or dismiss it (or restart the panel).
  Nothing is typed into an agent that is showing a prompt: the question stays open to send again.
  The front desk's box is closed when a question in it is answered somewhere else.

## Tickets and board
Floors keep one markdown file per ticket in `docs/tickets/` (front matter `id`, `title`, `status`) and a
`docs/roadmap.md`, with diagrams as `mermaid` blocks; a project that has its own format keeps it
(`factory/roles/_tickets.md`, given to a floor's BA and manager). It reads in VS Code, Obsidian, GitHub and GitLab
(VS Code may need a Mermaid preview extension).

Every five minutes the timer runs `factory/board.py`, which uses no tokens. The **Tickets** box in the inbox column
shows the floor you are looking at: doing, todo and done, and what is in hand and next. The **Board** button in the floor's header opens that floor's tickets screen (see Tickets above), with its documents (roadmap, options, product, operations) under Docs; the building shows its backlog, ideas and proposals. Links between them open there with **‹ Back**, web links in the browser. Documents and tickets are read from the main branch as last fetched (updated every five minutes); messages you
sent a floor that are still `new` count as todo (a reply marks yours `replied`); the Building floor reads `factory/tickets/`, and so does a floor with `"backlog": true` in `my/floors.json` besides its own tickets. A floor that keeps
tickets elsewhere sets `"tickets": "<folder>"` in `my/floors.json`.

A floor with `"increments": true` in `my/floors.json` delivers one thing you can try at a time
(`factory/roles/_increments.md`, given to its manager, BA and dev): the roadmap leads with **Now** and how to try it,
only **Next** is refined, and its questions come to you together, with "Take all (recommended)". When Now is done one to-do
asks you to try it, and the **Tickets** box and board show how far it is (`3 of 5`). A restart picks it up.

To send an agent a message later, add `{"at": "2026-01-31T21:00", "to": "<terminal>", "message": "…"}` to the list in
`factory/my/schedule.json` (or ask the building manager). The timer sends it once, so the Mac must be awake.

![A floor's question, answered from the panel](../screenshots/question.jpg)

## How agents report
![The managers' history](../screenshots/history.jpg)

**History:** every floor manager report is kept whole, with its time, in `factory/state/<floor>/history/<day>.md`;
the building manager adds a summary of each finished request with `history.py add building manager done "..."` before it
clears itself. The "History" button (floor header) opens it full screen: newest first, grouped by day, a floor switch
and a search box. Its **Meetings** tab lists the meetings held on that floor as cards: date, floor, topic, who was in the
room, the options and the decision ("No decision yet" while open), read from the meeting files by `factory/meetings.py`.

**The meeting room.** A sign on the building's lawn opens it. While a meeting is on (its file has no decision and was
written in the last 30 minutes) the sign shows a green lamp and the topic, and the members sit at the table; otherwise
the room is empty. Click the room, or "Meetings", for the record.

![The meeting room](../screenshots/meeting-room.jpg)

![Meetings tab](../screenshots/meetings.jpg)

At the times in `my/digest.json` (default 18:00) the timer has the building manager send one push notification with what was reported since the last one (every floor is named; long entries are cut to fit)
(`{"at": ["06:00", "16:00"]}`; `"off"` stops it; only sent when there is news).

Each digest is also kept as an edition of the gazette (`state/gazette.json`, newest 20). An unread edition shows as a
folded paper at the top of the panel's side list and opens like a newspaper: finished work, floors waiting, a few
stories per floor and what needs you. It stays until you press Read, and Minimise folds it away without reading it.
Commands: `herdr-app do factory.gazette`, `gazette-minimise`, `gazette-read`, `gazette-earlier`, `gazette-later`.

Agents keep chat output to a minimum and end each task with `factory/report.py`
(state, result, questions, findings), which writes straight to the panel. The manager is woken only to review
finished work, to unblock someone, or to read an agent that stopped without reporting.
A message for an agent that is showing a prompt is kept and sent once the prompt has gone, so it never answers it.
An agent rewords or combines its listed questions with `report.py --drop "<words>"` and asks again.

**Floor check:** every half hour `factory/health.py` (a script, no tokens) closes questions asking to merge a request
that is already merged or closed, and looks for missing roles or agents, the same thing asked twice, questions over two
days old, failing builds, an agent refused the same thing twice in a day and switched-off floors with questions. The building manager is told only of something new.
