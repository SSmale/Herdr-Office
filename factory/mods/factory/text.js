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
export function parseCommand(text) {
  if (text === "close") return { close: true };
  if (text === "undo") return { undo: true };
  if (text === "chat-up") return { chatScroll: "up" }; // scroll the open chat to its oldest message
  if (text === "chat-new") return { chatScroll: "new" }; // press its "New messages" button
  if (text === "top") return { top: true }; // the header's "for you" total: open the oldest question
  const act = text.match(/^(dismiss|done)-(\d+)$/); // the nth card of NEEDS YOU, or of YOUR TO-DO, counting from 1
  if (act) return { act: act[1], n: Number(act[2]) };
  const now = text.match(/^send-now-(\d+)$/); // the nth held message in YOUR MESSAGES, counting from 1
  if (now) return { release: Number(now[1]) };
  if (text.startsWith("chat-send")) {
    const send = text.match(/^chat-send ([\s\S]+)$/);
    return send ? { send: send[1] } : null;
  }
  const m = text.match(/^(floor|board|history|ask|chat|bubble)-(.+)$/);
  return m ? { screen: m[1], id: m[2] } : null;
}

// Dismiss and Done wait out an undo window before they act. `hold` starts one, `undo` cancels it, and `expired`
// hands back (and forgets) each that has run out, once: those are the ones to apply.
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

// A floor sign's text: every state that applies, "for you" first, none with a count of 0.
export function signText({ asks = 0, blocked = 0, ci = false, working = 0, staffed = false }) {
  const parts = [];
  if (asks) parts.push(`${asks} for you`);
  if (blocked) parts.push(`${blocked} blocked`);
  if (ci) parts.push("CI failing");
  if (working) parts.push(`${working} working`);
  return parts.length ? parts.join(" · ") : staffed ? "idle" : "empty";
}

// An open chat when its transcript is read again: `first` is the first read since it opened, `atBottom` whether the view
// was at the newest message, `grew` whether there are more messages than before. The view jumps down on the first
// read, or while at the bottom; scrolled up it stays and "New messages" shows. `newBelow` is that button's state so far.
export function chatFollow({ first, atBottom, grew, newBelow }) {
  if (first || atBottom) return { jump: true, newBelow: false };
  return { jump: false, newBelow: newBelow || grew };
}
