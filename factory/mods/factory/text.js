// The panel's text areas; tested by factory/test_panel.py.

// A text area may add a line break (and indent) at the cursor on the Enter that sends. `was` and `last` are the
// box's two latest values as the panel saw them, `now` and `cursor` what it holds at submit. Returns what it held
// before that break, and where the cursor was, or null when Enter added nothing.
function beforeEnter(was, last, now, cursor) {
  const prev = now === last ? was : last;
  const start = now.lastIndexOf("\n", cursor - 1);
  if (prev === now || start < 0 || !/^\n[ \t]*$/.test(now.slice(start, cursor))) return null;
  const head = now.slice(0, start), tail = now.slice(cursor);
  // the break was typed over nothing, or over a selection that has to come back
  const gone = prev.slice(head.length, prev.length - tail.length);
  if (prev.length < head.length + tail.length || !prev.startsWith(head) || !prev.endsWith(tail) || gone[0] === "\n") return null;
  return { text: prev, at: prev.length - tail.length };
}

// Enter sends, Shift+Enter starts a new line, `typed` gets the text on every change. Returns the way to set the
// box's text from the panel: set_value alone may raise no change, leaving what was seen here out of date.
export function watch(state, typed, send) {
  let was = "", last = "";
  state.on("change", (_e, cx) => { was = last; last = state.value(); typed(last, cx); });
  state.on("submit", (e, cx) => {
    const undo = !e.shift && beforeEnter(was, last, state.value(), state.selected_range().start);
    was = last = state.value();
    if (e.shift) return;
    if (undo) {
      state.set_value(undo.text);
      state.set_selected_range({ start: undo.at, end: undo.at });
      was = last = undo.text;
      typed(last, cx);
    }
    send(cx);
  });
  return (text) => { state.set_value(text); was = last = text; };
}

// `herdr-app do factory.<text>`: which screen to open, or what to press. Nothing else is accepted.
// BL-166: the banner line when the week is full (null when it is not); `reset` is epoch seconds
export function weekBanner(full, reset, held) {
  if (!full) return null;
  return `Week Full: messages wait until ${reset ? new Date(reset * 1000).toLocaleString() : "the reset"} · ${held} held · agents stop after this step`;
}

export function parseCommand(text) {
  if (text === "close") return { close: true };
  if (text === "park-demo") return { parkDemo: true }; // FA-175: show the first floor as parked, or back (display only)
  if (text === "undo") return { undo: true };
  if (text === "chat-up") return { chatScroll: "up" }; // scroll the open chat to its oldest message
  if (text === "chat-fit") return { chatFit: true }; // the chat card's height against the window's
  if (text === "chat-tools") return { chatTools: "all" }; // the header's "Show tool calls" toggle
  const run = text.match(/^chat-run-(\d+)$/); // open or close the nth run of tool calls, counting from 1
  if (run) return { chatTools: Number(run[1]) };
  const call = text.match(/^chat-call-(\d+)$/); // press Show on the nth entry's tool call (its number in the list, from 0)
  if (call) return { chatCall: Number(call[1]) };
  if (text === "chat-runs-more") return { chatRunsMore: true }; // press "Show more runs"
  const more = text.match(/^chat-more-(\d+)$/); // press "Show more calls" on the nth run
  if (more) return { chatMore: Number(more[1]) };
  if (text === "chat-all") return { chatScroll: "all" }; // Show all on every folded tool result
  const cp = text.match(/^chat-copy-(\d+)$/); // copy the nth message of the open chat to the clipboard, counting from 1
  if (cp) return { chatCopy: Number(cp[1]) };
  const cc = text.match(/^copy-command-(\d+)$/); // UX-106: copy the nth command of the open question or to-do, counting from 1
  if (cc) return { copyCommand: Number(cc[1]) };
  const tl = text.match(/^(dialog|reader)-link-(\d+)$/); // UX-165: press the nth link under the open question (dialog) or reading window (reader), counting from 1
  if (tl) return { textLink: Number(tl[2]), in: tl[1] };
  const nth = text.match(/^chat-link-(\d+)$/); // press the nth file link in the open chat, counting from 1
  if (nth) return { chatLink: Number(nth[1]) };
  if (text === "chat-earlier") return { chatEarlier: true }; // press the chat's "Load earlier" button
  const sb = text.match(/^send-button-(.+?)(-analyst)?$/); // the message box's send button: label, width, truncated or not (UX-091)
  if (sb) return { sendButton: { id: sb[1], analyst: !!sb[2] } };
  const bs = text.match(/^button-state-(.+)$/); // a button's look: idle, pressed, working or "failed: <text>", put on the clipboard
  if (bs) return { buttonState: bs[1] };
  const slow = text.match(/^test-slow-(\d+)$/); // test only: a button whose action takes <ms>; `button-state-test-slow` shows its look
  if (slow) return { testButton: { id: "test-slow", ms: Number(slow[1]) } };
  if (text === "test-fail") return { testButton: { id: "test-fail", fail: true } }; // test only: a button whose action fails; `button-state-test-fail`
  if (text === "messages-fold") return { messagesFold: true }; // the Messages heading: fold or open the list (UX-049)
  if (text === "ages-sample") return { agesSample: true }; // demo: questions and to-dos 5m, 3h and 2d old (UX-104)
  if (text === "usage") return { usage: "open" }; // UX-122: the usage pane (disk, 5 hour, week) opens the Usage screen with tokens today
  if (text === "usage-agents") return { usage: "agents" }; // FA-176: the worst agents today (Usage screen)
  const tp = text.match(/^terminal-press(?: (\S+))?$/); // FA-097: press Terminal as the chat's button does (the open chat's agent), or for an address
  if (tp) return { pressTerminal: tp[1] || true };
  const ol = text.match(/^office-layout(?: (copy)| (\S+) (x|y|scale|flip) (\S+))?$/); // UX-157: the office's layout mode; `copy` copies it; `<sprite> <field> <value>` edits it
  if (ol) return { officeLayout: ol[1] ? { copy: true } : ol[2] ? { key: ol[2], field: ol[3], value: ol[4] } : {} };
  if (text === "typing") return { typing: true }; // UX-097: how many desks type now (clipboard)
  if (text === "refresh-time") return { refreshTime: true }; // FA-108: one refresh, timed (ms on the clipboard)
  const fl = text.match(/^flag-line (\S+)$/); // UX-163: the flagged line on a blocked agent's desk
  if (fl) return { flagLine: fl[1] };
  const fs = text.match(/^floor-state (\S+)$/); // FA-105: the reason line on a floor's card (empty when there is none)
  if (fs) return { floorState: fs[1] };
  const db = text.match(/^demo-bar(-select)? (\S+)$/); // UX-144: the demo bar's text on the clipboard, or whether its view is selectable
  if (db) return { demoBar: db[2], select: !!db[1] };
  const ta = text.match(/^(terminal-action|attach-shells) (\S+)$/); // FA-107: what Terminal would run now, or how many attach shells the address has
  if (ta) return { terminalAction: ta[2], count: ta[1] === "attach-shells" };
  const pa = text.match(/^peek-action (\S+)$/); // the action the Terminal button runs for an address, put on the clipboard (nothing opens)
  if (pa) return { peekAction: pa[1] };
  if (text === "usage-back") return { usage: "back" };
  const rd = text.match(/^messages-read-(\d+)$/); // click the nth line of the Messages list, counting from 1
  if (rd) return { messagesRead: Number(rd[1]) };
  if (text === "chat-new") return { chatScroll: "new" }; // press its "New messages" button
  if (text === "tickets") return { tickets: "open" };
  if (/^backlog(-.+)?$/.test(text)) return { tickets: "backlog" }; // the ticket list with its Backlog section open
  const tk = text.match(/^tickets-(fold|more|open|up|down|park|comment|floor|view|doc)-(.+)$/); // a section's fold, the ticket with that number, its Up/Down or Park as later, the floor, the Workflow/Backlog/Docs view, a document's tab
  if (tk) return { tickets: tk[1] === "open" ? "number" : tk[1], id: tk[2] };
  if (text === "press-gazette") return { gazette: "open" }; // press the newspaper item on the building view (UX-083)
  if (text === "gazette-unread") return { gazetteUnread: true }; // 1 or 0 on the clipboard: is the newspaper item showing
  if (text === "gazette") return { gazette: "open" }; // open the newest unread edition of the newspaper (the newest if all are read)
  const gz = text.match(/^gazette-(minimise|read|earlier|later|open)$/); // press Minimise, Mark as read or Earlier editions, or open it from its fold
  if (gz) return { gazette: gz[1] };
  if (text === "reload") return { reload: true }; // the building manager's request to reload the panel
  if (text === "draft-count") return { draftCount: true }; // `<floor>: <n>` per floor with drafts waiting, on the clipboard
  if (text === "finding-count") return { findingCount: true }; // `<floor>: <n>` per floor with convention findings from the last sweep
  if (text === "label-count") return { labelCount: true }; // `<floor>: <n>` per floor whose community manager set labels today, on the clipboard
  if (text === "no-human-gate") return { noGate: true }; // the floors with the human's approval switched off, one per line, on the clipboard
  if (text === "drafts") return { drafts: "open" }; // the community manager's drafts for the floor in view
  const ds = text.match(/^drafts-send-(\d+)$/); // press Send on the nth draft, counting from 1
  if (ds) return { draftsSend: Number(ds[1]) };
  const qaLong = text.match(/^draft-link-(\d+)$/); // press the nth draft's link (the URL goes to the clipboard in a check run)
  if (qaLong) return { draftsLink: Number(qaLong[1]) };
  if (text === "changelog") return { changelog: true }; // press the header's Changelog link
  if (text === "week-full-demo") return { weekFullDemo: true }; // show the "Week full" banner as if the week were full (toggle)
  if (text === "update-check") return { update: "check" }; // press Check for updates
  if (text === "update-now") return { update: "apply" }; // press Update now in the update banner
  if (text === "update-later") return { update: "later" }; // press Later in the update banner
  if (text === "update-undo") return { update: "undo" }; // press Undo update
  if (text === "reload-now") return { reloadNow: true }; // press the Reload button
  if (text === "reload-not-now") return { reloadNotNow: true }; // press Not now in its popup
  if (text === "reload-state") return { reloadState: true }; // `banner: visible|hidden, covered: yes|no` on the clipboard
  const mk = text.match(/^marks-(state|reword|open-first|restart|forget)$/); // UX-094: the NEW/UPDATED marks: counts on the clipboard, reword the first sample question, open the first marked one
  if (mk) return { marks: mk[1] };
  const dg = text.match(/^dialog-(state|clickoff|type(?: (.*))?)$/); // UX-093: the answer dialog: its state on the clipboard, a click outside it, text typed in its box
  if (dg) return { dialog: { op: dg[1].split(" ")[0], text: dg[2] ?? "" } };
  if (text === "stack-prev") return { stack: -1 }; // press Previous in the answer stack
  if (text === "stack-next") return { stack: 1 }; // press Next in the answer stack
  if (text === "remote-fine" || text === "remote-broken") return { remoteDemo: text.slice(7) }; // UX-132: a sample remote floor, reachable or not, in the building view
  const tw = text.match(/^tower-(\d+)(-red)?(?:-seats-(\d+))?$/); // UX-119: draw a demo tower of n floors, CI red or not, m seats each
  if (tw) return { tower: { floors: Math.min(12, Number(tw[1])), red: !!tw[2], seats: Math.min(14, (tw[3] ? Number(tw[3]) : 9)) } };
  if (text === "roof-shot") return { tower: { floors: 3, red: false, seats: 9 } }; // UX-131: the roof on a 3 floor tower (tower-1, tower-9 and -red show the others)
  if (text === "tower-off") return { tower: null };
  if (text === "building") return { building: true }; // the building view: close what is open and clear any demo tower
  if (text === "top") return { top: true }; // the header's "for you" total: open the oldest question
  const act = text.match(/^(dismiss|done|outdated)-(\d+)$/); // the nth card of NEEDS YOU, or of YOUR TO-DO, counting from 1
  if (act) return { act: act[1], n: Number(act[2]) };
  const pl = text.match(/^plan-([A-Za-z]+-\d+)$/); // FA-050: open that ticket's plan in the reading window
  if (pl) return { planOpen: pl[1].toUpperCase() };
  const pc = text.match(/^plan-comment(?: ([\s\S]+))?$/); // type the text in the open plan's comment box
  if (pc) return { planComment: pc[1] || "" };
  if (text === "plan-approve" || text === "plan-changes") return { planPress: text.slice(5) }; // press Approve or Changes
  const rt = text.match(/^read-todo-(\d+)$/); // open the nth to-do in the reading window, counting from 1
  if (rt) return { readTodo: Number(rt[1]) };
  const om = text.match(/^open-message-(\d+)$/); // open the nth message of YOUR MESSAGES in the reading window, counting from 1
  if (om) return { openMessage: Number(om[1]) };
  const esc = text.match(/^escalate-(ask|todo|message)-(\d+)$/); // UX-095: escalate the nth card of NEEDS YOU, YOUR TO-DO or YOUR MESSAGES
  if (esc) return { escalate: { kind: esc[1], n: Number(esc[2]) } };
  const cm = text.match(/^close-message-(\d+)$/); // UX-095: Close the nth message of YOUR MESSAGES
  if (cm) return { closeMessage: Number(cm[1]) };
  const now = text.match(/^send-now-(\d+)$/); // the nth held message in YOUR MESSAGES, counting from 1
  if (now) return { release: Number(now[1]) };
  const ch = text.match(/^cancel-held-(\d+)$/); // cancel the nth held message in YOUR MESSAGES (UX-068)
  if (ch) return { cancelHeld: Number(ch[1]) };
  const fh = text.match(/^follow-held-(\d+)$/); // follow up on the nth held message: opens the box with it quoted
  if (fh) return { followHeld: Number(fh[1]) };
  if (text === "undo-cancel") return { undoCancel: true }; // Undo of the last cancel
  if (text === "reader-end") return { readerEnd: true }; // press End Message in the open waiting message (a second press ends it)
  if (text === "reader-back") return { readerBack: true }; // press Back in the open reading dialog (UX-176)
  if (text === "reader-escalate") return { readerEscalate: true }; // press Escalate to managers in the open reading dialog (twice if already escalated)
  if (text === "reader-seen") return { readerSeen: true }; // press Mark as read in the open reading dialog
  const fr = text.match(/^reply-send(?: ([\s\S]+))?$/); // type the text (if any) in the open message's reply box and press Send reply
  if (fr) return { followSend: fr[1] || "" };
  if (text === "follow-state") return { followState: true }; // clipboard: how much is in the open message's reply box
  const ft = text.match(/^follow-type ([\s\S]+)$/); // fill the open message's reply box without sending
  if (ft) return { followType: ft[1] };
  if (text === "answer-copy" || text === "answer-link") return { answerCopy: text === "answer-copy" ? "text" : "link" }; // press Copy or Copy link in the open answer dialog (UX-124)
  if (text === "answer-outdated") return { answerOutdated: true }; // press Out of date in the open answer dialog (UX-065)
  if (text === "answer-send") return { answerSend: true }; // press Send in the open answer dialog
  const ao = text.match(/^answer-open-(\d+)$/); // open the answer dialog on the nth card of NEEDS YOU (UX-064)
  if (ao) return { answerOpen: Number(ao[1]) };
  if (text === "rail") return { rail: true }; // press the building's ‹ / › button: toggle the slim FLOORS rail (UX-108)
  if (text === "rail-breakroom" || text === "press-break-room-door") return { railBreakroom: true }; // press the rail's Break room door card (UX-108)
  if (text === "rail-storeroom" || text === "press-store-room-door" || text === "storeroom") return { storeroom: "open" }; // the iron door / the store room (UX-149)
  if (text === "hover-store-room-door" || text === "hover-break-room-door") return { hoverDoor: text.slice(6, 11) === "store" ? "door-store" : "door-break" }; // UX-154: show a door's hover label
  if (text === "storeroom-back" || text === "storeroom-count") return { storeroom: text.slice(10) };
  if (text === "storeroom-scroll-end") return { storeroom: "scroll-end" }; // QA: scroll the open cabinet to its last row
  if (text === "storeroom-start") return { storeroom: "start" }; // UX-158: Start agent in the open cabinet
  if (text === "storeroom-stop" || text === "storeroom-terminal" || text === "storeroom-state") return { storeroom: text.slice(10) }; // UX-185: Stop, Open terminal, one `<slug>: running|not running` line per cabinet
  const sn = text.match(/^storeroom-new(?:-(.+))?$/); // make a cabinet (named, or from the box)
  if (sn) return { storeroom: "new", name: sn[1] ? sn[1].replace(/-/g, " ") : "" };
  const sr = text.match(/^storeroom-show-(\d+)$/);
  if (sr) return { storeroom: "show", n: Number(sr[1]) };
  if (text === "breakroom") return { breakroom: "open" }; // the break room (UX-066)
  if (text === "breakroom-back" || text === "breakroom-fit" || text === "breakroom-resting") return { breakroom: text.slice(10) }; // back to the list; `fit` puts what the open item shows on the clipboard
  const qaPins = text.match(/^breakroom-demo-pins(?:-(\d+))?$/); // QA: demo only, n sample starred items (default 55), the first one 3000 characters
  if (qaPins) return { breakroom: "demo-pins", n: Number(qaPins[1] || 55) };
  const dl = text.match(/^storeroom-demo-long(?:-(\d+))?$/); // QA: demo only, a cabinet with a transcript of n lines (default 300), opened
  if (dl) return { storeroom: "demo-long", n: Number(dl[1] || 300) };
  const qaWin = text.match(/^small-window(?:-(off))?$/); // QA: the 705 x 476 window the human uses (width and height caps together)
  if (qaWin) return { smallWindow: qaWin[1] ? "off" : "on" };
  const bl = text.match(/^breakroom-label-(starred|settings|reference|resting)$/); // UX-159: press a label on the break room floor
  if (bl) return { breakroom: "label", name: bl[1] };
  const qaTo = text.match(/^breakroom-scroll-to-(\d+)$/); if (qaTo) return { breakroom: "scroll-end", item: Number(qaTo[1]) };
  if (text === "breakroom-scroll-end") return { breakroom: "scroll-end" }; // UX-164: scroll the open list to its last item
  const bu = text.match(/^breakroom-(unstar|show|link)-(\d+)$/); // the nth pin's Unstar / Open, or the nth reference link
  if (bu) return { breakroom: bu[1], n: Number(bu[2]) };
  const bstar = text.match(/^star-(answer|report)-(\d+)$/); // star the nth answer you sent, or the nth report in the open History
  if (bstar) return { breakroom: "pin", kind: bstar[1], n: Number(bstar[2]) };
  if (text === "notes") return { notes: "open" }; // UX-026: the full manager notes page of the floor in view
  const nf = text.match(/^notes-floor-([\w-]+)$/); // switch the notes page to that floor
  if (nf) return { notes: "floor", floor: nf[1] };
  if (text === "notes-back") return { notes: "back" }; // press Back
  if (text === "settings") return { settings: "open" }; // the Settings screen (UX-041)
  const sf = text.match(/^settings-floor ([\w-]+)$/); // UX-166: press a row of the floor rules table
  if (sf) return { settings: "floor", floor: sf[1] };
  const set = text.match(/^settings-set (\S+) (\S+)$/); // change one setting, e.g. `settings-set floor.lamp.pace fast`; settings.py refuses a bad one
  if (set) return { settings: "set", key: set[1], value: set[2] };
  if (text === "add-floor") return { addFloor: "open" }; // open the Add floor form (UX-126)
  const af = text.match(/^add-(name|path|note) ([\s\S]+)$/); // type into one of its boxes, nothing is pressed
  if (af) return { addField: af[1], text: af[2] };
  if (text === "add-tick") return { addFloor: "tick" }; // press its Start now tick
  if (text === "add-press") return { addFloor: "add" }; // press its Add
  const later = text.match(/^later-(floor|answer)$/); // press the Send later toggle of that box (UX-064)
  if (later) return { later: later[1] };
  const inbox = text.match(/^inbox-send(?: ([\s\S]+))?$/); // type the text (if any) in the inbox box and press SEND
  if (inbox) return { inboxSend: inbox[1] || "" };
  const nt = text.match(/^note-(fail|done) ([\s\S]+)$/); // put a failure or a success on the note line (UX-105)
  if (nt) return { note: nt[1], text: nt[2] };
  if (text === "note-close" || text === "note-state") return { note: text.slice(5) }; // press its × / put its state on the clipboard
  const typed = text.match(/^chat-type ([\s\S]+)$/); // fill the open chat's box without sending
  if (typed) return { chatType: typed[1] };
  const ht = text.match(/^chat-height (min|off|\d+)$/); // shrink the panel to that many px high (min = the smallest, off = the window)
  if (ht) return { chatHeight: ht[1] };
  if (text === "settings-state") return { settings: "state" }; // UX-166: puts `settings: open|closed rules-drawn: <n>` on the clipboard (fails if the page did not draw)
  const pw = text.match(/^panel-width (off|\d+)$/); // UX-162: draw the panel that many px wide (a small window), off = the window
  if (pw) return { panelWidth: pw[1] };
  if (text === "panel-width") return { usage: text };
  const sc = text.match(/^scroll-(building|page|inbox|settings) (top|bottom)$/); // UX-162: scroll a pane of the stacked layout, no mouse needed
  if (sc) return { scrollPane: sc[1], scrollTo: sc[2] };
  if (/^scroll-(building|page|inbox|settings)$/.test(text) || text === "scroll") return { usage: "scroll" };
  if (text === "chat-type" || text === "chat-height" || text === "follow-type") return { usage: text }; // the CLI dropped the argument: say how to give it
  if (text === "chat-add") return { chatAdd: true }; // a fake entry arrives as a refresh would bring it; the view before and after goes on the clipboard
  if (text === "chat-below") return { chatBelow: true }; // the open chat behaves as if a new message arrived below
  if (text.startsWith("chat-send")) {
    const send = text.match(/^chat-send ([\s\S]+)$/);
    return send ? { send: send[1] } : null;
  }
  const m = text.match(/^(floor|board|history|ask|chat|bubble|product|power)-(.+)$/); // power-<floor>: press its Start floor / Restart floor
  return m ? { screen: m[1], id: m[2] } : null;
}

// how long ago a time in seconds was, as `5m`, `3h` or `2d`; nothing without one
export const ageOf = (at, now = Date.now() / 1000) => {
  if (!at) return "";
  const mins = Math.max(0, Math.floor((now - at) / 60));
  return mins < 60 ? `${mins}m` : mins < 1440 ? `${Math.floor(mins / 60)}h` : `${Math.floor(mins / 1440)}d`;
};
// amber once an item has waited over a day
export const stale = (at, now = Date.now() / 1000) => !!at && now - at > 86400;
// The answer stack: the questions waiting when the header's "for you" count was pressed, in the order of NEEDS YOU.
// `at` is the place (in the order it opened) of the one on show. One answered in this sitting stays (done) for Previous;
// one answered elsewhere (no longer in `live`) drops out, and the position is worked out again.
export const stackKey = (f, q) => `${f.id}|${q.from}|${q.text}`;
export const stackOf = (keys) => ({ items: keys.map((key, idx) => ({ key, idx, done: false })), at: 0 });
export function stackView(stack, live) {
  const items = stack.items.filter((i) => i.done || live.includes(i.key));
  const n = items.findIndex((i) => i.idx >= stack.at);
  return { items, n: n < 0 ? items.length - 1 : n };
}
// Previous (-1) or Next (1): the key now on show, or null at the end
export function stackMove(stack, live, dir) {
  const { items, n } = stackView(stack, live);
  const to = items[n + dir];
  if (!to) return null;
  stack.at = to.idx;
  return to.key;
}
// marks one answered; if it was on show, moves to the next open one and returns its key, or null: the box closes
export function stackAnswered(stack, live, key) {
  const it = stack.items.find((i) => i.key === key);
  if (!it) return undefined;
  it.done = true; // first: a held (dismissed) one is no longer live, and must still count as on show
  const { items, n } = stackView(stack, live);
  const onShow = !!items[n] && items[n].key === key;
  if (!onShow) return undefined;
  const next = items.slice(n + 1).find((i) => !i.done);
  if (!next) return null;
  stack.at = next.idx;
  return next.key;
}

// Dismiss and Done wait out an undo window before they act. `hold` starts one, `undo` cancels it, and `expired`
// hands back (and forgets) each that has run out, once: those are the ones to apply.
// Opening a message that has a reply counts it as read: it leaves the list. One with no reply yet stays.
export function afterOpening(sent, m) {
  return m.reply ? sent.filter((x) => x.id !== m.id) : sent;
}

export class Pending {
  constructor(ms) { this.ms = ms; this.items = new Map(); }
  hold(key, item, now) { this.items.set(key, { ...item, due: now + this.ms }); }
  undo(key) { return this.items.delete(key); }
  expired(now, all = false) {
    const out = [];
    for (const [key, p] of [...this.items]) {
      if (!all && p.due > now) continue;
      this.items.delete(key);
      out.push(p);
    }
    return out;
  }
}

// The nth card (1-based) counted over every card as drawn, held ones too, so a command's number is the button's
// number; a held card (its Undo row stands there) cannot be pressed.
export function nth(rows, n, isHeld) {
  const row = rows[n - 1];
  return row && !isHeld(row) ? row : undefined;
}

// The terminals of one floor, each read with `get`. A floor on another machine has its agents behind its `via` (a command
// that runs hc there, as desk.py does), which the host hc knows nothing of. ask(via, args) runs hc with args, through via
// when it is not empty, and returns the parsed JSON.
export async function floorTerminals(floor, ask) {
  const via = floor.machine && floor.via ? floor.via : [];
  const listing = await ask(via, ["ls"]);
  const mine = listing.terminals.filter((t) => {
    if (via.length && !String(t.address || "").startsWith(`${floor.machine}/`)) return false;
    return (t.name || "").startsWith(`${floor.id}-`) || (floor.also || []).includes(t.name);
  });
  return Promise.all(mine.map(async (t) => ({ via, terminal: await ask(via, ["get", t.address || t.name]) })));
}

// FA-108: every call through a floor's via is short, so a lost connection cannot freeze the panel. An ssh via also gets a connect timeout.
export const VIA_TIMEOUT = 5000;
export const viaArgs = (via) => (via[0] === "ssh" ? [via[0], "-o", "ConnectTimeout=3", "-o", "BatchMode=yes", ...via.slice(1)] : via);

// FA-108: read every floor at once. `read(floor)` returns that floor's agents; one that fails or is silent for `ms` is
// marked unreachable and keeps its last good agents (`last`), so one lost node never delays the others.
// Returns { found: { floor id: agents }, unreachable: Set of floor ids }.
// The shell has no global timers (a call to one fails): the panel hands over cx.timer.after, whose handle is
// cancelled with .cancel(). Without it (the tests under node) the global timers are used.
let timerAfter = (ms, fn) => { const h = setTimeout(fn, ms); return { cancel: () => clearTimeout(h) }; };
export const useTimer = (after) => { timerAfter = after; };

export async function readFloors(floors, read, last = {}, ms = VIA_TIMEOUT) {
  const found = {};
  const unreachable = new Set();
  await Promise.all(floors.map(async (floor) => {
    let timer;
    const late = new Promise((_, no) => { timer = timerAfter(ms, () => no(new Error("timeout"))); });
    try { found[floor.id] = await Promise.race([read(floor), late]); } catch { found[floor.id] = last[floor.id] ?? []; unreachable.add(floor.id); } finally { if (timer) timer.cancel(); }
  }));
  return { found, unreachable };
}

// The role of a terminal: its `role` label, else the word after the floor id in its name (alpha-dev2 -> DEV). An agent on
// another machine may carry no labels, and a seat without a role has no name tag and no chat title.
export function agentRole(terminal, floorId) {
  const labelled = String((terminal.labels && terminal.labels.role) || "").toUpperCase(); // UX-148: a node may label it "manager" or "dev": the desks are MGR, DEV
  if (labelled) return labelled === "MANAGER" ? "MGR" : labelled;
  const rest = String(terminal.name || "").startsWith(`${floorId}-`) ? terminal.name.slice(floorId.length + 1) : String(terminal.name || "");
  const role = rest.replace(/\d+$/, "").toUpperCase();
  return role === "MANAGER" ? "MGR" : role || "AGENT"; // the manager's desk is MGR
}

// The desks of a floor: the roles it lists, then one more for each live agent no listed desk takes (an agent on another
// machine whose floor lists fewer roles than it runs), so every agent has a seat. seats() in main.js matches the same way.
export function seatRoles(listed, agents, floorId) {
  const taken = new Set();
  const out = [...listed];
  for (const a of agents) {
    const mine = listed.findIndex((l, i) => !taken.has(i) && (a.name === `${floorId}-${l.toLowerCase()}` || (a.role === l.replace(/\d+$/, "") && !/-[a-z]+\d+$/.test(a.name || ""))));
    if (mine >= 0) { taken.add(mine); continue; }
    out.push(`${a.role}${(String(a.name || "").match(/(\d+)$/) || ["", ""])[1]}`);
  }
  return out;
}

// How to show a terminal: the panel peeks a local one; one on a machine (address machine/tN) is not known to the host, so it
// opens in a tab running the floor's hc through its `via`.
// A live attach needs a terminal, which the via (also used for non-interactive reads) does not ask for: add it here only.
function withTerminal(via) {
  const has = (a) => a.some((x) => /^-[a-zA-Z]*t/.test(x) && !x.startsWith("--"));
  if (has(via)) return via;
  if (via[0] === "docker" && via[1] === "exec") return [...via.slice(0, 2), "-it", ...via.slice(2)];
  if (via[0] === "ssh") return [via[0], "-t", ...via.slice(1)];
  return via;
}

export function peekAction(address, floors) {
  const floor = String(address).indexOf("/") > 0 ? floors.find((f) => f.machine && f.via && f.via.length && String(address).startsWith(`${f.machine}/`)) : null;
  // the panel is an app without the shell's PATH, so docker and ssh are looked for in their usual places too (FA-087)
  // FA-107: the shell is labelled attach=<address> so a second press finds it, and ends itself when the attach ends: the host
  // keeps a login shell running after its command, which piled up one per press
  const path = 'PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin"';
  const found = `${path}; hc label "$HC_TERMINAL_ID" "attach=${String(address).replace(/[^\w./-]/g, "")}" >/dev/null 2>&1; "$@"; hc kill "$HC_TERMINAL_ID"`;
  return floor ? ["terminal.open", { argv: ["sh", "-c", found, "sh", ...withTerminal(floor.via), "hc", "attach", address], place: "tab" }] : ["terminal.peek", { terminal: address }];
}

// FA-107: what Terminal runs, given the attach shells already open for the address (`shells`, host terminals labelled
// attach=<address>). One open shell is peeked over the panel like a local agent's; a press never opens a second.
export function terminalAction(address, floors, shells = []) {
  const action = peekAction(address, floors);
  if (action[0] !== "terminal.open" || !shells.length) return action;
  return ["terminal.peek", { terminal: shells[0].address }];
}

// FA-118: opens a machine floor's attach shell and checks one appeared (`shells()` lists the host's attach shells for the
// address). None within `tries` polls: open again once; still none: say so, so a press never fails silently.
export const pause = (ms) => new Promise((r) => timerAfter(ms, r));
export async function openAttach(open, shells, wait, tries = 6) {
  for (let attempt = 0; attempt < 2; attempt++) {
    await open();
    for (let i = 0; i < tries; i++) {
      await wait();
      if ((await shells()).length) return { ok: true, why: "" };
    }
  }
  return { ok: false, why: "Terminal: the attach did not open after two tries; check the machine is connected (hc machine ls) and try again" };
}

// FA-105: why a machine floor's agent cannot be reached at all (its machine is not added or not connected), or "". `state` is
// status.js's floorState; only the lines that begin "machine " count, a node that is merely not ready can still be attached to.
export function machineReason(address, floors, state) {
  const a = String(address);
  const floor = a.indexOf("/") > 0 ? floors.find((f) => f.machine && a.startsWith(`${f.machine}/`)) : null;
  const entry = floor && state ? state[floor.id] : null;
  const why = entry && entry.notReady ? entry.notReady : "";
  return why.startsWith("machine ") ? why : "";
}

// Why a Terminal press cannot show the terminal, or "" (FA-097). The panel's `run` gives no answer, so without this a press
// that opened nothing looked like a dead button. `live` is the addresses of the terminals the host runs.
export function peekProblem(address, floors, live) {
  const a = String(address);
  if (peekAction(a, floors)[0] === "terminal.open") return ""; // a machine floor's agent opens through its via
  if (a.indexOf("/") > 0) return `Terminal: ${a} is on another machine and its floor has no via to reach it`;
  return live.includes(a) ? "" : `Terminal: ${a} is not running here any more`;
}

// A floor sign's text: every state that applies, "for you" first, none with a count of 0.
export function signText({ asks = 0, blocked = 0, ci = false, working = 0, staffed = false, why = "", parked = false }) {
  const parts = [];
  if (asks) parts.push(`${asks} for you`);
  if (blocked) parts.push(`${blocked} blocked`);
  if (ci) parts.push("CI failing");
  if (working) parts.push(`${working} working`);
  return parts.length ? parts.join(" · ") : why ? why : staffed ? (parked ? "parked" : "idle") : "empty"; // why: a machine floor's reason it is not ready
}

// An open chat when its transcript is read again: `first` is the first read since it opened, `atBottom` whether the view
// was at the newest message, `grew` whether there are more messages than before. The view jumps down on the first
// read, or while at the bottom; scrolled up it stays and "New messages" shows. `newBelow` is that button's state so far.
export function chatFollow({ first, atBottom, grew, newBelow }) {
  if (first || atBottom) return { jump: true, newBelow: false };
  return { jump: false, newBelow: newBelow || grew };
}

// Where the chat's list sits after a refresh (UX-113): at the end it stays at the end; scrolled up it keeps the same top
// row (moved on by `added` rows put in front of it) and the pixels scrolled into it; an empty list has no place.
export function chatPlace({ atEnd, top, offset, rows, added = 0 }) {
  if (rows <= 0) return { at: "none" };
  if (atEnd) return { at: "end" };
  return { at: "hold", row: Math.min(Math.max(top + added, 0), rows - 1), offset };
}

// A chat message as markdown for a TextView, which is the only text that can be selected and copied. Markdown marks in
// it are escaped so the text shows as written (rendering it is not the aim); a line break stays one. A file the text
// names (`paths`: [{text, path}], those that exist) becomes a link to its full path.
const escapeMark = (s) => s.replace(/[\\`*_{}\[\]<>#|~&]/g, "\\$&");
export function chatMarkdown(text, paths = []) {
  const lines = (t) => escapeMark(t).replace(/^(\s*)(\d+)([.)])/gm, "$1$2\\$3").replace(/^(\s*)([-+=])(?=[\s=-]|$)/gm, "$1\\$2").replace(/\n/g, "  \n");
  const known = new Map(paths.map((p) => [p.text, p.path]));
  if (!known.size) return lines(text);
  const names = [...known.keys()].sort((a, b) => b.length - a.length).map((n) => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const re = new RegExp(`(?<![\\w/.:~-])(${names.join("|")})(?![\\w/]|\\.\\w)`, "g");
  let out = "", at = 0;
  for (let m = re.exec(text); m; m = re.exec(text)) {
    out += lines(text.slice(at, m.index)) + `[${escapeMark(m[1])}](${encodeURI(known.get(m[1]))})`;
    at = m.index + m[1].length;
  }
  return out + lines(text.slice(at));
}

// A tool's result folded to its first `n` lines: { shown, more } where `more` is how many lines are hidden
export function foldLines(text, n) {
  let at = -1, total = 1; // walk the newlines once; a long result is never split into an array of lines
  for (let i = text.indexOf("\n"); i >= 0; i = text.indexOf("\n", i + 1)) { if (total === n) at = i; total++; }
  return at < 0 ? { shown: text, more: 0 } : { shown: text.slice(0, at), more: total - n };
}

// A whole tool result for one TextView: at most `n` lines, the rest named, so a huge result cannot stall a render
export function capLines(text, n) {
  const f = foldLines(text, n);
  return f.more ? `${f.shown}\n… ${f.more} more lines: see the terminal` : text;
}

// Consecutive tool entries are one run: [{ run: false, i } | { run: true, idx, failed, names, title }] in order. The title is
// "ran 4 commands, 1 failed"; the names are the tools in order, the first 3 and then +n.
export function toolRuns(entries) {
  const out = [];
  entries.forEach((e, i) => {
    if (e.kind !== "tool") return out.push({ run: false, i });
    let r = out[out.length - 1];
    if (!(r && r.run)) out.push(r = { run: true, idx: [], failed: 0 });
    r.idx.push(i);
    if (e.failed) r.failed++;
  });
  for (const r of out) {
    if (!r.run) continue;
    const names = r.idx.map((i) => (entries[i].text || "").slice(0, 40).split(" ")[0] || "tool"); // the first word only: a call can be megabytes
    r.names = [...names.slice(0, 3), ...(names.length > 3 ? [`+${names.length - 3}`] : [])].join(", ");
    r.title = `ran ${r.idx.length} command${r.idx.length === 1 ? "" : "s"}${r.failed ? `, ${r.failed} failed` : ""}`;
  }
  return out;
}

// A tool call as one plain line: cut to `max` characters BEFORE any regex, since a call's text can be megabytes
export function callLine(text, max) {
  const line = (text || "").slice(0, max * 3 + 1).replace(/\s+/g, " "); // blanks collapse, so keep room for them
  return line.length > max ? `${line.slice(0, max)}…` : line;
}

// What an open chat draws of its runs of tool calls. `items` is toolRuns' result. A run is open when pressed (`pressed`:
// Set of first-entry numbers) or, with `all`, when it is among the newest `opened` runs; older ones stay one row until
// "Show more runs". An open run draws `perRun` calls (all once in `unlimited`), and the whole chat at most `maxRows`.
// Returns [{ open, idx }] per item (null for a message) and `hidden`, the runs `all` left shut.
export function planRuns(items, { all, pressed, start, opened, perRun, unlimited, maxRows }) {
  const plan = items.map(() => null);
  let rank = 0, left = maxRows, hidden = 0;
  for (let n = items.length - 1; n >= 0; n--) {
    const it = items[n];
    if (!it.run) continue;
    const ranked = rank++ < opened, open = pressed.has(start + it.idx[0]) || (all && ranked);
    if (all && !ranked && !open) hidden++;
    const take = open ? Math.max(0, Math.min(unlimited.has(start + it.idx[0]) ? it.idx.length : perRun, it.idx.length, left)) : 0;
    left -= take;
    plan[n] = { open, idx: it.idx.slice(0, take) };
  }
  return { plan, hidden };
}

// What is typed and not yet sent, as one object: the message box, the answer drafts and the chat drafts. `answers` and
// `chats` are lists of [key, value]. Empty things are left out, so a file with nothing in it means nothing to lose.
export function draftsOf({ message = "", answers = [], chats = [], replies = [] }) {
  return {
    message: message.trim() ? message : "",
    answers: answers.filter(([, d]) => d && ((d.reply || "").trim() || (d.picked || []).length)),
    chats: chats.filter(([, t]) => (t || "").trim()),
    replies: replies.filter(([, t]) => (t || "").trim()),
  };
}
export const hasDrafts = (d) => !!(d.message || d.answers.length || d.chats.length || d.replies.length);

// The reload banner is drawn last, as an absolute overlay at the top, so no view can cover it.
export const reloadState = (due) => `banner: ${due !== null ? "visible" : "hidden"}, covered: no`;

// A request to reload the panel. It never goes ahead at once (only the Reload button does): a countdown runs that Not now cancels.
// Cancelled, the manager may ask again after `waitMs`, up to `max` times; after that it waits for a press of Reload.
export class ReloadAsk {
  constructor(countMs = 30000, waitMs = 600000, max = 3) { Object.assign(this, { countMs, waitMs, max, refused: 0, due: null, notBefore: 0 }); }
  // "go" (reload now), "counting" (popup on), "later" (refused lately: ask after notBefore) or "never" (waits for Reload)
  request(now) {
    if (this.due !== null) return "counting";
    if (this.refused >= this.max) return "never";
    if (now < this.notBefore) return "later";
    this.due = now + this.countMs;
    return "counting";
  }
  left(now) { return this.due === null ? null : Math.max(0, Math.ceil((this.due - now) / 1000)); }
  tick(now) { return this.due !== null && now >= this.due ? "go" : null; }
  notNow(now) { this.due = null; this.refused += 1; this.notBefore = now + this.waitMs; }
  pressed() { this.due = null; this.refused = 0; this.notBefore = 0; } // the Reload button: go ahead, forget refusals
  done() { this.due = null; }
}

// The saved file's text for what is typed, and what a saved text puts back (never over what is already typed)
export const draftsText = (typed) => `${JSON.stringify(typed)}\n`;
export function restoredDrafts(text, { message = "", answers = new Map(), chats = new Map(), replies = new Map() } = {}) {
  const d = JSON.parse(text);
  return {
    message: message || d.message || "",
    answers: new Map([...(d.answers || []), ...answers]),
    chats: new Map([...(d.chats || []), ...chats]),
    replies: new Map([...(d.replies || []), ...replies]),
  };
}

// The choices ticked when a question opens: the ones marked recommended (only the first when one pick is allowed).
export const preselected = (choices, any) => {
  const marked = choices.filter((c) => c.recommended).map((c) => c.label);
  return any ? marked : marked.slice(0, 1);
};

// Who the inbox sends to once the floors are read: the floor already picked, else the Building (never the lowest floor).
export const startTarget = (picked, floorIds) => (floorIds.includes(picked) ? picked : "building");

// The newspaper: the edition to lay open on its own (the newest unread one not offered before), else null.
// Editions come newest first; an edition is offered once, so Minimise keeps it folded until the human opens it.
export const nextEdition = (editions, offered) => editions.find((e) => !e.read && !offered.has(e.id)) || null;

// The gazette page's four columns (UX-161): lines of {floor?, text}; the floor is named only when more than one floor has lines anywhere.
export function pageColumns(pg, nameOf = (f) => f) {
  const coming = pg.coming ?? {};
  const cols = {
    waiting: pg.needs.map((n) => ({ floor: n.floor, text: n.text })),
    shipped: pg.floors.flatMap((b) => b.shipped.map((t) => ({ floor: b.floor, text: t }))),
    doing: pg.floors.flatMap((b) => [...b.doing.map((t) => ({ floor: b.floor, text: t })), ...(b.blocked ? [{ floor: b.floor, text: `Blocked: ${b.blocked}` }] : [])]),
    coming: Object.entries(coming).flatMap(([f, list]) => list.slice(0, 3).map((t) => ({ floor: f, text: t }))),
  };
  const many = new Set([...cols.shipped, ...cols.doing, ...cols.coming].map((l) => l.floor)).size > 1;
  const out = {};
  for (const [k, list] of Object.entries(cols)) out[k] = list.map((l) => ({ ...l, floor: k === "waiting" || many ? nameOf(l.floor) : "" }));
  return out;
}

// The small paper on the building view (UX-161): how many wait for the human and one line per floor with something to say.
export function paperSummary(e, nameOf = (f) => f) {
  const pg = e.page;
  const lines = (pg?.floors ?? []).map((b) => {
    const bits = [b.shipped.length ? `shipped ${b.shipped.length}` : "", b.blocked ? "blocked 1" : ""].filter(Boolean);
    return bits.length ? `${nameOf(b.floor)}: ${bits.join(", ")}` : "";
  }).filter(Boolean);
  return { waiting: pg ? pg.needs.length : (e.waiting ?? 0), lines };
}

// Editions as just read from the file, with any the human marked read since still shown read. An id is forgotten
// once the file agrees, so a refresh that began before the press cannot bring the paper back.
export function withRead(editions, ids) {
  return editions.map((e) => {
    if (!ids.has(e.id)) return e;
    if (e.read) { ids.delete(e.id); return e; }
    return { ...e, read: true };
  });
}

// The side-column fold: the newest unread edition and how many older ones are unread too, or null when all are read.
export function foldOf(editions) {
  const unread = editions.filter((e) => !e.read);
  return unread.length ? { edition: unread[0], older: unread.length - 1 } : null;
}

// "Edition 2 of today · covers 06:00 to 16:00", or the day when it is not today
// "2026-12-10" as "Thursday 10 December", read as parts so the time zone cannot shift the day
export const dayName = (day) => {
  const [y, m, d] = String(day).split("-").map(Number);
  if (!y || !m || !d) return String(day);
  const wd = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][new Date(y, m - 1, d).getDay()];
  return `${wd} ${d} ${["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][m - 1]}`;
};
export const editionLine = (e, today) => `Edition ${e.number || 1}${e.day === today ? " of today" : ` of ${dayName(e.day)}`} · covers ${(e.since || "").slice(-5)} to ${e.at}`;

// One line of prose for the newspaper: list markers stripped, folded to one line, cut to `n` characters (editions already kept may hold raw markdown)
export function tidy(text, n) {
  const t = String(text == null ? "" : text).split("\n").map((l) => l.replace(/^\s*(?:[-*+]|\d+[.)]|#+)\s+/, "")).join(" ").replace(/\s+/g, " ").replace(/^[-*+\s]+/, "").trim();
  return t.length <= n ? t : t.slice(0, n - 1).trimEnd() + "…";
}

// a document as plain lines, headings kept (no markdown rendering): [{ level, text }], level 0 for body text, 1 to 6 for a
// heading, and an empty text for a blank line (several in a row make one)
export function plainLines(text) {
  const out = [];
  for (const raw of String(text == null ? "" : text).replace(/\r/g, "").split("\n")) {
    const h = raw.match(/^(#{1,6})\s+(.*)$/);
    const line = h ? { level: h[1].length, text: h[2].trim() } : { level: 0, text: raw.replace(/\s+$/, "") };
    if (!line.text && (!out.length || !out[out.length - 1].text)) continue;
    out.push(line);
  }
  while (out.length && !out[out.length - 1].text) out.pop();
  return out;
}

// The file a text names, as a path the panel may open: only a full path under the repository's factory/, design/ or
// docs/ folder. A relative path is plain text (it may be no file at all, and opens "null"); report.py writes the
// ones that exist in full.
export function resolveFile(text, root) {
  const found = text.match(/\/(?:[\w.-]+\/)*(?:factory|design|docs)\/[\w./-]+\.(?:md|txt|png|jpe?g)\b/);
  const path = found ? found[0] : null;
  if (!path || path.includes("..")) return null;
  return [`${root}/factory/`, `${root}/design/`, `${root}/docs/`].some((d) => path.startsWith(d)) ? path : null;
}

// UX-165: every web address and every openable file path in a text, in order, without repeats. A file is a full path
// resolveFile allows; one outside the allowed folders is not returned.
export function linksIn(text, root) {
  const found = [];
  const seen = new Set();
  const re = /https?:\/\/[^\s|'")\]>]+|\/(?:[\w.-]+\/)*(?:factory|design|docs)\/[\w./-]+\.(?:md|txt|png|jpe?g)\b/g;
  for (const m of String(text ?? "").matchAll(re)) {
    const web = /^https?:/.test(m[0]);
    const target = web ? m[0].replace(/[.,?:;!]+$/, "") : m[0];
    if (!web && !resolveFile(target, root)) continue;
    // a path inside a web address is part of the address
    if (!web && found.some((f) => f.web && m.index < f.end && m.index >= f.start)) continue;
    if (seen.has(target)) continue;
    seen.add(target);
    found.push({ kind: web ? "url" : "file", target, web, start: m.index, end: m.index + m[0].length });
  }
  return found.map(({ kind, target }) => ({ kind, target }));
}

// the text a break room item draws when opened: all of it, in a reading view that scrolls (UX-109)
export const shownOf = (text = "") => text;
// the reply kept in a starred answer, as the reader shows it (without the "floor: " lead)
export const pinReply = (p) => (p.reply || "").replace(/^([\w-]+): /, "");
// the whole text of an opened item: the message, then its reply when it has one (UX-110)
export const pinBody = (p) => {
  const say = (t) => t.replace(/\n/g, "  \n");
  return pinReply(p) ? `**You wrote**\n\n${say(shownOf(p.text))}\n\n---\n\n**Reply**\n\n${say(pinReply(p))}` : say(shownOf(p.text));
};
// `breakroom-fit`: which item is open, how long it is, how much is drawn, and whether all of it is
export const breakFit = (n, text = "", shown = "", reply = "") => {
  const drawn = typeof shown === "number" ? shown : shown.length;
  return `open: ${n} length: ${text.length} shown: ${drawn} whole: ${drawn >= text.length ? "yes" : "no"} reply: ${reply ? "yes" : "no"}`;
};

// The panel's one note line (UX-105). A failure stays until closed or replaced; a success clears itself.
export const NOTE_LIFE = 5000;
export const noteFail = (text) => (text ? { text, failed: true, until: 0 } : null);
export const noteDone = (text, now) => (text ? { text, failed: false, until: now + NOTE_LIFE } : null);
// a community draft's item link: only a github.com issue or pull URL, shown as "owner/name #n (issue|pull request)"
// built from the matched parts alone, never from what the item says; anything else is null (not opened)
export const draftLink = (url) => {
  const m = /^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)\/(issues|pull)\/(\d+)\/?$/.exec(String(url == null ? "" : url).trim());
  if (!m || m[1].split("/").some((p) => p === "." || p === "..")) return null;
  return { url: m[0], repo: m[1], number: Number(m[3]), kind: m[2] === "pull" ? "pull request" : "issue", label: `${m[1]} #${m[3]} (${m[2] === "pull" ? "pull request" : "issue"})` };
};

export const noteShown = (n, now) => (n && (n.failed || now < n.until) ? n : null);

// Drafts waiting for Send (UX-112): the Drafts button reads "Drafts (n)", and the clipboard lists "<floor>: <n>" per floor
export const draftsButton = (n) => (n > 0 ? `Drafts (${n})` : "Drafts");
export const noGateFloors = (floors) => (floors || []).filter((f) => f.human_gate === false).map((f) => f.id).join("\n") || "none";
export const labelsLine = (n) => `labels today: ${n || 0}`;
export const findingsLine = (n) => `Convention Findings: ${n || 0}`;
export const draftCounts = (drafts) => Object.entries(drafts || {}).filter(([, n]) => n > 0).map(([f, n]) => `${f}: ${n}`).join("\n") || "none";

// UX-106: the shell commands a question or to-do asks the human to run, in order, each once. Only a `command:` line, a
// fenced block or a code span that starts with a known program and has arguments; plain prose gives none. The panel only
// copies them (never runs them).
const PROGRAMS = "git gh hc make python3 python sh bash zsh cd ls cat npm npx node brew curl open chmod mkdir cp mv rm sudo security op claude docker ssh herdr-app pip pip3 swift xcode-select defaults launchctl kill touch echo export source".split(" ");
const isCommand = (s) => {
  const [head, ...rest] = s.trim().split(/\s+/);
  return rest.length > 0 && (PROGRAMS.includes(head) || /^(\.\/|~\/)[\w./-]+$/.test(head));
};
export function commandsOf(text) {
  const t = String(text == null ? "" : text), found = [];
  const add = (s) => { const c = s.trim(); if (c && isCommand(c) && !found.includes(c)) found.push(c); };
  const spans = [];
  const rest = t.replace(/```[^\n]*\n([\s\S]*?)```/g, (m, body) => { spans.push([t.indexOf(m), body]); return "\n"; });
  const hits = spans.map(([i, body]) => [i, body.trim()]);
  rest.replace(/^\s*command:\s*(.+)$/gim, (m, c, i) => { hits.push([t.indexOf(m), c.trim().replace(/^`+|`+$/g, "")]); return m; });
  rest.replace(/`([^`\n]+)`/g, (m, c) => { hits.push([t.indexOf(m), c]); return m; });
  hits.sort((a, b) => a[0] - b[0]).forEach(([, c]) => add(c));
  return found;
}

// The storey picture: the larger floor (9 windows) when its pictures are on disk, else the original (8 windows, 428x342).
// The large art is 1152x864 with ~170px empty below the floor, drawn at 432x324 (x0.375) and moved by (dx, dy) so its bottom
// corner (art y ~690) sits where the original's bottom does; WINDOWS_LARGE are the measured centres in that placed frame.
// `step` is one storey's height: the corner of the floor above sits on the roof's front corner (art y ~500), (690-500) x 0.375.
export const WINDOWS_SMALL = [[43, 188], [88, 210], [134, 234], [179, 258], [248, 258], [293, 236], [339, 212], [385, 188]];
export const WINDOWS_LARGE = [[94, 244], [119, 256], [145, 269], [170, 283], [196, 295], [236, 292], [265, 277], [296, 262], [325, 247]];
export function storeyPlan(large) {
  return large ? { names: ["storey-large", "storey-large-red"], w: 432, h: 324, dx: -5, dy: 83, step: 71, windows: WINDOWS_LARGE }
    : { names: ["storey", "storey-red"], w: 428, h: 342, dx: 0, dy: 0, step: 112, windows: WINDOWS_SMALL };
}

// A remote floor (one with a `machine`) is drawn as its own slab: FINE when the last `remote.py state` listed terminals for it,
// BROKEN when it did not (or there is no state yet). UX-132. `rem` is that state, `{terminals: [...]}`, or undefined.
export const remoteSlabName = (rem) => rem && Array.isArray(rem.terminals) && rem.terminals.length ? "remote-fine" : "remote-broken";
// The slab pictures (px) are scaled to the storey's body width (277.5) and stand on its base: centred on the body, bottom on the front corner.
export const REMOTE_SLABS = { "remote-fine": [498, 387], "remote-broken": [497, 388] };
// UX-148: the painted window holes of a remote slab, art pixels in the slab picture: centre x, centre y, width, height, left face (5) then
// right face (3). Measured from remote-broken.png (the fine one hides its fourth left hole behind nothing but the same wall); the two
// pictures differ by a pixel. Panes fit these as the storey's fit WINDOW_BOXES.
export const SLAB_WINDOWS = [[36, 211.5, 35, 72], [81.5, 234, 34, 73], [127.5, 258, 35, 73], [173, 280, 35, 73], [219, 304, 35, 73],
  [291.5, 299, 40, 77], [345.5, 272.5, 40, 78], [453.5, 217, 38, 77]];
// Where slab window i's pane goes, drawn units from the slab picture's corner (the picture is drawn at 277.5/498).
export function slabPaneBox(i) {
  const [x, y, w, h] = SLAB_WINDOWS[i], k = 277.5 / 498;
  return { x: (x - w / 2) * k, y: (y - h / 2) * k, w: w * k, h: h * k };
}
export function remoteSlabBox(name, storeyX, storeyY) {
  const [pw, ph] = REMOTE_SLABS[name], k = 277.5 / 498;
  const w = pw * k, h = ph * k;
  return { x: storeyX + (208 + 948) / 2 * 0.375 - w / 2, y: storeyY + 690 * 0.375 - h, w, h };
}

// The tower, when the larger pictures are on disk (UX-119). Everything is drawn units (art x 0.375 for the storey). The pieces
// are fitted by their visible body, which is 277.5 wide in all of them: the storey (art 208..948), the roof (its rim) and the foundation (its ground floor). Each upper piece's base sits on the lower one's top
// front corner, so the walls run on between floors.
const TK = 0.375;
// The painted window holes in the storey picture, in art pixels: centre x, centre y, width, height, left face first. Measured from
// the picture by `python3 factory/windows_measure.py`; test_panel.py checks every drawn pane against a fresh measurement.
export const WINDOW_BOXES = [[262.5, 429, 52, 109], [330.5, 463, 52, 109], [398.5, 498, 52, 109], [466, 531.5, 52, 110], [534, 565.5, 53, 110],
  [642.5, 559, 58, 115], [721.5, 519, 58, 115], [801.5, 478.5, 58, 116], [881.5, 438, 58, 115]];
export const WINDOWS_ART = WINDOW_BOXES.map(([x, y]) => [x * TK, y * TK]); // the hole centres, drawn units
// Where window i's pane goes, in drawn units from the storey picture's corner: exactly the hole (centre and size).
export function paneBox(i) {
  const [x, y, w, h] = WINDOW_BOXES[i];
  return { x: (x - w / 2) * TK, y: (y - h / 2) * TK, w: w * TK, h: h * TK };
}
// UX-119: the pane on a window, by the face of the wall it is on (windows 0-4 left, 5-8 right) and the state shown: green working,
// blue idle, yellow needs you, red blocked. A CI-red floor changes its wall picture only, never its panes. Null: leave the bare window.
export const PANE = { working: "green", idle: "blue", needs: "yellow", blocked: "red" };
export function paneOf(i, status) {
  const colour = PANE[status];
  return colour ? `pane-${colour}-${i < 5 ? "l" : "r"}` : null;
}
// The roof's rim tips (art, left tip 272) meet the storey slab's tips (art 298) so no storey top shows at the corners; the roof is
// drawn at one scale (body 277.5 over its rim width 1181, UX-131). The foundation's front corner (art 563) is under the storey's (583), and the
// lowest storey's base bottom (690) is the foundation's slab bottom (393): same corner line, same width, no step.
const ROOF_UP = 8; // UX-143: the roof sits this much higher than its rim tips on the storey tips, so no cornice shows under the rim
const ROOF_NUDGE = 12, ROOF_SCALE = 1.03; // UX-147: the human's fit in the live Building (roof tuner): 12 more up, scaled 1.03 about the roof's centre
const STOREY_TIP = 298, ROOF_TIP = 329, STOREY_CORNER = 583, FOUND_CORNER = 563, FOUND_SLAB = 393, STOREY_BASE = 690, BOSS_EDGE = 523, BOSS_TIP = 298, BOSS_LEFT = 75, BOSS_BODY = 1001, FLOOR_EDGE = 300; // UX-146/UX-175: art rows of the manager storey's lower edge and a floor's slab tip, at the body edge; the manager picture's tip row, left tip and slab width
export function towerPlan(n, X, top, boss = true) { // boss false (UX-131): no ornate Building storey; the roof sits on the top normal storey, storeys[0]
  const STEP = 71.25, BODY = 277.5, LEFT = 78; // storey: body left edge in its picture, wall height, body width
  const RF = BODY / 1181; // the roof (UX-131): its rim is 1181 wide (art), its centre at art x 655, picture 1345x736
  const y0 = top + ROOF_TIP * RF - STOREY_TIP * TK; // the top storey's y: its slab tips under the roof's rim tips
  // the Building's own storey (UX-175: storey-manager, 1152x864 art, slab 1001 wide from x 75): its slab as wide as a floor's (740), its height
  // scaled up by 1/0.92 so the picture is squashed 8% in width (its roof edges rise 24 degrees, a floor's 27), its slab tip (art 298) on the
  // storey's tip (298) under the roof
  const BOSS_SQUASH = 0.92, BOSS_SX = 740 / BOSS_BODY, BOSS_SY = BOSS_SX / BOSS_SQUASH;
  const bossBox = { x: -LEFT + (208 - BOSS_LEFT * BOSS_SX) * TK + X, y: (STOREY_TIP - BOSS_TIP * BOSS_SY) * TK, w: 1152 * BOSS_SX * TK, h: 864 * BOSS_SY * TK };
  // UX-146: the ornate storey's lower edge (art 445 at its body edge) is not a wall high, so the first floor sits up under it, its slab
  // tip (art 300 at the body edge) on that edge, and no sky shows between them; every floor after keeps one step. One constant, any count.
  const drop = boss && n > 1 ? bossBox.y + BOSS_EDGE * BOSS_SY * TK - FLOOR_EDGE * TK : STEP;
  const storeys = Array.from({ length: n }, (_, j) => ({ x: X - LEFT, y: y0 + (j === 0 ? 0 : drop + STEP * (j - 1)) }));
  const base = (n ? storeys[n - 1].y : y0) + STOREY_BASE * TK; // the lowest base front corner (n 0: the top storey's spot)
  const pieces = {
    roof: { x: X + BODY / 2 - 655 * RF - 1345 * RF * (ROOF_SCALE - 1) / 2, y: top - ROOF_UP - ROOF_NUDGE, w: 1345 * RF * ROOF_SCALE, h: 736 * RF * ROOF_SCALE },
    foundation: { x: X - LEFT + (STOREY_CORNER - FOUND_CORNER) * TK, y: base - FOUND_SLAB * TK, w: 1104 * TK, h: 680 * TK },
  };
  return { storeys, size: { w: 1152 * TK, h: 864 * TK }, pieces, boss: bossBox, step: STEP, bodyLeft: LEFT, bodyW: BODY, total: pieces.foundation.y + pieces.foundation.h + 8 };
}

// UX-143: the click rows of the Building view, from the same plan the drawing uses: row i covers storey i of `tower` (storey 0 the
// Building's own) from the roof/previous row down to the next, centred on the painted panes; the last runs to the base. Edges in scene units.
export function hitRows(tower) {
  const top = Math.min(...WINDOW_BOXES.map(([, y, , h]) => y - h / 2)), bot = Math.max(...WINDOW_BOXES.map(([, y, , h]) => y + h / 2));
  const mid = (top + bot) / 2 * TK, edges = tower.storeys.map((s) => s.y + mid - tower.step / 2); // a storey's box starts half a step above its pane centre
  const last = tower.storeys.length - 1;
  return tower.storeys.map((s, i) => ({
    top: i === 0 ? tower.pieces.roof.y : edges[i],
    bottom: i === last ? s.y + STOREY_BASE * TK : edges[i + 1],
  }));
}

// the update banner's content from factory/state/update.json: the offered update unless that version was skipped, else null
export function updateOffer(state) {
  const a = state && state.available;
  if (!a || !a.version) return null;
  const key = (v) => String(v).replace(/^v/, "").split(".").map(Number);
  const older = (x, y) => { for (let i = 0; i < 3; i++) { const p = x[i] || 0, q = y[i] || 0; if (p !== q) return p < q; } return true; };
  if (state.skipped && older(key(a.version), key(state.skipped))) return null;
  return a;
}

// UX-144: the lines of the bar above a floor while its demo runs: what it says, then each NOTE on a line of its own (one
// password can be selected alone). The panel draws them as selectable text and copies exactly `lines.join("\n")`.
export function demoBarLines(floorId, app) {
  if (!app || app.status === "stopped") return null;
  const said = app.status === "starting" ? "Demo starting; it opens when ready" : app.status === "up" ? `Demo up at ${app.url}` : `Demo failed: see factory/state/demo/${floorId}.log`;
  return [said, ...String(app.note || "").split("\n").filter(Boolean)];
}

// UX-144: the bar's text as html: every character shown as written (a password may hold `_`, `*` or `<`), one paragraph, so no gap between the lines.
export function barHtml(lines) {
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return `<p>${lines.map(esc).join("<br>")}</p>`;
}

// UX-097: the typing developer. Which seats show it (a working, staffed developer), and the frame for a time.
export const TYPING_FRAMES = 15, TYPING_MS = 100;
export const typingSeats = (seats) => seats.map((s) => s.role === "DEV" && !!s.staffed && s.status === "working");
// `seat` shifts each desk a few frames so the developers do not type in step
export const typingFrame = (now, n = TYPING_FRAMES, ms = TYPING_MS, seat = 0) => (Math.floor(now / ms) + seat * 4) % n;

// UX-157: the office layout mode. `layout` is { key: { x, y, scale, flip } }. A value "+5" / "-5" moves by that much, a plain
// number sets it, "toggle" turns flip over. Scale stays at 0.1 or more; a key that is not there changes nothing.
export function layoutEdit(layout, key, field, value) {
  const cur = layout[key];
  if (!cur) return layout;
  const next = { ...cur };
  if (field === "flip") next.flip = value === "toggle" ? !cur.flip : value === "true";
  else {
    const n = Number(value);
    if (Number.isNaN(n)) return layout;
    const v = /^[+-]/.test(value) ? cur[field] + n : n;
    next[field] = Math.round((field === "scale" ? Math.max(0.1, v) : v) * 100) / 100;
  }
  return { ...layout, [key]: next };
}
// the plain JS object "Copy layout" puts on the clipboard, one line a sprite
export const layoutText = (layout) => `{\n${Object.entries(layout).map(([k, v]) => `  ${k}: { x: ${v.x}, y: ${v.y}, scale: ${v.scale}, flip: ${v.flip} },`).join("\n")}\n}`;

// UX-157 step 2: the office as the human laid it out (copied from the layout mode). Boss desk mirrored.
export const OFFICE_LAYOUT = {
  room: { x: 0, y: 24, scale: 1, flip: false },
  boss: { x: 253, y: 282, scale: 1.05, flip: true },
  care: { x: 299, y: 162, scale: 1, flip: false },
  desk: { x: 403, y: 223, scale: 1, flip: false },
  bank: { x: 504, y: 289, scale: 1, flip: false },
};
// a sprite's box (left, top, w, h) once a layout entry has placed and scaled it
export const layoutBox = (box, v) => ({ left: v.x, top: v.y, w: box.w * v.scale, h: box.h * v.scale });

// UX-162: below NARROW_W px the panel stacks its building, floor and inbox in one column that scrolls, and the header wraps.
// A pure function of the window width (one place decides, so every part agrees).
export const NARROW_W = 900;
export const isNarrow = (width) => Number(width) > 0 && Number(width) < NARROW_W;

// UX-162: the building drawing's scale. Wide: fitted to the pane's width and height. Narrow (scroll): fitted to the width only, so
// every floor card stays readable and the pane scrolls (never below a readable 0.6).
export const buildingScale = (w, h, width, total, scroll) =>
  scroll ? Math.max(0.6, Math.min(1.1, (w - 8) / width)) : Math.max(0.2, Math.min(1.1, (w - 8) / width, (h - 8) / total));

// UX-094: what is new or changed since you last opened it. `seen` maps an item's id to a hash of the text you last saw.
export function textHash(s) {
  let h = 5381;
  for (const c of String(s)) h = ((h * 33) ^ c.codePointAt(0)) >>> 0;
  return h.toString(36);
}

// items: [{ id, text }] -> Map id -> "new" (never opened) | "updated" (opened, text since changed); seen unread (null): none marked
export function marksOf(items, seen) {
  const out = new Map();
  if (!seen) return out;
  for (const { id, text } of items) {
    if (!id) continue;
    if (!(id in seen)) out.set(id, "new");
    else if (seen[id] !== textHash(text)) out.set(id, "updated");
  }
  return out;
}

export function seenAfter(seen, id, text) {
  return { ...(seen ?? {}), [id]: textHash(text) };
}

export function seenText(seen) {
  return JSON.stringify(Object.fromEntries(Object.entries(seen ?? {}).slice(-500)));
}

export function seenParse(text) {
  try { const s = JSON.parse(text); return s && typeof s === "object" && !Array.isArray(s) ? s : {}; } catch { return {}; }
}

// The reading window's button row (UX-174), left to right: Back, End Message (a waiting message only, apart), the quiet
// message actions, then the one solid Send Reply. Plain data so the labels and the enabled state can be tested.
export function readerButtons({ todo = false, plan = false, reply = false, waiting = false, typed = "", starred = false, escalated = false, escalateAsk = false, endAsk = false } = {}) {
  const row = [{ id: "reader-close", label: "Back", kind: "leave" }];
  if (!todo && !plan && waiting) row.push({ id: "reader-stop", label: endAsk ? "End It?" : "End Message", kind: "end", red: !!endAsk, apart: true });
  if (!todo && !plan && reply) row.push({ id: "reader-seen", label: "Mark As Read", kind: "message" });
  if (!todo) row.push({ id: "reader-star", label: starred ? "★ Starred" : "☆ Star", kind: "message" });
  if (!plan) row.push({ id: "reader-escalate", label: escalateAsk ? "Send Again?" : escalated ? "Escalated" : "Escalate to managers", kind: "alert" });
  if (!todo && !plan && reply) row.push({ id: "reader-send", label: "Send Reply", kind: "primary", disabled: !String(typed).trim() });
  return row;
}
