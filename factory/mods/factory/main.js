// The software factory: building overview, selected floor, and inbox with alerts.
// Floors come from factory/my/floors.json; statuses from status.js. props.demo shows sample data.
import { View, div, image } from "gpui-kit";
import { h_flex, v_flex, InputState, Input, TextareaState, Textarea, TextView, Scrollbar, ScrollHandle } from "gpui-base";
import { props, readTextFile, writeTextFile, checking, run, hc, exec, theme, nextCommand, terminals } from "herdr";
import { liveAgents, attachShells, floorState, tokensToday, tokenAgents, startupWeights, buildStatus, ticketBoard, planUsage, questionOrder, managerHistory, meetingRecords, demoStatus, gazetteEditions, markGazetteRead } from "./status.js";
import { DESK, OFFICE, slotPlaces, seatAt, deskBox, hitAreas, bubbleBox } from "./hit.js";
import { pageColumns, paperSummary, useTimer, typingSeats, typingFrame, TYPING_FRAMES, TYPING_MS, WINDOWS_ART, paneOf, paneBox, withRead, dayName, nextEdition, foldOf, editionLine, Pending, nth, ReloadAsk, draftsOf, hasDrafts, draftsText, restoredDrafts, marksOf, seenAfter, seenText, seenParse, parseCommand, ageOf, stale, stackKey, stackOf, stackView, stackMove, stackAnswered, afterOpening, signText, seatRoles, peekAction, terminalAction, peekProblem, openAttach, pause, machineReason, chatFollow, chatMarkdown, foldLines, capLines, tidy, plainLines, callLine, planRuns, toolRuns, watch, readerButtons, remoteSlabName, remoteSlabBox, SLAB_WINDOWS, slabPaneBox, storeyPlan, towerPlan, hitRows, preselected, layoutEdit, layoutText, OFFICE_LAYOUT, layoutBox, startTarget, resolveFile, linksIn, shownOf, pinReply, pinBody, breakFit, noteFail, noteDone, noteShown, draftsButton, draftCounts, isNarrow, buildingScale, labelsLine, findingsLine, noGateFloors, draftLink, weekBanner, commandsOf, updateOffer, reloadState, demoBarLines, barHtml } from "./text.js";

const C = { navy: "#1B3B4B", cream: "#F6F3E7", surface: "#E4E5D5", ink: "#2F2E27", green: "#2F4B3C", red: "#B44532", gold: "#E3A72E", amber: "#8A5600", muted: "#6F6E66", white: "#FFFFFF", pale: "#FBF0D2", mint: "#E2EFDA", rose: "#F6DED8", link: "#1F5FBF" };
// a message's time: today `14:32`, older `2026-12-21 14:32`, in local time; "" when the transcript gave none
function chatTime(at, now = new Date()) {
  const d = new Date(at);
  if (!at || isNaN(d)) return "";
  const p = (n) => String(n).padStart(2, "0"), hm = `${p(d.getHours())}:${p(d.getMinutes())}`;
  return d.toDateString() === now.toDateString() ? hm : `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${hm}`;
}
const UNDO_MS = 10000; // how long Dismiss and Done can be undone
const BORDER = { working: "#3E7A47", needs: "#E3A72E", blocked: "#B44532", idle: "#77766C" };
const ROLES = ["MGR", "BA", "DEV", "QA", "UX", "DOCS", "SUP", "INFRA", "RES", "SEC"];
// painted art cut by cut.py. A desk sprite is the seated person and desk in one.
const CUT = "mods/factory/assets/cut17";
// a step along either wall of a floor: right-and-down (U), left-and-down (V)
// where the windows are on the storey picture, front face then side face
const LIT = { working: ["#3E7A47", ""], needs: ["#E3A72E", "!"], blocked: ["#B44532", "✕"], idle: ["#8FA9BF", ""] };
// the building manager: the top floor, with one agent and an office of their own
const SAMPLE_CHAT = [
  { kind: "said", text: "TASK docs/tickets/EXAMPLE-001.md", cut: false },
  { kind: "tool", text: "Read docs/tickets/EXAMPLE-001.md", failed: false },
  { kind: "wrote", text: "Starting with a failing test.", cut: false },
  { kind: "tool", text: "Bash make check", failed: true },
];
const SAMPLE_RUNNING = { name: "Bash", text: "make check", since: new Date(Date.now() - 42000).toISOString() };
// how long something has run: 42s, 3m 05s, 1h 02m
const elapsed = (since, now = Date.now()) => {
  const t = Date.parse(since);
  if (Number.isNaN(t)) return "";
  const n = Math.max(0, Math.floor((now - t) / 1000)), two = (v) => String(v).padStart(2, "0");
  return n < 60 ? `${n}s` : n < 3600 ? `${Math.floor(n / 60)}m ${two(n % 60)}s` : `${Math.floor(n / 3600)}h ${two(Math.floor(n / 60) % 60)}m`;
};
const SAMPLE_DAYS = [{ day: "2026-12-09", entries: [
  { time: "16:00", who: "manager", kind: "done", text: "DS-153 merged as !94; the pipeline is green." },
  { time: "11:40", who: "manager", kind: "needs-you", text: "Which colour for the sign? Asked at the front desk." },
  { time: "07:05", who: "manager", kind: "done", text: "DS-152 pushed as !93; watching the pipeline." }] },
  { day: "2026-12-08", entries: [{ time: "21:30", who: "manager", kind: "done", text: "Tickets DS-150 and DS-151 refined and queued for a dev." }] }];
const SAMPLE_MEETINGS = [{ floor: "lamp", date: "2026-12-09", topic: "Which database for the notes?", members: ["manager", "ba", "dev", "qa"],
  options: ["SQLite", "Postgres"], decision: "", active: true },
  { floor: "lamp", date: "2026-12-09", topic: "Store private transactions?", members: ["manager", "ba", "dev", "qa"],
  options: ["Store them encrypted", "Never store them"], decision: "Never store them. Less risk, and nobody asked for the history." },
  { floor: "lamp", date: "2026-12-08", topic: "Which colour for the sign?", members: ["manager", "ux"], options: ["Navy", "Gold"], decision: "" }];
const SAMPLE_SENT = [
  { id: "a", floor: "dairy", to: "manager", text: "Add opening hours to the front page", reply: "manager: queued as SH-13" },
  { id: "b", floor: "notes", to: "ux", text: "Which mockup? → The second one", reply: "", waiting: true },
  { id: "c", floor: "dairy", to: "manager", text: "Try the new banner", reply: "", held: true }];
const localDay = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const SAMPLE_GAZETTE = [{ id: "2026-12-10T16:00", number: 2, day: localDay(), at: "16:00", since: "06:00", floors: 3, finished: 6, waiting: 2, read: false,
  stories: [
    { floor: "dairy", headline: "Opening hours reach the front page", text: "Visitors now see today's hours without scrolling. Review and tests passed and it was merged this afternoon." },
    { floor: "notes", headline: "Search finds words inside attachments", text: "Built and in test. One slow case with very large files is being fixed before it goes to you." },
    { floor: "garden", headline: "Answers can now run to several lines", text: "Enter sends, Shift+Enter starts a new line. Waiting to be tried on screen." },
    { floor: "garden", headline: "Chat view is ticketed", text: "Read an agent's conversation in the panel. Not started: budget first." },
    { floor: "notes", headline: "Held up: sign-in test fails", text: "The developer is on it. Nothing needed from you." }],
  asks: [{ floor: "dairy", headline: "Which holidays do you close?", text: "analyst" }, { floor: "notes", headline: "Try search in the Notes App", text: "to-do" }],
  page: { spend: "5-hour 22% · week 8% · 14% an hour",
    needs: [{ floor: "dairy", text: "Which holidays do you close?" }, { floor: "notes", text: "Try search in the Notes App" }],
    floors: [{ floor: "dairy", shipped: ["DA-012 Opening hours on the front page"], doing: ["DA-014 Holiday closing days (review)"], blocked: "" },
      { floor: "notes", shipped: [], doing: ["NO-007 Search inside attachments (testing)"], blocked: "NO-009 sign-in test fails; the developer is on it" },
      { floor: "garden", shipped: ["GA-003 Answers run to several lines", "GA-004 Chat view ticketed"], doing: [], blocked: "" }],
    coming: { dairy: ["DA-016 Delivery map"], notes: ["NO-011 Dark mode"] },
    building: ["Added the security role to the notes floor", "Docker now points at Rancher Desktop"], footer: "Next edition 16:00 · timer: nothing stalled" } },
{ id: "2026-12-10T06:00", number: 1, day: localDay(), at: "06:00", since: "yesterday 18:00", floors: 1, finished: 1, waiting: 0, read: false,
  stories: [{ floor: "dairy", headline: "Overnight: tests all green", text: "Nothing needed from you." }], asks: [] }];
let ROLE_NAMES = {}; // full role names, loaded from factory/role_names.json: the one list
const roleName = (code) => { const n = ROLE_NAMES[String(code).toLowerCase()]; return n ? n[0].toUpperCase() + n.slice(1) : String(code ?? "Agent"); }; // capitalised so it reads at the start of a label; a role missing from the list shows its raw name
const ART = { PKG: "RES", CM: "COMM" }; // roles drawn with another role's picture
const LATER_NOTE = "Will be held in the mailbox, not delivered now";
const SAMPLE_PINS = [{ id: "a", kind: "answer", floor: "lamp", when: "2026-12-20", text: "Yes, ship it on Friday.", at: 2 }, { id: "b", kind: "report", floor: "lamp", when: "2026-12-19 10:00", text: "Basket remembered across visits.", at: 1 }];
const ARCHIVE_TIMEOUT = 5000; // ms: the store room never waits longer on archive.py (UX-151)
const SAMPLE_CABINETS = [{ id: "home-automation", label: "home-automation", archive: false, notes: [{ name: "lights.md", text: "Hallway bulbs are on the second hub." }], memory: "# Home automation\n\nThe hub is reset in the spring.", transcript: "You: which hub runs the hallway?\nAgent: the second one." }, { id: "archive", label: "Archive", archive: true, notes: [{ name: "lamp 2026-11-30", text: "Closed floor: the basket report, whole." }], memory: "Old reports and messages of closed floors.", transcript: "" }];
const BREAK_LINKS = [{ text: "Settings: pace, weight, weekly limit", settings: true }, { text: "Ways of working", path: "docs/how-we-work.md" }, { text: "Roadmap: the increment plan (Shape Up style)", path: "docs/roadmap.md" }, { text: "Using the panel", path: "docs/using.md" }];
const SAMPLE_SETTINGS = { paces: ["off", "manual", "slow", "steady", "fast"], five: 27, week_used: 33, reset: null, offline: false, working: [], week: { max: 95, head_start: 10, ignore: false }, notes_cap: 100, rules: [{ id: "dairy", repo: "GitHub", tool: "claude", push: "branches only", merge: "the human", approval: "yes", green: "n/a", cm: "no", pace: "steady" }, { id: "notes", repo: "local", tool: "claude", push: "nobody", merge: "manager", approval: "no", green: "no", cm: "no", pace: "steady" }, { id: "garden", repo: "GitLab", tool: "codex", push: "branches with force", merge: "manager", approval: "yes", green: "yes", cm: "yes", pace: "steady" }], floors: ["dairy", "notes", "garden", "budget", "recipes"].map((id) => ({ id, pace: "steady", weight: 1 })) };
// UX-120: true draws the Building's own ornate dark storey under the roof (the human asked for it back); false seats the roof on the top normal storey.
const BOSS_STOREY = true;
const BUILDING = { id: "building", name: "Building", roles: ["BOSS", "CARE", "DESK"], also: ["front-desk"] };
const MEETING = { id: "meeting-room", name: "Meeting room" }; // the room where agents meet: a view, not a floor
const STAFF = { "building-care": "CARE", "front-desk": "DESK" };
// UX-158: the store room floor (the accepted mockup): the basement sprite is 1119 x 797; items are placed by top-left x, y, width, height
const STORE_FLOOR = { w: 1119, h: 797 }, STORE_WIDE = 900, STORE_NEW = { x: 494, y: 581 };
const STORE_FURNITURE = [["store-04", 235, 415, 150, 174], ["store-06", 424, 498, 150, 141], ["store-05", 543, 540, 150, 159], ["store-11", 417, 633, 44, 61], ["store-13", 798, 528, 44, 62], ["store-12", 612, 395, 55, 75]];
const STORE_RACKS = [["store-00", 561, 171, 178, 259, 633, 329], ["store-01", 693, 199, 157, 292, 753, 398], ["store-03", 807, 255, 162, 298, 869, 451]]; // sprite, x, y, w, h, label x, label y
// Where each cabinet stands: the Archive on the first rack, six along the left wall, six in a row at the front (right of the bin, so none stands on it), then the other two racks
function storeSpots(list) {
  const slots = [];
  for (let i = 0; i < 6; i++) { const x = 34 + 78 * i, y = Math.round(364 - 40.6 * i); slots.push({ sprite: `cabinet-${[0, 0, 1, 2, 3, 1][i]}`, x, y, w: 56, h: 112, lx: x + 36, ly: y + 90 }); }
  for (let i = 0; i < 6; i++) slots.push({ sprite: `cabinet-${i % 4}`, x: 475 + 78 * i, y: 650, w: 56, h: 112, lx: 511 + 78 * i, ly: 740 });
  const rack = (r) => ({ sprite: r[0], x: r[1], y: r[2], w: r[3], h: r[4], lx: r[5], ly: r[6] });
  const out = [];
  let n = 0;
  list.forEach((x, i) => {
    const at = x.archive ? rack(STORE_RACKS[0]) : n < slots.length ? slots[n++] : STORE_RACKS[n - slots.length + 1] ? rack(STORE_RACKS[1 + n++ - slots.length]) : null;
    if (at) out.push({ i, label: x.label, ...at });
  });
  return out.sort((a, b) => (a.y + a.h) - (b.y + b.h)); // far ones first, so near ones stand in front
}
const NARROW_BUILDING = 420, NARROW_PANE = 380; // UX-162: pane heights in the stacked layout
const SIDE = 270, HEADER = 52, RAIL = 156, SMALLEST_H = 360; // SMALLEST_H: the shortest panel `chat-height min` draws

// sample data for any floors: by floor position, then desk index → [status, what the speech bubble says]
const SAMPLE = [
  { 0: ["working", "reviewing MR"], 2: ["working", ""], 3: ["working", ""], 5: ["needs", "Pick a mockup"], 8: ["working", "deploy: test"] },
  { 2: ["needs", "Which mockup?"], 3: ["working", "other ticket"], 4: ["blocked", "bug #402"], 7: ["blocked", "CI is red"] },
  { 1: ["working", "triaging issue"], 6: ["working", ""] },
  { 1: ["needs", "Build, or trial first?"] },
  { 0: ["working", "collecting questions"] },
  { 0: ["working", "remote: building"], 2: ["working", ""] },
  { 1: ["blocked", "node unreachable"] },
];
const SAMPLE_FLAGGED = { // UX-163: the three lines a blocked desk can show, on sample floors
  notes: { flagged: { "notes-ux": { line: "flagged to notes-manager at 14:05", red: false }, "notes-infra": { line: "manager is on it", red: false } } },
  lab: { flagged: { "lab-ba": { line: "not flagged yet", red: true } } },
};
const SAMPLE_FLOORS = [ // demo mode never reads factory/my/floors.json, so screenshots hold no real projects
  { id: "dairy", name: "Dairy Shop" }, { id: "notes", name: "Notes App", warning: "Backend and frontend merge and deploy to production without you. Turn off before there are users." },
  { id: "garden", name: "Garden Sensors" }, { id: "budget", name: "Budget Tool" }, { id: "recipes", name: "Recipe Box" },
];
// the design sandbox (props.sandbox, UX-135) adds a remote floor that is fine and one that is broken
const SANDBOX_FLOORS = [{ id: "edge", name: "Edge Node", node_agents: true, machine: "vps" }, { id: "lab", name: "Lab Node", machine: "lab" }];
const SANDBOX_APPS = {
  "remote:edge": { machine: "vps", terminals: [{ state: "live" }, { state: "live" }, { state: "live" }], branch: "main", commit: "a1b2c3d" },
  "remote:lab": { machine: "lab", terminals: [{ state: "lost" }, { state: "lost" }] },
};
const SAMPLE_RED = 1; // the floor position shown with a red pipeline
const SAMPLE_TOKENS = [[1840000, 6200000], [910000, 2900000], [320000, 800000], [540000, 1100000], [90000, 150000]];

const amount = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : `${n}`);

// a link in a document, from the folder of the document it is in; web addresses stay as they are
const follow = (from, url) => {
  if (/^[a-z]+:/i.test(url)) return url;
  const to = url.split("#")[0];
  const found = [];
  for (const part of (to.startsWith("/") ? to : `${from.slice(0, from.lastIndexOf("/"))}/${to}`).split("/")) {
    if (part === "..") found.pop();
    else if (part && part !== ".") found.push(part);
  }
  return `/${found.join("/")}`;
};

// the files a reply names, as links the reader opens
const linkFiles = (text, root) => text.replace(/(^|[\s(])`?(\/(?:[\w.-]+\/)*(?:factory|design|docs)\/[\w./-]+\.(?:md|txt|png|jpe?g))\b`?/g,
  (all, before, path) => (resolveFile(path, root) ? `${before}[${path.replace(`${root}/`, "")}](${path})` : all));

// the first web address in a text, without the punctuation after it
const link = (text = "") => text.match(/https?:\/\/[^\s|'")]+/)?.[0].replace(/[.,?:;]+$/, ""); // Copy link copies this one; the rows list them all (linksIn)

// a to-do as lines: what, why, one step to a line, and when it is done
const lines = (text) => {
  const parts = text.split(" | ");
  if (parts.length !== 4 || /^choices:/.test(parts[3])) return parts;
  const [what, why, steps, done] = parts;
  return [what, `Why: ${why}`, ...steps.split(/ (?=\d\) )/), `Done when: ${done}`];
};

// a question line "q | why: ... | choice (recommended): what follows | pick: any", as question.py reads it
const RECOMMENDED = /\s*\(recommended\)/i;
const parseQuestion = (text) => {
  const [question, ...parts] = text.split(" | ");
  const found = { question, why: "", any: false, choices: [] };
  for (const part of parts) {
    const why = part.match(/^why:\s*(.*)$/i), pick = part.match(/^pick:\s*(one|any)$/i);
    if (why) found.why = why[1];
    else if (pick) found.any = pick[1].toLowerCase() === "any";
    else {
      const [name, ...rest] = part.replace(RECOMMENDED, "").split(": ");
      found.choices.push({ label: name.trim(), consequence: rest.join(": ").trim(), recommended: RECOMMENDED.test(part) });
    }
  }
  return found;
};
const OTHER = "Other";

// a question without its choices, short enough for the list
const preview = (say = "") => {
  const text = say.split(" | ")[0];
  return text.length > 110 ? `${text.slice(0, 109)}…` : text;
};
const label = (s, size, color) => div().text_size(size).line_height(`${Math.round(size * 1.35)}px`).text_color(color).child(s);
// the meeting room's seated people: "" is the original, the others are named in the file (meet-<name>-f0..3, meet-<name>-b0..3). A role always sits as the same one.
const MEETING_CHARS = ["", "yellow-", "green-", "overalls-"];
const meetingCharacter = (role) => { let h = 0; for (const c of String(role).toLowerCase()) h = (h * 31 + c.charCodeAt(0)) >>> 0; return MEETING_CHARS[h % MEETING_CHARS.length]; };
// UX-152: the iron door slab (417x742 art, wall piece included) in floor-view scene units, on the right wall past the whiteboard (room art 1114 wide drawn at 802)
const STORE_DOOR = { x: 606, y: 205, w: 50, h: 89 }; // sized to the gap between the whiteboard's foot and the plant, its base on the wall line
const BREAK_DOOR_HIT = 46; // the click area is the door's upper part, so a desk box that reaches its foot keeps its own clicks
const BREAK_DOOR = { x: 722, y: 262, w: 44, h: 78 }; // UX-154: the wooden break room door on the right wall, between the plant and the right edge (base on the wall line)
// UX-159: the break room floor (the accepted mockup): room-break-empty.png is 1000 x 799; each piece is [file, left, top, width] in those pixels, back to front (heights keep each cut picture's own shape)
const BREAK_ROOM_AT = { w: 1000, h: 799 }, BREAK_WIDE = 900;
const BREAK_FURNITURE = [["corkboard", 84, 215, 150, 152, 193], ["kitchen-units", 308, 159, 430, 453, 248], ["kitchen-shelves", 600, 106, 108, 108, 108], ["bin", 130, 395, 48, 48, 71],
  ["table-large", 419, 329, 122, 122, 114], ["table-pair", 560, 380, 99, 99, 113], ["table-small", 446, 476, 99, 99, 83], ["sofa-back", 149, 419, 148, 148, 112], ["armchair", 300, 423, 96, 96, 99],
  ["coffee-table", 228, 480, 113, 113, 89], ["sofa-front", 174, 524, 152, 152, 111], ["beanbag-orange", 397, 625, 90, 90, 84], ["beanbag-teal", 521, 620, 94, 94, 87]]; // name, x, y, width, native width, native height
const BREAK_LABELS = [["starred", "Starred", 159, 329], ["settings", "Settings", 504, 267], ["reference", "Reference", 653, 165]]; // the labels on the board, the units and the shelf
const BREAK_RESTING_AT = { x: 501, y: 681 }; // the "Resting (N)" label, on the floor below the beanbags
const BREAK_SEATS = [[175, 400], [215, 400], [255, 400], [322, 405], [215, 508], [265, 508], [415, 598], [540, 593]]; // where a resting agent sits: top-left of a 36 x 48 character (sofa, armchair, beanbags)
const STORE_DOOR_HIT = 68; // the click area stops above the corner desk of a 5+ desk floor (its box starts at y 275), which would otherwise cover the door's foot
// UX-157: the sprites the office layout mode moves (temporary): the room, the four desks. x, y, w, h as drawn today
const OFFICE_SPRITES = [
  { key: "room", name: "Room", art: "room-boss", box: { left: 0, top: 34, w: 802, h: 575 } },
  { key: "boss", name: "Manager Desk", art: "BOSS-idle", box: OFFICE[0] },
  { key: "care", name: "Caretaker Desk", art: "CARE-idle", box: OFFICE[1] },
  { key: "desk", name: "Front Desk", art: "DESK-idle", box: OFFICE[2] },
  { key: "bank", name: "Treasurer Desk", art: "BANK-idle", box: OFFICE[3] },
];
// the office as laid out (UX-157): each sprite's box once placed; `art` names the picture, the boss desk's mirrored one ends -flip
const FLIPPED = new Set(["BOSS"]); // only the manager's desk has mirrored files (the toolkit cannot mirror a picture on its own)
const placed = (i) => layoutBox(OFFICE[i], OFFICE_LAYOUT[["boss", "care", "desk", "bank"][i]]);
const artOf = (name, flip) => (flip && FLIPPED.has(name.split("-")[0]) ? `${name}-flip` : name);
const picture = (q) => (name, x, y, w, h) => image(`${CUT}/${name}.png`).absolute().left(q(x)).top(q(y)).w(q(w)).h(q(h));
const card = (title, extra) => v_flex().h_full().overflow_hidden().bg(C.cream).rounded(10).border(2).border_color(C.navy)
  .child(h_flex().min_h(34).flex_none().flex_wrap().px(12).py(2).gap(8).items_center().justify_between() // UX-162: buttons wrap to a second row in a narrow card
    .child(label(title, 14, C.ink).font_semibold().truncate()).when(!!extra, (e) => e.child(extra)));
// The cursor takes the app theme's colour, so a box takes that theme's background to keep it visible
const boxed = (el) => el.flex_none().px(8).rounded(7).bg(theme().background).border(1).border_color(C.navy).text_color(theme().foreground);

// A box for several lines, and the way to set its text (see watch in text.js)
const textarea = (placeholder, typed, send) => {
  const state = TextareaState.new({ placeholder: `${placeholder}. Enter sends, Shift+Enter new line`, rows: 3 });
  state.set_auto_grow(3, 8);
  return [state, watch(state, typed, send)];
};

// A dialog's body: as tall as its text up to `max`, then it scrolls, with a bar. The height limit has to be on the
// element that scrolls: overflow_y_scrollbar inside a box that only has a max height cuts the text off instead
const scrolls = (id, max, body) => div().relative().flex_none()
  .child(v_flex().id(id).max_h(max).overflow_y_scroll().child(body))
  .child(Scrollbar.vertical(id).mode("always").absolute().inset_0());

// every file named on screen opens from this one link: never a button (test_panel.py holds that)
const fileLink = (id, path, onClick) => div().id(id).flex_none().cursor_pointer().on_click(onClick)
  .child(label(path, 12, C.link).underline());
// Every panel button is made here (test_panel.py holds that). Pressed: it darkens at once. Working: an onClick that
// returns a promise (see `tracked`) dims the button and shows "…" until it settles; a press meanwhile does nothing;
// a failure shows in red on the button until the next press; one still working after 30 s shows "no reply" in red and unlocks. A press shorter than 300 ms only shows the pressed look.
const WORKING_AFTER = 300;
const NO_REPLY_AFTER = 30000; // still working after this: the button shows "no reply" in red and unlocks
const jobs = new Map(); // button id -> { since, failed }
const expire = (job, now = Date.now()) => { if (job && !job.failed && now - job.since >= NO_REPLY_AFTER) job.failed = "no reply"; return job; };
// A button's look: idle, pressed (an action started under 300 ms ago), working, or failed (with its red text)
const lookOf = (job, now = Date.now()) => {
  job = expire(job, now);
  if (!job) return "idle";
  return job.failed ? `failed: ${job.failed.slice(0, 60)}` : now - job.since >= WORKING_AFTER ? "working" : "pressed";
};
// What pressing a button does, for a click and for a `do` command alike, so the command shows the same looks
const pressed = (id, onClick, e, cx) => {
  if (expire(jobs.get(id)) && !jobs.get(id).failed) return; // a second press while working does nothing
  jobs.delete(id);
  const out = onClick(e, cx);
  if (!out || typeof out.then !== "function") return;
  const mine = { since: Date.now(), failed: null };
  jobs.set(id, mine);
  const end = (failed) => { if (jobs.get(id) === mine) { if (failed) mine.failed = failed; else jobs.delete(id); } cx?.notify?.(); };
  out.then(() => end(null), (err) => end(`${err?.message ?? err}`));
  cx?.timer?.after?.(WORKING_AFTER + 20, (cx2) => cx2.notify());
  cx?.timer?.after?.(NO_REPLY_AFTER + 20, (cx2) => cx2.notify());
};
// the message box's send button text (UX-091)
// an agent on another machine is reached by its machine/tN address, which a hub resolves and a bare name it does not
const chatTarget = (a) => (a.address?.includes("/") ? a.address : a.name);
const sendLabel = (later, target, role) => { const who = target ? `${target.name.toUpperCase()}${role === "ba" ? " ANALYST" : ""}` : ""; return later ? (who ? `HOLD FOR LATER: ${who}` : "HOLD FOR LATER") : who ? `SEND TO ${who}` : "SEND"; };
// one floor picker for Tickets, History and Notes (UX-127): wrapping buttons, the picked one marked
const floorPicker = (prefix, items, picked, pick) =>
  h_flex().flex_none().gap(4).flex_wrap().children(items.map(([id, name]) =>
    button(`${prefix}${id}`, name, (e, cx) => pick(id, e, cx)).when(id === picked, (b) => b.bg(C.pale).border_color(C.gold).border(2))));

const button = (id, text, onClick, dark = false) => {
  const job = expire(jobs.get(id));
  const working = lookOf(job) === "working";
  const press = (e, cx) => { cx?.stop_propagation?.(); pressed(id, onClick, e, cx); }; // a button inside a clickable row must not also fire the row (UX-092)
  const face = dark ? div().id(id).flex_none().max_w_full().overflow_hidden().px(12).py(5).rounded(7).flex().justify_center().bg(C.navy).cursor_pointer()
      .hover((st) => st.bg(C.ink)).active((st) => st.bg(C.green))
    : div().id(id).flex_none().px(8).py(1).rounded(5).border(1).cursor_pointer().hover((st) => st.bg(C.white)).active((st) => st.bg(C.pale));
  return face.border_color(job?.failed ? C.red : C.navy).when(dark && !!job?.failed, (e) => e.bg(C.red)).opacity(working ? 0.5 : 1).on_click(press)
    .child(label(working ? `${text} …` : job?.failed ? `${text}: ${job.failed.slice(0, 60)}` : text, dark ? 12 : 11, job?.failed ? (dark ? C.cream : C.red) : dark ? C.cream : C.ink).truncate());
};
// runs `fn` in a spawned task and returns a promise that settles when it does, for a button's onClick to return
const tracked = (cx, fn) => new Promise((resolve, reject) => {
  cx.spawn(async (cx) => { try { resolve(await fn(cx)); } catch (e) { reject(e); } });
});

const CALL_LINE = 160; // characters of a tool call shown on its line in an open run
const RUNS_OPEN = 5; // runs "Show tool calls" opens (the newest), and each "Show more runs" adds
const CHAT_ROWS = 150; // tool rows a chat draws in all
const RUN_CALLS = 30; // calls an open run draws before "Show more calls"
const JUMP_TRIES = 6; // frames a chat may spend scrolling to its newest message
const OPEN_CALLS = 20; // calls with their result drawn at once in a chat: each is a TextView, hundreds ran the render out of time
const OPEN_LINES = 200; // lines of one result drawn, however long
const titleCase = (text) => String(text ?? "").replace(/\b[a-z]/g, (c) => c.toUpperCase()); // a name shown to the human: Title Case
const TICKET_ROWS = 25; // rows drawn per section in the ticket list before "Show all"

export default class Factory extends View {
  init(_p, cx) {
    const p = props() ?? {};
    this.root = p.root;
    this.towerDemo = null;
    this.largeStorey = false; // the larger storey pictures are on disk (UX-107)
    this.floors = [];
    this.demo = !!p.demo;
    this.sandbox = !!p.demo && !!p.sandbox; // the design sandbox: sample floors only, plus a remote one fine and one broken
    this.ask = p.ask; // sample question, to look at the dialog
    this.report = this.demo ? p.report ?? null : null; // the e2e tests' file: answers go there, never to the clipboard (FA-203)
    this.reporting = Promise.resolve(); this.asked = null; this.seq = 0;
    this.live = {};
    this.state = {};
    this.ci = {};
    this.apps = {}; // the floors' demos (this.demo is the panel's own sample data)
    this.usage = null;
    this.pins = []; // starred answers and reports (pins.py), shown in the break room
    this.storeroom = null; // the store room screen: { open: the archive index shown whole or -1, note }
    this.archive = [];
    this.cabinetInput = InputState.new({ placeholder: "Name a new cabinet" });
    this.archiveWhy = "";
    this.breakroom = null; // the break room screen: { open: the pin index shown whole or -1, note }
    this.notesPage = null; // the full manager notes page (UX-026): { floor, notes: [{ text, star }], note }
    this.settings = null; // the Settings screen: { data from settings.py show, note }
    this.adding = !!p.adding; // the add-floor form is open
    this.startNow = false; // its Start now tick (UX-126): off, the safe default
    this.form = { name: "", path: "", note: "" };
    this.fields = Object.fromEntries([["name", "Name, as shown on the floor"], ["path", "Folder: a git repository, or one holding several"], ["note", "Anything the building manager should know"]]
      .map(([key, placeholder]) => {
        const field = InputState.new({ placeholder });
        field.on("change", (_e, cx) => { this.form[key] = field.value(); cx.notify(); });
        return [key, field];
      }));
    this.tokens = {};
    this.agentTokens = [];
    this.startup = {};
    this.meetings = p.demo ? SAMPLE_MEETINGS : []; // every meeting held, newest first; `active` ones are on now
    this.slim = !!p.slim; // building shown as a narrow list of floors
    this.closed = !!p.closed; // floor panel hidden
    this.view = p.start ?? null; // the selected floor id
    this.target = null; // the floor the inbox sends to
    this.role = "manager"; // who on it ("ba" after Comment on a ticket)
    this.draft = "";
    this.noteState = null; // the one note line: { text, failed, until } (text.js noteFail, noteDone); set it with fail, done and clearNote only
    this.answering = null; // the question open in the dialog: { f, q }
    this.stack = null; // the questions the header count opened as a stack to move through (text.js stackOf)
    this.stackRows = new Map(); // stack key -> { f, q }
    if (p.demo) this.order = { questions: [], todos: [], sent: SAMPLE_SENT };
    this.readIds = new Set(); // editions marked read here that the file may not show yet
    this.gazette = p.demo && p.gazette ? SAMPLE_GAZETTE.map((e) => ({ ...e })) : []; // the newspaper's editions, newest first
    this.paper = null; // the id of the edition laid open over the floor area
    if (p.demo && p.gazette && p.paper) this.paper = this.gazette[0]?.id ?? null;
    this.offered = new Set(); // editions already laid open once: Minimise keeps one folded
    this.opened = null; // the sent message open in the reading dialog
    this.cm = null; // the community manager drafts on show: { floor, name, list, note }
    this.docs = null; // the documents on show: { title, tabs, files, at }, `at` the paths opened, newest last
    this.ticketList = null; this.tix = null; // the ticket list on show: [{ name, tickets }]; `tix` is its screen: { floor, sub, doc }
    this.folded = new Set(["Done"]); // sections folded away
    this.picked = []; // the choices ticked in it
    this.endAsk = null; // { id, until }: End Message pressed once, End It? shows for three seconds (UX-174)
    this.escalateAsk = null; // an already escalated item whose second press is waiting to be confirmed (UX-095)
    this.cancels = new Map(); // held messages just cancelled -> when their Undo ends (UX-068)
    this.pending = new Pending(UNDO_MS); // Dismiss and Done waiting out their undo window: "verb id" -> { verb, id, said, then, due }
    this.drafts = new Map(); // what was typed and ticked, per question and to-do (until sent or dismissed)
    this.size = { width: 1280, height: 700 };
    [this.input, this.putDraft] = textarea("Idea or direction", (text, cx) => { this.draft = text; cx.notify(); }, (cx) => this.send(cx));
    this.chat = null; // the full-screen chat of one agent: { name, address, role, found, entries }
    this.chatDrafts = new Map(); // what is typed under each agent's chat, until sent
    this.chatSent = new Map(); // per agent: what was sent and the transcript does not show yet
    this.chatNote = ""; // why the last send did not go
    this.storeScroll = ScrollHandle.new(); // the open cabinet keeps a handle so `storeroom-scroll-end` can reach the end of a long transcript
    this.breakScroll = ScrollHandle.new(); // the break room list keeps its place while an item is open
    this.inboxScroll = ScrollHandle.new(); this.pageScroll = ScrollHandle.new(); this.buildScroll = ScrollHandle.new(); // UX-162: the stacked layout's scrolling panes
    this.settingsScroll = ScrollHandle.new(); this.rulesDrawn = -1; // -1: not drawn // UX-166: the Settings body's scrolling and how many floor rule rows the last draw made
    this.chatScroll = ScrollHandle.new(); // where the chat's list is: it opens at the newest message
    this.chatOpen = new Set(); // the tool results shown whole, by chat and entry
    this.chatTries = 0; // frames spent on the jump
    this.spotTicks = 0; // timer ticks since then: the readout waits 3 s so the scroll request has run and been laid out
    this.spotBefore = null; // `chat-add`: the view before the entry, waiting for the frame that shows it
    this.chatJump = false; // the next frame scrolls the chat to its newest message
    [this.chatInput, this.putChat] = textarea("Message to this agent", (text, cx) => { if (this.chat) this.chatDrafts.set(this.chat.name, text); cx.notify(); }, (cx) => this.sendChat(cx));
    this.history = p.history ? { floor: p.history, tab: p.tab ?? "reports", days: p.demo ? (p.tab === "meetings" ? SAMPLE_MEETINGS : SAMPLE_DAYS) : [] } : null; // the full-screen history: { floor id, days }
    this.settings = p.demo && p.settings ? { data: SAMPLE_SETTINGS, note: "" } : null; // the Settings page open on sample data (shots.py)
    if (p.demo && p.remote) this.towerDemo = { floors: 2, red: false, seats: 4, remote: p.remote }; // a sample remote floor, "fine" or "broken" (shots.py)
    this.search = "";
    this.searchInput = InputState.new({ placeholder: "Search the history" });
    this.searchInput.on("change", (_e, cx) => { this.search = this.searchInput.value(); cx.spawn((cx) => this.loadHistory(cx)); });
    this.followUps = new Map(); // what is typed in each reading dialog's reply box, by message
    this.followText = ""; // the open message's
    this.followNote = ""; // why the last Send reply did not go
    [this.followInput, this.putFollow] = textarea("Your reply", (text, cx) => { this.followText = text; if (this.opened) this.followUps.set(this.opened.id, text); cx.notify(); }, (cx) => this.sendFollow(cx));
    this.reply = ""; // what is typed in the answer dialog
    this.copied = null; // the command last copied in the dialog (UX-106)
    this.reloadAsk = new ReloadAsk(); // a request to reload the panel: its countdown and Not now
    this.later = { floor: false, answer: false }; // snailmail toggle, remembered per box type (UX-064)
    this.onDisk = { drafts: null, reload: null, seen: null };
    this.seen = null; // UX-094: id -> hash of the text last opened (null until read) // what each state file held when last read or written (a write needs it)
    [this.replyInput, this.putReply] = textarea("Your answer", (text, cx) => { this.reply = text; this.keep(); cx.notify(); }, (cx) => this.sendAnswer(cx));
    cx.spawn(async (cx) => {
      try { // all the pictures, the window panes included (UX-119)
        const need = ["storey-large", "storey-large-red", "storey-manager", "rooftop", "foundation", "remote-fine", "remote-broken", ...["red", "blue", "yellow", "green"].flatMap((c) => [`pane-${c}-l`, `pane-${c}-r`])];
        this.largeStorey = (await exec("test", need.flatMap((n, i) => [...(i ? ["-a"] : []), "-f", `${this.root}/factory/${CUT}/${n}.png`]))).code === 0;
      } catch { /* the original floor */ }
      try { this.version = (await readTextFile(`${this.root}/VERSION`)).trim(); } catch { /* no version shown */ }
      await this.readUpdate(cx);
      this.runUpdate("start", cx); // once at panel start, and only when my/auto-update is not off; a failed fetch is silent
      try { ROLE_NAMES = JSON.parse(await readTextFile(`${this.root}/factory/role_names.json`)); } catch { /* codes show raw */ }
      await this.loadPins(cx); // so a star already given shows as starred before the break room is opened (a press toggles)
      const text = this.demo ? JSON.stringify({ floors: this.sandbox ? [...SAMPLE_FLOORS, ...SANDBOX_FLOORS] : SAMPLE_FLOORS }) : await readTextFile(`${this.root}/factory/my/floors.json`);
      try {
        // the factory's own floor always sits right under the building manager (the last floor is the highest)
        this.floors = JSON.parse(text).floors.sort((a, b) => !!a.under_building - !!b.under_building);
        if (this.demo) this.agentTokens = [{ floor: this.floors[0]?.id ?? "demo", role: "dev", turns: 120, max_context: 150000, mean_context: 90000, cached: 10800000, fresh: 200000, ratio: 54 }];
        if (this.demo) this.tokens = Object.fromEntries(this.floors.map((f, i) => { const [used, cached] = SAMPLE_TOKENS[i % SAMPLE_TOKENS.length]; return [f.id, { used, cached }]; }));
        this.view = this.view ?? this.floors[0]?.id;
        if (this.sandbox) this.apps = { ...SANDBOX_APPS };
        if (this.demo) { this.state = SAMPLE_FLAGGED; this.offer(); }
        this.target = startTarget(this.target, this.floors.map((f) => f.id));
        if (this.ask) this.picked = preselected(parseQuestion(this.ask).choices, parseQuestion(this.ask).any);
        if (this.ask) this.answering = { f: this.floors[0], q: { from: "ba", text: this.ask } };
      } catch (e) {
        this.fail(`Could not read factory/my/floors.json: ${e.message}`);
      }
      cx.notify();
      await this.restore(cx);
      await this.loadSeen(cx);
      this.post({ ready: true });
      await this.refresh(cx);
    });
    useTimer((ms, fn) => cx.timer.after(ms, () => fn())); // the shell has no global timers (the floor reads of FA-108 use this)
    cx.timer.every(3000, (cx) => cx.spawn((cx) => this.refresh(cx)));
    cx.timer.every(3000, (cx) => this.saveDrafts(cx));
    cx.timer.every(TYPING_MS, (cx) => { if (this.typing) cx.notify(); }); // UX-097: one repaint timer for every typing desk; floorView sets `typing`, so nothing repaints while no developer works
    cx.timer.every(1000, (cx) => { this.flush(cx); this.noteTick(cx); this.dropCancels(cx); this.countdown(cx); if (this.paneSpot && ++this.paneSpot.ticks >= 2) { const s = this.paneSpot; this.paneSpot = null; this.copy(s.text + s.spot(), cx, s.asked); } if (this.spotBefore && ++this.spotTicks >= 3) { const b = this.spotBefore; this.spotBefore = null; this.spotTicks = 0; this.copy(`before: ${b.split(" | ")[0]} | ${b.split(" | ")[1] ?? "chat-add"} | after: ${this.chatSpot()}`, cx); } if (this.chat?.running || this.chat?.newBelow || this.chatJump || this.pending.items.size || this.cancels.size) cx.notify(); }); // the running tool's time counts up
    cx.spawn(async (cx) => {
      for (;;) {
        this.command(await nextCommand(), cx);
        cx.notify();
      }
    });
  }

  // `herdr-app do factory.<screen>-<floor id>` opens a screen, so an agent can look at it with
  // `herdr-app shot` (nothing here sends, answers or changes anything)
  leaveScreens() { this.answering = this.docs = this.opened = this.history = this.chat = this.ticketList = this.cm = this.settings = this.breakroom = this.storeroom = this.notesPage = null; } // back to the Building view (UX-148: the remote demo shows there too)

  command(text, cx) {
    const cmd = parseCommand(text);
    if (!cmd) return;
    const asked = this.asked = { n: ++this.seq, cmd: text };
    this.handle(cmd, cx);
    if (this.paneSpot) this.paneSpot.asked ??= asked;
    this.asked = null;
    this.post({ ...asked, done: true });
  }

  post(record) {
    const path = this.report;
    if (!path) return;
    this.reporting = this.reporting.then(async () => {
      const had = await readTextFile(path);
      await writeTextFile(path, `${had ?? ""}${JSON.stringify(record)}\n`, had);
    }).catch((e) => this.fail(`report: ${e.message}`));
  }

  // an answer for whoever sent a check command
  put(text, cx, asked = this.asked) {
    if (this.report) this.post({ ...asked, text });
    else cx.write_to_clipboard(text);
  }

  handle(cmd, cx) {
    if (cmd.remoteDemo) { this.towerDemo = { floors: 2, red: false, seats: 4, remote: cmd.remoteDemo }; this.leaveScreens(); this.slim = false; this.closed = false; cx.notify(); return; } // UX-132: floor 1 is a remote floor, fine or broken
    if (cmd.tower !== undefined) { this.towerDemo = cmd.tower; cx.notify(); return; }
    if (cmd.building) { this.towerDemo = null; this.leaveScreens(); cx.notify(); return; }
    if (cmd.parkDemo) { this.parkDemo = !this.parkDemo; cx.notify(); return; }
    if (cmd.top) { this.openTop(cx); return; }
    if (cmd.stack) { this.stackGo(cmd.stack, cx); return; }
    if (cmd.marks) { this.marksCmd(cmd.marks, cx); return; }
    if (cmd.dialog) { // UX-093: `dialog-state` (clipboard), `dialog-type <text>`, `dialog-clickoff`
      if (cmd.dialog.op === "state") this.copy(`open: ${this.answering ? "yes" : "no"}; stack: ${this.stack ? "yes" : "no"}; reply: ${this.reply}`, cx);
      else if (cmd.dialog.op === "type" && this.answering && !this.answering.done) { this.reply = cmd.dialog.text; this.putReply(this.reply); this.keep(); }
      else if (cmd.dialog.op === "clickoff") this.clickOff(cx);
      return;
    }
    if (cmd.gazetteUnread) { this.copy(this.gazette.some((e) => !e.read) ? "1" : "0", cx); return; }
    if (cmd.gazette) { this.pressPaper(cmd.gazette, cx); return; }
    if (cmd.pressTerminal) { this.peek(cmd.pressTerminal === true ? this.chat : { address: cmd.pressTerminal }); cx.notify(); return; } // `terminal-press [address]`; the Terminal button's action // peek-allowed: do command
    if (cmd.officeLayout) { this.officeLayoutCmd(cmd.officeLayout, cx); return; } // UX-157: `office-layout [copy | <sprite> <x|y|scale|flip> <value>]`
    if (cmd.typing) { this.copy(`typing desks: ${this.typing || 0}; timer repaints: ${this.typing ? "on" : "off"}`, cx); return; } // UX-097: `typing`
    if (cmd.refreshTime) { const t0 = Date.now(); this.busy = false; this.refresh(cx).then(() => this.copy(`${Date.now() - t0} ms`, cx)); return; } // FA-108: `refresh-time`: how long one refresh takes
    if (cmd.flagLine) { this.copy(Object.values(this.state ?? {}).map((st) => st.flagged?.[cmd.flagLine]?.line).find(Boolean) ?? "", cx); return; } // UX-163: `flag-line <agent>`: the line its desk shows
    if (cmd.floorState) { this.copy(this.state?.[cmd.floorState]?.notReady ?? "", cx); return; } // `floor-state <floor>`: the reason line its card shows (FA-105)
    if (cmd.demoBar) { // UX-144: `demo-bar <floor>` puts the bar's text on the clipboard; `demo-bar-select <floor>` says whether its view is selectable
      const floor = this.floors.find((f) => f.id === cmd.demoBar);
      if (!floor) { this.copy("no such floor", cx); return; }
      this.barSelectable = false;
      const view = this.demoLine(floor);
      this.copy(cmd.select ? (view && this.barSelectable ? "selectable" : view ? "plain" : "none") : this.barText(floor), cx);
      return;
    }
    if (cmd.terminalAction) { // FA-107: `terminal-action <addr>` the action a press runs now; `attach-shells <addr>` how many attach shells it has
      attachShells(cmd.terminalAction).then((shells) => { this.copy(cmd.count ? String(shells.length) : JSON.stringify(terminalAction(cmd.terminalAction, this.floors, shells)), cx); });
      return;
    }
    if (cmd.peekAction) { this.copy(machineReason(cmd.peekAction, this.floors, this.state) || JSON.stringify(peekAction(cmd.peekAction, this.floors)), cx); return; } // `peek-action <address>`: what Terminal would run
    if (cmd.reload) { this.askReload(cx); return; }
    if (cmd.changelog) { this.openChangelog(cx); return; }
    if (cmd.drafts) { this.openDrafts(cx); return; }
    if (cmd.noGate) { this.copy(noGateFloors(this.floors), cx); return; } // `no-human-gate`: the floors that merge without the human's approval
    if (cmd.labelCount) { this.copy(draftCounts(this.order?.labels), cx); return; } // `label-count`: `<floor>: <n>` for each floor with labels set today
    if (cmd.findingCount) { this.copy(draftCounts(this.order?.findings), cx); return; } // `finding-count`: `<floor>: <n>` for each floor with convention findings
    if (cmd.draftCount) { this.copy(draftCounts(this.order?.drafts), cx); return; } // `draft-count`: `<floor>: <n>` for each floor with drafts waiting
    if (cmd.draftsLink) { const l = draftLink(this.cm?.list[cmd.draftsLink - 1]?.link); if (l) this.openDraftLink(l, cx); return; }
    if (cmd.draftsSend) { const d = this.cm?.list[cmd.draftsSend - 1]; if (d) this.pressSend(d, cx); return; }
    if (cmd.weekFullDemo) { this.weekFullDemo = !this.weekFullDemo; cx.notify(); return; } // `week-full-demo`: the banner on or off, for a screenshot
    if (cmd.update) { this.runUpdate(cmd.update, cx); return; }
    if (cmd.reloadNow) { this.reloadNow(cx); return; }
    if (cmd.reloadState) { this.copy(reloadState(this.reloadAsk.due), cx); return; }
    if (cmd.reloadNotNow) { if (this.reloadAsk.due !== null) this.notNow(cx); return; }
    if (cmd.undo) { this.undo([...this.pending.items.keys()].pop(), cx); return; }
    if (cmd.act) { // `dismiss-<n>` / `done-<n>`: press that card's button
      if (cmd.act === "done") { const t = nth(this.order?.todos ?? [], cmd.n, (x) => this.held(x.id)); if (t) this.hold("done", t.id, "Done", cx); return; }
      const row = nth(this.askRows(), cmd.n, ({ f, q }) => q && this.held(this.idOf(f, q)));
      if (row?.q && cmd.act === "outdated") this.outdated(row.f, row.q, cx);
      else if (row?.q) this.dismiss(row.f, row.q, cx);
      return;
    }
    if (cmd.planOpen) { this.planOpen(cmd.planOpen, cx); return; }
    if (cmd.planComment !== undefined) { if (this.opened?.plan) { this.followText = cmd.planComment; this.putFollow(cmd.planComment); this.followUps.set(this.opened.id, cmd.planComment); cx.notify(); } return; }
    if (cmd.planPress) { if (this.opened?.plan) pressed(`plan-${cmd.planPress}`, (_e, cx2) => this.planPress(cmd.planPress, cx2), null, cx); return; }
    if (cmd.readTodo) { const t = nth(this.order?.todos ?? [], cmd.readTodo, (x) => this.held(x.id)); if (t) this.readTodo(t, cx); return; }
    if (cmd.escalate) { // `escalate-ask|todo|message-<n>`: press Escalate on that item
      const { kind, n } = cmd.escalate;
      const id = kind === "todo" ? nth(this.order?.todos ?? [], n, (x) => this.held(x.id))?.id
        : kind === "message" ? (this.order?.sent ?? []).filter((x) => x.listed !== false && !x.cancelled && !this.held(x.id))[n - 1]?.id
        : (() => { const row = nth(this.askRows(), n, ({ f, q }) => q && this.held(this.idOf(f, q))); return row?.q && this.idOf(row.f, row.q); })();
      if (id) this.escalate(id, cx);
      return;
    }
    if (cmd.closeMessage) { const m = (this.order?.sent ?? []).filter((x) => x.listed !== false && !x.cancelled && !this.held(x.id))[cmd.closeMessage - 1]; if (m) this.closeMessage(m, cx); return; }
    if (cmd.answerOpen) { const row = nth(this.askRows(), cmd.answerOpen, ({ f, q }) => q && this.held(this.idOf(f, q))); if (row?.q) { this.show(row.f, row.q); cx.notify(); } return; }
    if (cmd.addField) { this.adding = true; this.answering = null; this.form[cmd.addField] = cmd.text; this.fields[cmd.addField].set_value(cmd.text); cx.notify(); return; } // `add-name|add-path|add-note <text>`
    if (cmd.addFloor) { // `add-floor` opens the form, `add-tick` presses Start now, `add-press` presses Add
      if (cmd.addFloor === "open") { this.adding = true; this.answering = null; this.clearNote(); cx.notify(); }
      else if (cmd.addFloor === "tick" && this.adding) { this.startNow = !this.startNow; cx.notify(); }
      else if (cmd.addFloor === "add" && this.adding) pressed("add-only", (_e, cx2) => this.addFloor(this.startNow, cx2), null, cx);
      return;
    }
    if (cmd.later) { this.later[cmd.later] = !this.later[cmd.later]; cx.notify(); return; }
    if (cmd.textLink) { // `dialog-link-<n>` / `reader-link-<n>`: press the nth link under the open question or reading window
      const text = cmd.in === "dialog" ? this.answering?.q.text : this.opened ? `${this.opened.text}\n${(this.opened.reply ?? "").replace(/^([\w-]+): /, "")}` : "";
      const l = this.linksOf(text)[cmd.textLink - 1];
      if (l) { if (checking()) this.copy(l.target, cx); else this.pressLink(l, cx); }
      return;
    }
    if (cmd.answerCopy) { const a = this.answering; if (a && !a.todo) { const t = cmd.answerCopy === "link" ? link(a.q.text) : a.q.text.split(" | ").join("\n"); if (t) this.copy(t, cx); } return; }
    if (cmd.answerOutdated) { const a = this.answering; if (a && !a.done && !a.todo) pressed("dialog-outdated", (_e, cx2) => this.outdated(a.f, a.q, cx2), null, cx); return; }
    if (cmd.answerSend) { if (this.answering) pressed("dialog-send", (_e, cx2) => this.sendAnswer(cx2), null, cx); return; }
    if (cmd.inboxSend !== undefined) { if (cmd.inboxSend) { this.draft = cmd.inboxSend; this.putDraft(cmd.inboxSend); } pressed("send", (_e, cx2) => this.send(cx2), null, cx); return; }
    if (cmd.readerEnd) { if (this.opened?.waiting) this.endMessage(this.opened, cx); return; } // `reader-end`: press End Message (twice to end it)
    if (cmd.readerBack) { if (this.opened) { this.opened = null; cx.notify(); } return; }
    if (cmd.readerEscalate) { if (this.opened?.id) this.escalate(this.opened.id, cx); return; }
    if (cmd.readerSeen) { if (this.opened?.reply) pressed("reader-seen", (_e, cx2) => { this.markSeen(this.opened); this.opened = null; cx2.notify(); }, null, cx); return; }
    if (cmd.followSend !== undefined) { if (this.opened?.reply) { if (cmd.followSend) { this.followText = cmd.followSend; this.putFollow(cmd.followSend); this.followUps.set(this.opened.id, cmd.followSend); } pressed("reader-send", (_e, cx2) => this.sendFollow(cx2), null, cx); } return; }
    if (cmd.followType !== undefined) { // `follow-type <text>`: fills the open message's reply box and keeps it, nothing is sent
      if (!this.opened?.reply) { this.copy("follow-type: no message with a reply box is open; open one first (herdr-app do factory.open-message-<n>)", cx); return; }
      this.followText = cmd.followType; this.putFollow(cmd.followType); this.followUps.set(this.opened.id, cmd.followType);
      this.followInput.set_selected_range({ start: cmd.followType.length, end: cmd.followType.length });
      this.copy(`typed ${this.followInput.value().length} of ${cmd.followType.length} characters`, cx); return;
    }
    if (cmd.followState) { this.copy(this.opened?.reply ? `typed ${this.followInput.value().length} of ${(this.followUps.get(this.opened.id) ?? "").length} characters` : "no message with a reply box is open", cx); return; }
    if (cmd.openMessage) { const m = (this.order?.sent ?? [])[cmd.openMessage - 1]; if (m) this.read(m, cx); return; }
    if (cmd.release) { const m = (this.order?.sent ?? []).filter((x) => x.held)[cmd.release - 1]; if (m) this.releaseHeld(m, cx); return; }
    if (cmd.cancelHeld) { const m = (this.order?.sent ?? []).filter((x) => x.held)[cmd.cancelHeld - 1]; if (m) this.cancelHeld(m, cx); return; }
    if (cmd.undoCancel) { const id = [...this.cancels.keys()].pop(); if (id) this.uncancel(id, cx); return; }
    if (cmd.followHeld) { const m = (this.order?.sent ?? []).filter((x) => x.held)[cmd.followHeld - 1]; if (m) this.followHeld(m, cx); return; }
    if (cmd.close) { this.leaveScreens(); this.closePeek(); cx.notify(); return; } // UX-158: without the repaint a closed chat stayed drawn; the terminal popup is the host's, closed with overlay.close
    if (cmd.rail) { this.slim = !this.slim; if (this.slim) this.closed = false; cx.notify(); return; }
    if (cmd.railBreakroom) return this.pressRailDoor(cx);
    if (cmd.hoverDoor) { this.hovered = cmd.hoverDoor; cx.notify(); return; } // UX-154: `factory.hover-store-room-door` / `hover-break-room-door`, for a shot of the label
    if (cmd.storeroom) return this.storeCommand(cmd, cx);
    if (cmd.breakroom) return this.breakCommand(cmd, cx);
    if (cmd.notes) { // `notes`, `notes-floor-<id>`, `notes-back`: the manager notes page (UX-026)
      if (cmd.notes === "open") this.openNotes(cx);
      else if (cmd.notes === "floor") this.loadNotes(cmd.floor, cx);
      else this.closeNotes(cx);
      return;
    }
    if (cmd.settings) { if (cmd.settings === "open") this.openSettings(cx); else if (cmd.settings === "state") { // UX-166: draws the page once, here, so a throw is caught and named
      let text = "settings: not open or not read yet";
      if (this.settings?.data) { try { this.settingsView(); text = `settings: drawn rules-rows: ${this.rulesDrawn}`; } catch (e) { text = `settings: failed: ${e.message ?? e}`; } }
      this.copy(text, cx);
    } else if (cmd.settings === "floor") this.openRulesFloor(cmd.floor, cx); else this.setSetting(cmd.key, cmd.value, cx); return; }
    if (cmd.tickets) { // `tickets` opens the all-floors list, `tickets-fold-<section>` presses a section's fold, `tickets-open-<id>` a number
      if (cmd.tickets === "open") this.showTickets(cx);
      else if (cmd.tickets === "backlog") this.showTickets(cx, { sub: "backlog" });
      else if (cmd.tickets === "floor" && this.tix) this.showTickets(cx, { floor: cmd.id, sub: this.tix.sub });
      else if (cmd.tickets === "view" && this.tix) this.showTickets(cx, { floor: this.tix.floor, sub: cmd.id });
      else if (cmd.tickets === "doc" && this.tix) this.showTickets(cx, { floor: this.tix.floor, sub: "docs", doc: Number(cmd.id) });
      else if (cmd.tickets === "park") this.moveTicket("park", cmd.id, cx);
      else if (cmd.tickets === "comment") { const t = (this.ticketList ?? []).flatMap((x) => x.tickets).find((x) => x.id === cmd.id); if (t) { this.commentOn(t, cx); } }
      else if (cmd.tickets === "fold") { this.foldTickets(cmd.id); cx.notify(); }
      else if (cmd.tickets === "more") { this.moreTickets(cmd.id); cx.notify(); }
      else if (cmd.tickets === "up" || cmd.tickets === "down") this.moveTicket(cmd.tickets, cmd.id, cx);
      else if (this.ticketList) { const t = this.ticketList.flatMap((x) => x.tickets).find((x) => x.id === cmd.id); if (t) this.openTicket(t, cx); }
      return;
    }
    if (cmd.chatScroll) { // `chat-up` scrolls the open chat to its oldest message, `chat-new` presses "New messages"
      if (!this.chat) return;
      if (cmd.chatScroll === "all") { this.chat.tools = true; this.chat.entries.forEach((e, i) => { if (e.kind === "tool") this.chat.calls.add(`${this.chat.name}:${this.chat.start + i}`); if (e.output) this.chatOpen.add(`${this.chat.name}:${this.chat.start + i}`); }); cx.notify(); }
      else if (cmd.chatScroll === "new") { this.spotTicks = 0; this.spotBefore = `${this.chatSpot()} | chat-new`; this.jumpChat(cx); }
      else { this.spotTicks = 0; this.spotBefore = `${this.chatSpot()} | chat-up`; this.chatScroll.scroll_to_item(0); cx.notify(); }
      return;
    }
    if (cmd.scrollPane) { // `scroll-<building|page|inbox> <top|bottom>` (UX-162): the clipboard says where the pane was and, 1 s later, where it is
      const h = { building: this.buildScroll, page: this.pageScroll, inbox: this.inboxScroll, settings: this.settingsScroll }[cmd.scrollPane], kids = { building: 2, page: 3, inbox: this.inboxKids || 1, settings: 15 + (this.settings?.data?.floors?.length ?? 0) }[cmd.scrollPane];
      const spot = () => `offset: ${Math.round(h.offset().y)} content: ${Math.round(h.content_size().height)} view: ${Math.round(h.viewport_size().height)}`;
      const before = spot();
      h.scroll_to_item(cmd.scrollTo === "top" ? 0 : kids - 1); cx.notify();
      this.paneSpot = { text: `${cmd.scrollPane} ${cmd.scrollTo} | before: ${before} | after: `, spot, ticks: 0 }; // the 1 s timer finishes it after the frame
      return;
    }
    if (cmd.smallWindow) { // `small-window[-off]`: draw the panel 705 x 476, the human's small window; the clipboard says what it did
      this.widthCap = cmd.smallWindow === "off" ? null : 705; this.heightCap = cmd.smallWindow === "off" ? null : 476;
      this.copy(`window: ${this.widthCap ?? "full"} x ${this.heightCap ?? "full"}\nnarrow: ${isNarrow(this.widthCap ?? this.size.width) ? "yes" : "no"}`, cx);
      return;
    }
    if (cmd.panelWidth) { // `panel-width <px|off>`: the panel is drawn that wide, as a small window would (UX-162)
      this.widthCap = cmd.panelWidth === "off" ? null : Math.max(400, Number(cmd.panelWidth));
      this.copy(`width: ${this.widthCap ?? "window"}\nnarrow: ${isNarrow(this.widthCap ?? this.size.width) ? "yes" : "no"}`, cx);
      return;
    }
    if (cmd.chatHeight) { // `chat-height <px|min|off>`: the panel is drawn that high (as a small window would), `chat-fit` then measures against it
      this.heightCap = cmd.chatHeight === "off" ? null : cmd.chatHeight === "min" ? SMALLEST_H : Math.max(200, Number(cmd.chatHeight));
      cx.notify();
      return;
    }
    if (cmd.chatFit) { // `chat-fit`: the window, the chat and its card heights on the clipboard, `fits: yes` when the card ends inside the window
      const w = this.heightCap ? Math.min(this.heightCap, this.size?.height) : this.size?.height, b = this.chatBox?.height, k = this.chatCard?.height;
      this.copy(`window ${w} chat ${b} card ${k} fits: ${this.chat && k !== undefined && k <= w - HEADER ? "yes" : "no"}`, cx);
      return;
    }
    if (cmd.chatTools) { // `chat-tools` is the header's "Show tool calls", `chat-run-<n>` presses the nth run of tool calls
      if (this.chat) this.toggleTools(cmd.chatTools);
      cx.notify();
      return;
    }
    if (cmd.chatRunsMore) { if (this.chat) this.chat.runMore = (this.chat.runMore ?? 0) + 1; cx.notify(); return; }
    if (cmd.chatCall !== undefined || cmd.chatMore) { // `chat-call-<i>` presses Show on a call, `chat-more-<n>` Show more calls on a run
      const c = this.chat;
      if (c && cmd.chatCall !== undefined) { const k = `${c.name}:${c.start + cmd.chatCall}`; c.calls.has(k) ? c.calls.delete(k) : c.calls.add(k); }
      const run = c && cmd.chatMore ? toolRuns(c.entries).filter((r) => r.run)[cmd.chatMore - 1] : null;
      if (run) c.more_calls.add(c.start + run.idx[0]);
      cx.notify();
      return;
    }
    if (cmd.agesSample) { this.agesSample(cx); return; } // `ages-sample` (demo): a question and a to-do of 5m, 3h and 2d, to see the age and the amber
    if (cmd.usage === "agents") { this.openUsage(cx); this.done(this.agentLines().join("\n") || "no agent turns counted today"); return; } // FA-176: `usage-agents` opens Usage and returns the worst-agent rows
    if (cmd.usage) { if (cmd.usage === "open") this.openUsage(cx); else this.closeNotes(cx); return; } // `usage` presses the usage pane, `usage-back` Back
    if (cmd.messagesFold) { this.msgShut = !this.msgShut; cx.notify(); return; } // `messages-fold` presses the Messages heading
    if (cmd.messagesRead) { const m = (this.order?.sent ?? []).filter((x) => x.listed !== false && !x.cancelled)[cmd.messagesRead - 1]; if (m) this.read(m, cx); return; } // `messages-read-<n>` presses the nth line
    if (cmd.chatEarlier) { cx.spawn((cx) => this.loadEarlier(cx)); return; } // `chat-earlier`: press "Load earlier"
    if (cmd.testButton) { // `test-slow-<ms>` / `test-fail`: press a test-only button through the shared helper, so its working, failed and "no reply" looks can be proved
      const { id, ms, fail } = cmd.testButton;
      pressed(id, () => new Promise((resolve, reject) => cx.timer.after(fail ? 50 : Math.min(ms, 120000), () => (fail ? reject(new Error("test failure")) : resolve()))), null, cx);
      return;
    }
    if (cmd.sendButton) { // `send-button-<floor id>[-analyst]`: the send button's label and whether it fits the panel, estimated at 7.5 px a letter, put on the clipboard
      const f = [...this.floors, BUILDING].find((x) => x.id === cmd.sendButton.id);
      const text = sendLabel(this.later.floor, f, cmd.sendButton.analyst ? "ba" : "manager");
      const need = Math.round(text.length * 7.5 + 24), room = Math.round(this.size.width - 20 - 2);
      this.copy(`label: ${text}\nletters: ${text.length}\nwidth: ${need}\nroom: ${room}\nwraps: no\ntruncated: ${need > room ? "yes" : "no"}`, cx); return;
    }
    if (cmd.note) { // `note-fail <text>`, `note-done <text>`, `note-close`, `note-state` (clipboard: `fail|done|none: <text>`)
      if (cmd.note === "fail") this.fail(cmd.text); else if (cmd.note === "done") this.done(cmd.text); else if (cmd.note === "close") this.clearNote();
      else { this.copy(`${this.noteState ? (this.noteState.failed ? "fail" : "done") : "none"}: ${this.note}`, cx); return; }
      cx.notify(); return;
    }
    if (cmd.buttonState) { this.copy(lookOf(jobs.get(cmd.buttonState)), cx); return; } // `button-state-<id>`: the button's look goes to the clipboard
    if (cmd.copyCommand) { // `copy-command-<n>`: press Copy on the nth command of the open question or to-do
      const c = this.answering && commandsOf(this.answering.q.text)[cmd.copyCommand - 1];
      if (c) this.copyCommand(cmd.copyCommand, c, cx);
      return;
    }
    if (cmd.chatCopy) { // `chat-copy-<n>`: the nth message's text goes to the clipboard, as selecting it and copying would
      const entry = this.chat?.entries[cmd.chatCopy - 1];
      if (entry?.text) this.copy(entry.text, cx);
      return;
    }
    if (cmd.chatLink) { // `chat-link-<n>`: press the nth file link of the open chat
      const link = this.chat?.entries.flatMap((e) => e.paths ?? [])[cmd.chatLink - 1];
      if (link) this.openChatFile(link.path);
      return;
    }
    if (cmd.usage) { this.copy(`${cmd.usage} got no value: give the command and its value as ONE quoted word: herdr-app do "factory.${cmd.usage} ${cmd.usage === "chat-type" || cmd.usage === "follow-type" ? "some text" : "min"}" (a separate --arg or word is dropped)`, cx); return; }
    if (cmd.chatType !== undefined) { // `chat-type <text>`: fills the open chat's box and keeps it as a draft, nothing is sent
      if (!this.chat) { this.copy("chat-type: no chat is open; open one first (herdr-app do factory.chat-<agent name>)", cx); return; }
      this.chatDrafts.set(this.chat.name, cmd.chatType);
      this.putChat(cmd.chatType);
      this.chatInput.set_selected_range({ start: cmd.chatType.length, end: cmd.chatType.length });
      this.copy(`typed ${this.chatInput.value().length} of ${cmd.chatType.length} characters in the box`, cx); // what the box holds, read back from it
      cx.notify();
      return;
    }
    if (cmd.chatBelow) { if (this.chat) { this.chat.newBelow = true; cx.notify(); } return; } // `chat-below`: shows New messages ↓ as if one had come in
    if (cmd.chatAdd) { // `chat-add`: an entry arrives as a refresh would bring it; the view before and after is put on the clipboard
      if (!this.chat) return;
      const before = this.chatSpot(), n = this.chat.entries.length, c0 = this.chat;
      const f = chatFollow({ first: false, atBottom: this.chatAtBottom(), grew: true, newBelow: c0.newBelow });
      this.chatJump = f.jump;
      this.chat = { ...c0, entries: [...c0.entries, { kind: "wrote", text: `Added by chat-add (${n + 1})` }], newBelow: f.newBelow };
      cx.notify();
      this.spotBefore = before; this.spotTicks = 0; // the 1 s timer puts before and after on the clipboard once the frame has been drawn
      return;
    }
    if (cmd.send !== undefined) { // `chat-send <text>`: types into the open chat's box and presses Send
      if (!this.chat) return;
      this.chatDrafts.set(this.chat.name, cmd.send);
      this.putChat(cmd.send);
      pressed("chat-send", (_e, cx2) => this.sendChat(cx2), null, cx);
      return;
    }
    const { screen, id } = cmd;
    if (screen === "bubble") { // `bubble-<agent>`: a click on that agent's bubble: its question if it asked one, else its chat
      for (const f of [...this.floors, BUILDING]) {
        const agent = this.seats(f).find((a) => a.name === id);
        if (agent) { this.open(f.id, cx); return this.answerOrPeek(f, agent, cx); }
      }
      return;
    }
    if (screen === "chat") { // `chat-<agent>`: that agent's chat, as a click on its desk opens it
      for (const f of [...this.floors, BUILDING]) {
        const agent = (this.live[f.id] ?? []).find((a) => a.name === id);
        if (agent) return this.openChat(agent, cx, f);
      }
      return;
    }
    const floor = [...this.floors, BUILDING].find((f) => f.id === id);
    if (!floor) return;
    if (screen === "power") { this.open(floor.id, cx); return this.power(floor, !!this.live[floor.id]?.length, cx); }
    if (screen === "product") { this.open(floor.id, cx); return this.productPage(floor, cx, true); }
    this.open(floor.id, cx);
    this.history = null;
    if (screen === "board") this.showTickets(cx, { floor: floor.id });
    if (screen === "history") this.openHistory(floor, cx);
    const q = screen === "ask" && this.state[floor.id]?.questions[0];
    if (q) this.show(floor, q);
  }

  async refresh(cx) {
    if (this.demo || checking() || this.busy) return;
    this.busy = true;
    let editions = this.gazette, live = this.live, state = this.state, tokens = this.tokens, agentTokens = this.agentTokens, startup = this.startup, ci = this.ci, board = this.board, usage = this.usage, order = this.order, meetings = this.meetings, apps = this.apps, error = "";
    try {
      live = await liveAgents([...this.floors, BUILDING]);
      live.building = (live.building ?? []).map((a) => ({ ...a, role: STAFF[a.name] ?? "BOSS" }));
      state = await floorState(this.root, [...this.floors, BUILDING]);
      tokens = await tokensToday(this.root);
      agentTokens = await tokenAgents(this.root);
      startup = await startupWeights(this.root);
      ci = await buildStatus(this.root);
      apps = await demoStatus(this.root, this.floors);
      board = await ticketBoard(this.root);
      usage = await planUsage(this.root);
      order = await questionOrder(this.root);
      meetings = await meetingRecords(this.root, "");
      editions = await gazetteEditions(this.root);
    } catch (e) {
      error = `No live status: ${e.message ?? e}`;
    }
    try { this.shuffle = JSON.parse(await readTextFile(`${this.root}/factory/my/budget.json`)).desks?.shuffle === true; } catch { this.shuffle = false; }
    this.busy = false;
    await this.readUpdate(cx);
    await this.loadHistory(cx); // the open history view stays live
    await this.loadChat(cx); // and so does an open chat
    if (JSON.stringify([live, state, tokens, agentTokens, startup, ci, board, usage, order, meetings, apps, editions]) !== JSON.stringify([this.live, this.state, this.tokens, this.agentTokens, this.startup, this.ci, this.board, this.usage, this.order, this.meetings, this.apps, this.gazette]) || error !== (this.error ?? "")) {
      this.gazette = withRead(editions, this.readIds);
      this.offer();
      this.live = live;
      this.state = state;
      this.tokens = tokens;
      this.agentTokens = agentTokens;
      this.startup = startup;
      this.board = board;
      this.ci = ci;
      this.usage = usage;
      this.order = order;
      this.meetings = meetings;
      this.apps = apps;
      this.error = error;
      cx.notify();
    }
  }

  // ---- the newspaper: each digest is an edition that stays until marked read ----------------------------

  // an unread edition lays itself open once; after Minimise it stays in the side column's fold until opened from there
  offer() {
    const e = nextEdition(this.gazette, this.offered);
    if (!e) return;
    this.offered.add(e.id);
    this.paper = e.id;
    this.closed = false;
  }

  openEdition() {
    return this.gazette.find((e) => e.id === this.paper) ?? null;
  }

  // the paper is on screen only when nothing else covers the floor area; otherwise its fold stays in the side column
  paperShows() {
    return !!this.openEdition() && !this.closed && !this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.adding && !this.history;
  }

  // `gazette` (open the newest unread, else the newest), `gazette-minimise`, `gazette-read`, `gazette-earlier`, `gazette-later`
  pressPaper(what, cx) {
    const here = this.openEdition();
    if (what === "minimise") this.paper = null;
    else if (what === "read") { if (here) this.markRead(here, cx)?.catch(() => {}); }
    else if (what === "earlier" || what === "later") {
      const i = here ? this.gazette.indexOf(here) + (what === "earlier" ? 1 : -1) : 0;
      this.paper = this.gazette[i]?.id ?? here?.id ?? null;
    } else {
      if (this.demo && !this.gazette.length) this.gazette = SAMPLE_GAZETTE.map((e) => ({ ...e })); // sample data, on request
      this.paper = (this.gazette.find((e) => !e.read) ?? this.gazette[0])?.id ?? null;
      this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = null;
    }
    if (this.paper) { this.closed = false; this.adding = false; }
    cx.notify();
  }

  markRead(e, cx) {
    e.read = true;
    this.paper = null;
    cx.notify();
    if (this.demo) return;
    this.readIds.add(e.id);
    return markGazetteRead(this.root, e.id).catch((err) => { this.readIds.delete(e.id); e.read = false; this.fail(`Could not mark the gazette read: ${err.message ?? err}`); cx.notify(); throw err; });
  }

  floorName(id) {
    return [...this.floors, BUILDING].find((f) => f.id === id)?.name ?? id;
  }

  // The paper laid open over the floor area (the mock-up's A): front page, then the columns
  // The one-page edition: masthead, what needs you, a short block per floor, the building, a footer. Fixed size, no scrolling.
  pageView(e, controls) {
    const serif = (el) => el.font_family("Georgia"), pg = e.page;
    const rule = () => div().flex_none().border_t(1).border_color("#BBB6A4");
    const head = (t) => label(t, 11, C.muted).font_semibold().flex_none();
    const line = (t, color = C.ink) => label(tidy(t, 120), 13, color).flex_none();
    const cols = pageColumns(pg, (f) => this.floorName(f));
    const column = (id, title, rows, first) => v_flex().id(`pg-col-${id}`).flex_1().min_w(0).gap(6).when(!first, (el) => el.border_l(1).border_color("#BBB6A4").pl(12))
      .child(serif(label(title, 13, C.ink)).font_bold().flex_none().truncate()) // one line, so the four columns start level
      .children(rows.length ? rows.map((r, i) => v_flex().id(`pg-${id}-${i}`).flex_none().gap(1)
        .when(!!r.floor, (el) => el.child(label(r.floor, 12, C.ink).font_bold()))
        .child(label(tidy(r.text, 100), 13, r.text.startsWith("Blocked:") ? "#A23A2A" : C.ink))) : [label("Nothing", 13, C.muted)]);
    return v_flex().id("gazette").flex_1().min_w(0).h_full().overflow_hidden().bg("#FBF8EE").rounded(10).border(2).border_color(C.navy).px(24).py(14).gap(8)
      .child(h_flex().flex_none().justify_between().items_center().child(label(editionLine(e, localDay()), 11, C.muted)).child(controls))
      .child(serif(label("The Factory Gazette", 34, C.ink)).font_bold().flex_none().flex().justify_center())
      .child(div().flex_none().border_t(3).border_b(1).border_color(C.ink).py(3).flex().justify_center()
        .child(label(`${dayName(e.day || localDay())} · ${e.at} · since ${e.since} · ${pg.spend}`, 12, C.ink)))
      .child(v_flex().id("pg-needs").flex_none().px(10).py(8).gap(3).bg("#FBF0D2").border(1).border_color(C.gold)
        .child(head(pg.needs.length ? "NEEDS YOU" : "NOTHING NEEDS YOU")).children(pg.needs.map((n, i) => h_flex().id(`pg-need-${i}`).flex_none().gap(8)
          .child(label(this.floorName(n.floor), 12, C.muted).font_semibold().w(76)).child(label(tidy(n.text, 100), 14, C.ink).font_bold()))))
      .child(h_flex().id("pg-columns").flex_1().min_h(0).items_start().gap(12)
        .child(column("waiting", "Waiting For You", cols.waiting, true)).child(column("shipped", "Shipped", cols.shipped))
        .child(column("doing", "In Progress", cols.doing)).child(column("coming", "Coming Up", cols.coming)))
      .child(rule()).child(head("The Building")).children(pg.building.length ? pg.building.map((t) => line(t)) : [label("Quiet", 13, C.muted)])
      .child(rule()).child(label(pg.footer, 11, C.muted).flex_none());
  }

  paperView() {
    const e = this.openEdition();
    const stories = e.stories, asks = e.asks ?? [];
    const serif = (el) => el.font_family("Georgia");
    const kicker = (f) => label(this.floorName(f).toUpperCase(), 10, C.muted).font_semibold();
    const story = (s, big, i, first) => v_flex().id(`story-${i}`).flex_none().gap(4).pt(first ? 0 : 8).when(!first, (el) => el.border_t(1).border_color("#BBB6A4"))
      .child(kicker(s.floor))
      .child(serif(label(tidy(s.headline, 100), big ? 24 : 16, C.ink)).font_bold())
      .when(!!s.text, (el) => el.child(label(tidy(s.text, 240), 13, "#55544C")));
    const col = (rows, from) => v_flex().flex_1().min_w(0).gap(10).children(rows.map((s, i) => story(s, from === 0 && i === 0, from + i, i === 0)));
    const ask = (s, i) => v_flex().id(`ask-${i}`).flex_none().px(10).py(8).gap(3).bg("#FBF0D2").border(1).border_color(C.gold)
      .when(!i, (el) => el.child(label("WAITING FOR YOU", 10, C.muted).font_semibold()))
      .child(serif(label(tidy(s.headline, 100), 15, C.ink)).font_bold()).child(label(`${this.floorName(s.floor)}${s.text ? ` · ${tidy(s.text, 160)}` : ""}`, 12, "#55544C"));
    const third = Math.min(Math.max(stories.length - 2, 0), 3); // the mock-up's middle column holds up to three stories, the rest go under the asks
    const lead = stories.slice(0, 2), mid = stories.slice(2, 2 + third), rest = stories.slice(2 + third);
    const today = localDay();
    const day = dayName(e.day || today);
    const at = this.gazette.indexOf(e);
    const older = at < this.gazette.length - 1;
    const controls = h_flex().gap(4)
      .when(at > 0, (el) => el.child(button("gazette-later", "Newer Edition", (_e, cx) => this.pressPaper("later", cx))))
      .when(older, (el) => el.child(button("gazette-earlier", "Older Editions", (_e, cx) => this.pressPaper("earlier", cx))))
      .child(button("gazette-minimise", "Minimise", (_e, cx) => this.pressPaper("minimise", cx)))
      .when(!e.read, (el) => el.child(button("gazette-read", "Mark as read", (_e, cx) => this.markRead(e, cx)?.catch(() => {}), true).px(10)));
    if (e.page) return this.pageView(e, controls);
    return v_flex().id("gazette").flex_1().min_w(0).h_full().overflow_hidden().bg("#FBF8EE").rounded(10).border(2).border_color(C.navy).px(24).py(14).gap(8)
      .child(h_flex().flex_none().justify_between().items_center().child(label(editionLine(e, today), 11, C.muted)).child(controls))
      .child(serif(label("The Factory Gazette", 38, C.ink)).font_bold().flex_none().flex().justify_center())
      .child(div().flex_none().border_t(3).border_b(1).border_color(C.ink).py(3).flex().justify_center()
        .child(label(`${day} · ${e.at} · ${e.floors} floor${e.floors === 1 ? "" : "s"} · ${e.finished} thing${e.finished === 1 ? "" : "s"} finished · ${e.waiting} wait${e.waiting === 1 ? "s" : ""} for you${e.read ? " · read" : ""}`, 12, C.ink)))
      .child(h_flex().id("gazette-columns").flex_1().min_h(0).items_start().gap(16).overflow_y_scroll()
        .child(col(lead, 0))
        .child(col(mid, lead.length).border_l(1).border_color("#BBB6A4").pl(16))
        .child(v_flex().flex_1().min_w(0).gap(10).border_l(1).border_color("#BBB6A4").pl(16)
          .children(asks.map(ask)).children(rest.map((s, i) => story(s, false, lead.length + mid.length + i, !asks.length && i === 0)))
          .when(!stories.length && !asks.length, (el) => el.child(label("A quiet edition.", 13, C.muted)))));
  }

  // The side column's fold: the newest unread edition when the paper is not open
  fold() {
    const f = foldOf(this.gazette);
    if (!f || this.paperShows()) return null;
    const { edition: e, older } = f;
    const top = e.stories[0] ?? e.asks?.[0];
    return v_flex().id("gazette-fold").flex_none().px(9).py(7).gap(2).rounded(4).bg("#FBF8EE").border(1).border_b(4).border_color(C.ink)
      .cursor_pointer().on_click((_e, cx) => { this.paper = e.id; this.closed = false; cx.notify(); })
      .child(h_flex().justify_between().child(label("The Factory Gazette", 14, C.ink).font_family("Georgia").font_bold()).child(label("▴", 12, C.ink)))
      .child(label(`${e.at}${top ? ` · ${top.headline}` : ""}`, 12, "#55544C"))
      .when(!!older, (el) => el.child(label(`+ ${older} older unread edition${older === 1 ? "" : "s"}`, 12, "#55544C")));
  }

  ciRed(floor) {
    return this.demo ? this.floors.indexOf(floor) === SAMPLE_RED : !!this.ci[floor.id]?.red;
  }

  seats(floor) {
    // a floor's own list names its team, so add the manager's desk (the building lists its own staff)
    const roles = !floor.roles ? ROLES : floor.id === BUILDING.id ? floor.roles : ["MGR", ...floor.roles.filter((r) => r !== "MGR")];
    const agents = [...(this.live[floor.id] ?? [])];
    const desks = floor.id === BUILDING.id ? roles : seatRoles(roles, agents, floor.id);
    return desks.map((listed, i) => {
      const role = listed.replace(/\d+$/, ""); // DEV2 is a second desk for the same role: same sprite, and an agent labelled DEV
      if (this.demo) {
        const [status, say] = SAMPLE[this.floors.indexOf(floor)]?.[i] ?? ["idle", ""];
        return { role, status, say, staffed: true, name: `${floor.id}-${role.toLowerCase()}` };
      }
      const own = agents.findIndex((a) => a.name === `${floor.id}-${listed.toLowerCase()}`); // DEV2: <floor>-dev2 first, so each dev has its own desk
      const at = own >= 0 ? own : agents.findIndex((a) => a.role === role && !/-[a-z]+\d+$/.test(a.name ?? "")); // a numbered agent (floor-dev2) belongs to its own desk only
      if (at < 0) return { role, status: "idle", say: "", staffed: false };
      const agent = agents.splice(at, 1)[0];
      // an agent that reported a question and stopped has its hand up until the question is closed
      const asked = agent.status === "idle" && (this.state[floor.id]?.questions ?? []).find((q) => agent.name === `${floor.id}-${q.from}`);
      return asked ? { ...agent, status: "needs", say: asked.text.split(" | ")[0], asked, staffed: true } : { ...agent, staffed: true };
    });
  }

  // Everything on a floor waiting on the human ("needs") or on support ("blocked").
  waiting(f, want) {
    // the front desk's question box only carries questions already listed here to the Claude app
    const rows = this.seats(f).filter((s) => s.status === want && !s.asked && !(s.name === "front-desk" && s.box)).map((s) => ({ f, s }));
    if (want === "needs") {
      // questions agents reported, or the manager picked out of their output
      for (const q of this.state[f.id]?.questions ?? []) {
        const agent = (this.live[f.id] ?? []).find((a) => a.name === `${f.id}-${q.from}`);
        rows.push({ f, q, s: { ...agent, role: agent?.role ?? q.from, say: q.text } });
      }
    }
    if (want === "blocked" && this.ciRed(f)) {
      for (const say of this.ci[f.id]?.problems ?? (rows.length ? [] : ["CI is failing"])) rows.push({ f, s: { role: "CI", say } });
    }
    return rows;
  }

  // Shows an agent's terminal over the panel. Closing it leaves the agent running.
  // the terminal popup is a host overlay, not a factory screen: close it only when this panel opened it
  closePeek() {
    if (!this.peeking) return;
    this.peeking = false;
    try { run("overlay.close", {}); } catch (e) { /* nothing open */ }
  }

  peek(agent) {
    if (!agent?.address) return;
    const off = machineReason(agent.address, this.floors, this.state); // FA-105: the machine is not added or not connected
    if (off) { this.fail(off); this.chatNote = this.chat ? off : ""; return; }
    const why = peekProblem(agent.address, this.floors, terminals().map((t) => t.address));
    if (why) { this.fail(why); this.chatNote = this.chat ? why : ""; return; } // a press that cannot open anything says so (FA-097)
    const action = peekAction(agent.address, this.floors);
    if (action[0] !== "terminal.open") { if (action[0] === "terminal.peek") this.peeking = true; run(...action); return; }
    // a machine floor's terminal opens through its via, once: a press while its shell is open, or just opened, shows that one (FA-107)
    this.attaching ??= new Map();
    const at = this.attaching.get(agent.address) ?? 0;
    if (Date.now() - at < 15000) return;
    this.attaching.set(agent.address, Date.now());
    attachShells(agent.address).then((shells) => {
      if (shells.length) { this.attaching.delete(agent.address); this.peeking = true; run(...terminalAction(agent.address, this.floors, shells)); return; }
      // FA-118: check the shell appeared, retry once, else say why and free the guard so the next press is not swallowed
      openAttach(() => run(...action), () => attachShells(agent.address), () => pause(500)).then((res) => {
        if (!res.ok) { this.attaching.delete(agent.address); this.fail(res.why); this.chatNote = this.chat ? res.why : ""; }
      });
    });
  }

  // an agent's conversation, read as a chat. A permission prompt can only be answered in the terminal, so that opens it.
  openChat(agent, cx, floor) {
    if (!agent?.address) return;
    if (agent.status === "needs" && !agent.asked) {
      this.fail(`${agent.name} is waiting at a permission prompt: it can only be answered in its terminal`);
      cx.notify();
      return this.peek(agent); // peek-allowed: permission prompt
    }
    this.chat = { name: agent.name, address: agent.address, role: agent.role, floor, seat: agent, found: null, entries: [], running: null, newBelow: false, start: 0, more: false, earlier: [], base: 0, tools: false, runs: new Set(), calls: new Set(), more_calls: new Set(), runMore: 0 };
    this.chatNote = "";
    this.putChat(this.chatDrafts.get(agent.name) ?? "");
    cx.spawn((cx) => this.loadChat(cx));
    cx.notify();
  }

  // chat.py reads the transcript; nothing it returns is kept anywhere but on screen
  async loadChat(cx) {
    const open = this.chat;
    if (!open) return;
    const out = this.demo ? { found: true, entries: SAMPLE_CHAT, running: SAMPLE_RUNNING } : await exec("python3", ["-I", `${this.root}/factory/chat.py`, "json", chatTarget(open)], { cwd: this.root, timeout: 20000 });
    let data = out;
    if (!this.demo) {
      try { data = JSON.parse(out.stdout); } catch { data = { found: false, entries: [] }; }
    }
    if (this.chat?.name !== open.name) return;
    // the newest page, with any earlier pages already loaded in front of it (entries are numbered from the oldest, which never moves)
    let all = data.entries ?? [], start = data.start ?? 0, more = !!data.more, { earlier, base } = this.chat;
    if (earlier.length && base <= start && base + earlier.length >= start) { all = [...earlier.slice(0, start - base), ...all]; start = base; more = base > 0; }
    else { earlier = []; base = 0; }
    const changed = JSON.stringify(all) !== JSON.stringify(this.chat.entries) || !!data.found !== this.chat.found || more !== this.chat.more || JSON.stringify(data.running ?? null) !== JSON.stringify(this.chat.running);
    if (changed) {
      const f = chatFollow({ first: this.chat.found === null, atBottom: this.chatAtBottom(), grew: start + all.length > this.chat.start + this.chat.entries.length, newBelow: this.chat.newBelow });
      this.chatJump = f.jump;
      this.chat = { ...this.chat, found: !!data.found, entries: all, start, more, earlier, base, running: data.running ?? null, newBelow: f.newBelow };
      cx.notify();
    }
  }

  // UX-113: the view of the chat's list as `at-end: yes|no top-row: <n> offset: <px>`. The scroll handle has no setter and no
  // top item (only scroll_to_item, offset, content_size and viewport_size), so the top row is estimated from the offset.
  chatSpot() {
    const h = this.chatScroll, rows = this.chat ? this.chat.entries.length : 0, all = h.content_size().height;
    const top = rows && all > 0 ? Math.min(rows - 1, Math.floor((h.offset().y / all) * rows)) : 0;
    return `at-end: ${this.chatAtBottom() ? "yes" : "no"} top-row: ${top} offset: ${Math.round(h.offset().y)} content: ${Math.round(all)} view: ${Math.round(h.viewport_size().height)}`;
  }

  // "Load earlier": the 200 entries before the oldest shown (chat.py json <agent> --before <n>), put in front of them
  async loadEarlier(cx) {
    const open = this.chat;
    if (!open?.more || this.demo) return;
    const out = await exec("python3", ["-I", `${this.root}/factory/chat.py`, "json", chatTarget(open), "--before", String(open.start)], { cwd: this.root, timeout: 20000 });
    let data;
    try { data = JSON.parse(out.stdout); } catch { return; }
    if (this.chat?.name !== open.name || !data.found || this.chat.start !== open.start) return;
    this.chat = { ...this.chat, earlier: [...data.entries, ...this.chat.earlier], base: data.start };
    await this.loadChat(cx);
    this.chatJump = false;
    if (this.chat) this.chat.newBelow = false;
  }

  // a file a chat message named, opened in the machine's editor (a picture or PDF in its viewer); only one chat.py found
  openChatFile(path) {
    if (!this.chat?.entries.some((e) => e.paths?.some((p) => p.path === path))) return;
    exec("open", /\.(png|jpe?g|gif|pdf)$/i.test(path) ? [path] : ["-t", path]);
  }

  // true while the chat's list shows its end (or has nothing to scroll)
  chatAtBottom() {
    const h = this.chatScroll;
    return h.offset().y + h.viewport_size().height >= h.content_size().height - 1;
  }

  jumpChat(cx) {
    if (this.chat) this.chat.newBelow = false;
    this.chatJump = true;
    cx.notify();
  }

  // the tallest the message box may be: 200, less on a short panel so the header, the Now bar and Send keep their place
  chatBoxMax() {
    const h = this.heightCap ? Math.min(this.heightCap, this.size.height) : this.size.height;
    return Math.max(60, Math.min(200, h - HEADER - 16 - 28 - 28 - 26 - 32 - 96));
  }

  // the box under a chat: types to this agent through desk.py, which refuses at a prompt. The text stays unless it went.
  sendChat(cx) {
    const c = this.chat;
    const text = (this.chatDrafts.get(c?.name) ?? "").trim();
    if (!text || this.demo || checking() || this.sending) return;
    this.sending = true; // a second Enter or click while it goes would type it twice
    const name = c.name;
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/desk.py`, "type", chatTarget(c), text], { cwd: this.root, timeout: 30000 });
      if (out.code === 0) {
        this.chatSent.set(name, [...(this.chatSent.get(name) ?? []), { text: text.split(/\s+/).join(" "), at: Date.now() }]);
        this.chatDrafts.delete(name);
        if (this.chat?.name === name) { this.chatJump = true; this.putChat(""); this.chatNote = ""; }
      } else if (this.chat?.name === name) {
        this.chatNote = (out.stdout || out.stderr).trim() || "not sent";
      }
      this.sending = false;
      cx.notify();
      if (out.code !== 0) throw new Error(this.chatNote || "not sent");
    });
  }

  // what was sent from here and the transcript does not have yet
  unseen(c) {
    const said = c.entries.filter((e) => e.kind === "said").map((e) => e.text.split(/\s+/).join(" "));
    const left = (this.chatSent.get(c.name) ?? []).filter((m) => !said.some((t) => t.startsWith(m.text.slice(0, 200))));
    this.chatSent.set(c.name, left);
    return left;
  }

  // the bar over a chat: who, status, task, the tool running now, and what it waits for. Status is the desk's own.
  nowBar() {
    const c = this.chat;
    const seat = [...this.floors, BUILDING].flatMap((f) => this.seats(f).map((s) => ({ f, s }))).find(({ s }) => s.name && s.name === c.name);
    const s = seat?.s ?? c.seat, f = seat?.f ?? c.floor;
    const status = s?.status ?? "idle";
    const [colour, mark] = LIT[status] ?? LIT.idle;
    const word = { working: "Working", idle: "Idle", needs: "Needs you", blocked: "Blocked" }[status];
    const task = s?.task ?? (status === "working" ? s?.say : "");
    const tool = c.running && status !== "idle" ? `${c.running.name}${c.running.text ? ` ${c.running.text}` : ""}` : "";
    const asked = (this.state[f?.id]?.questions ?? []).find((q) => `${f.id}-${q.from}` === c.name);
    const waiting = status === "needs" || status === "blocked" || !!asked;
    return v_flex().flex_none().gap(3).px(8).py(5).rounded(7).bg(C.white).border(1).border_color(waiting ? C.ink : C.navy)
      .child(h_flex().gap(8).items_center()
        .child(div().flex_none().px(6).rounded(6).bg(colour).child(label(`${mark} ${word}`.trim(), 11, status === "blocked" || status === "working" ? C.white : C.ink).font_semibold()))
        .child(label(`${roleName(c.role)} · ${f?.name ?? ""}`, 12, C.ink).font_semibold())
        .child(label(task ?? "", 12, C.muted).flex_1().min_w(0).whitespace_normal()))
      .when(!!tool, (e) => e.child(label(`› ${tool} · ${elapsed(c.running.since)}`, 11, C.muted).w_full().min_w(0).whitespace_normal()))
      .when(waiting, (e) => e.child(h_flex().gap(6).items_center()
        .child(label(asked ? asked.text.split(" | ")[0] : status === "needs" ? "Waiting for your approval in the terminal" : (s?.say ?? "Blocked") + (status === "blocked" && this.state[f?.id]?.flagged?.[c.name] ? ` · ${this.state[f.id].flagged[c.name].line}` : ""), 12, C.ink).flex_1().min_w(0).whitespace_normal())
        .when(!!asked, (r) => r.child(button("now-answer", "Answer", (_e, cx) => { this.chat = null; this.show(f, asked); cx.notify(); })))));
  }

  // "Show tool calls" (all runs) or one run, by its first entry's number; both are only for as long as the chat is open
  toggleTools(which) {
    const c = this.chat, runs = toolRuns(c.entries).filter((r) => r.run);
    if (which === "all") c.tools = !c.tools;
    else if (runs[which - 1]) { const k = c.start + runs[which - 1].idx[0]; c.runs.has(k) ? c.runs.delete(k) : c.runs.add(k); }
  }

  chatView() {
    const c = this.chat;
    const said = { said: ["You", C.pale], wrote: [roleName(c.role), C.white], tool: ["", C.surface] };
    const earlier = c.more ? [h_flex().id("chat-earlier-row").flex_none().child(button("chat-earlier", "Load earlier", (_e, cx) => tracked(cx, (cx) => this.loadEarlier(cx))))] : [];
    const unseen = this.unseen(c).map((m, i) => v_flex().id(`chat-unseen-${i}`).w_full().min_w(0).gap(2).p(8).rounded(7).bg(C.pale).border(1).border_color(C.navy)
      .child(label("You · sent, not yet seen", 11, C.muted).font_semibold())
      .child(label(m.text, 13, C.ink).w_full().min_w(0).whitespace_normal()));
    // TextView draws in the app theme's text colours, so it gets that theme's background; it is what can be selected
    const text = (id, body, size, paths, color) => div().w_full().min_w(0).p(5).rounded(5).bg(theme().surface).text_size(size).text_color(color ?? theme().foreground)
      .child(TextView.markdown(id, body).raw_html(false).selectable()
        .on_link_click((url) => { const path = decodeURI(url); if (paths.some((p) => p.path === path)) this.openChatFile(path); }));
    // an open run is cheap: one plain line per call. A TextView (command and result) is drawn only for a call whose Show was pressed.
    const budget = { left: OPEN_CALLS };
    const toolRow = (e, i) => {
      const paths = e.paths ?? [], key = `${c.name}:${c.start + i}`;
      const want = c.calls.has(key), shown = want && budget.left-- > 0, open = shown && this.chatOpen.has(key), fold = shown && e.output ? foldLines(e.output, 3) : null;
      const line = callLine(e.text, CALL_LINE);
      const mark = e.failed ? "✗" : "›", colour = e.failed ? C.red : C.muted;
      return v_flex().id(`chat-${i}`).w_full().min_w(0).gap(2).pl(10)
        .child(h_flex().w_full().min_w(0).gap(6).items_center()
          .child(label(`${mark} ${line}`, 11, colour).flex_1().min_w(0).whitespace_normal())
          .child(button(`chat-call-${i}`, want ? "Hide" : "Show", (_e, cx) => { if (want) c.calls.delete(key); else c.calls.add(key); cx.notify(); })))
        .when(want && !shown, (r) => r.child(label(`Not drawn: ${OPEN_CALLS} results are open already. Hide some.`, 11, C.muted)))
        .when(shown, (r) => r.child(text(`chat-t-${i}`, chatMarkdown(e.text, paths), 11, paths, colour))
          .when(!!fold, (r2) => r2.child(v_flex().w_full().min_w(0).gap(2).pl(10)
            .child(text(`chat-o-${i}`, chatMarkdown(open ? capLines(e.output, OPEN_LINES) : fold.shown, []), 11, [], C.muted))
            .when(open || fold.more > 0, (x) => x.child(h_flex().flex_none().child(button(`chat-fold-${i}`, open ? "Show less" : `Show all (${fold.more} more lines)`,
              (_e, cx) => { if (open) this.chatOpen.delete(key); else this.chatOpen.add(key); cx.notify(); })))))));
    };
    const items = toolRuns(c.entries);
    let runNo = 0;
    const { plan, hidden } = planRuns(items, { all: c.tools, pressed: c.runs, start: c.start, opened: RUNS_OPEN * (1 + (c.runMore ?? 0)), perRun: RUN_CALLS, unlimited: c.more_calls, maxRows: CHAT_ROWS });
    const olderRuns = hidden ? [h_flex().id("chat-runs-more-row").flex_none().child(button("chat-runs-more", `Show ${Math.min(hidden, RUNS_OPEN)} more runs (${hidden} older shut)`, (_e, cx) => { c.runMore = (c.runMore ?? 0) + 1; cx.notify(); }))] : [];
    const rows = [...olderRuns, ...items.flatMap((it, at) => {
      if (it.run) { // one muted row for a run of tool calls: the calls show only when it is open
        const n = ++runNo, k = c.start + it.idx[0], { open } = plan[at];
        const last = it.idx[it.idx.length - 1] === c.entries.length - 1;
        const live = last && c.running ? ` · running ${elapsed(c.running.since)}` : "";
        const head = h_flex().id(`chat-run-${n}`).w_full().min_w(0).gap(4).items_center().cursor_pointer().on_click((_e, cx) => { this.toggleTools(n); cx.notify(); })
          .child(label(`${open ? "▾" : "▸"} ${it.title.split(", ")[0]}`, 11, C.muted))
          .when(it.failed > 0, (r) => r.child(label(`, ${it.failed} failed`, 11, C.red).font_semibold()))
          .child(label(`${it.names}${live}`, 11, C.muted).flex_1().min_w(0).whitespace_normal());
        // flat, like the rows around it: the calls are rows of the list itself, not a column inside a row
        const idx = plan[at].idx; // a long run draws its first RUN_CALLS calls until More is pressed; the whole chat draws CHAT_ROWS at most
        const more = open && idx.length < it.idx.length ? [h_flex().id(`chat-run-more-row-${n}`).flex_none().pl(10).child(button(`chat-run-more-${n}`, `Show ${it.idx.length - idx.length} more calls`, (_e, cx) => { c.more_calls.add(k); cx.notify(); }))] : [];
        return [head, ...(open ? idx.map((i) => toolRow(c.entries[i], i)) : []), ...more];
      }
      const i = it.i, e = c.entries[i], paths = e.paths ?? [];
      if (e.kind === "session") return h_flex().id(`chat-${i}`).w_full().min_w(0).justify_center().child(label(`New session${e.since ? ` · ${e.since.replace("T", " ").slice(0, 16)}` : ""}`, 11, C.muted));
      const who = e.from ? `${e.from}` : said[e.kind][0], when = chatTime(e.at);
      return v_flex().id(`chat-${i}`).w_full().min_w(0).gap(2).p(8).rounded(7).bg(e.from ? C.mint : said[e.kind][1]).border(1).border_color(C.navy)
        .child(label(when ? `${who} · ${when}` : who, 11, C.muted).font_semibold())
        .child(text(`chat-m-${i}`, chatMarkdown(e.cut ? `${e.text}\n… (cut: the rest is in the terminal)` : e.text, paths), 13, paths));
    }), ...unseen];
    rows.unshift(...earlier);
    // scroll_to_item works from the rows' sizes of the last frame, which a list that has just got its rows lacks: the jump
    // stays asked for until a later frame finds the view at the end (at most JUMP_TRIES frames, so it never fights the reader)
    if (this.chatJump && rows.length) {
      if (this.chatTries > 0 && this.chatAtBottom()) this.chatJump = false;
      else if (this.chatTries >= JUMP_TRIES) this.chatJump = false;
      else { this.chatTries++; this.chatScroll.scroll_to_item(rows.length - 1); }
    } else {
      this.chatTries = 0;
      if (c.newBelow && this.chatAtBottom()) c.newBelow = false; // scrolled down by hand
    }
    return v_flex().id("chat").flex_1().min_h(0).min_w(0).p(8).overflow_hidden()
      .on_size_change((size, cx) => { this.chatBox = size; cx.notify(); })
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy).overflow_hidden()
        .on_size_change((size, cx) => { this.chatCard = size; cx.notify(); })
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`Chat · ${roleName(c.role)} (${c.name})`, 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("chat-tools", c.tools ? "Hide tool calls" : "Show tool calls", (_e, cx) => { this.toggleTools("all"); cx.notify(); }))
          .child(button("chat-terminal", machineReason(c.address, this.floors, this.state) ? "Terminal (off)" : "Terminal", () => this.peek(c)))
          .child(button("chat-close", "Close", (_e, cx) => { this.chat = null; cx.notify(); })))
        .child(div().flex_none().max_h(96).overflow_hidden().child(this.nowBar()))
        .child(v_flex().id("chat-entries").flex_1().min_h(0).min_w(0).gap(6).track_scroll(this.chatScroll).overflow_y_scrollbar()
          .children(c.found === false && machineReason(c.address, this.floors, this.state) ? [label(machineReason(c.address, this.floors, this.state), 12, C.muted)]
            : c.found === false ? [label("No conversation found for this agent: open the Terminal to see it", 12, C.muted)]
            : c.found === null ? [label("Loading…", 12, C.muted)] : rows))
        .when(c.newBelow, (e) => e.child(h_flex().flex_none().child(button("chat-new", "New messages ↓", (_e, cx) => this.jumpChat(cx)))))
        .when(!!this.chatNote, (e) => e.child(label(this.chatNote, 12, C.red).flex_none().w_full().min_w(0).whitespace_normal()))
        .child(boxed(Textarea.new(this.chatInput)).max_h(this.chatBoxMax()).overflow_hidden().text_size(13))
        .child(h_flex().flex_none().child(button("chat-send", "Send", (_e, cx) => this.sendChat(cx)))));
  }

  // a click on an agent that wants you: its question if it asked one, else its chat
  answerOrPeek(f, s, cx) {
    // the agent's reported question, even when its desk shows a permission prompt; the first listed is the oldest
    const asked = s.asked ?? (this.state[f.id]?.questions ?? []).find((q) => s.name === `${f.id}-${q.from}`);
    if (!asked) return this.openChat(s, cx, f);
    this.show(f, asked);
    cx.notify();
  }

  open(id, cx) {
    this.docs = null;
    this.ticketList = null;
    this.answering = null;
    this.stack = null;
    this.opened = null;
    this.view = id;
    if (!this.draft.trim()) { this.target = id; this.role = "manager"; } // a half-typed message keeps its recipient
    this.closed = false;
    this.clearNote();
    cx.notify();
  }

  // The inbox box, to a floor's manager. desk.py saves it and never types into an agent showing a prompt
  send(cx) {
    const text = this.draft.trim();
    const floor = [...this.floors, BUILDING].find((f) => f.id === this.target);
    if (!text || !floor) return;
    if (this.nodeComment && floor.machine && text.startsWith(this.nodeComment.start.trim())) { // a comment on a node floor's ticket goes into the node's file
      const words = text.slice(this.nodeComment.start.trim().length).trim();
      if (words) return this.commentNode(this.nodeComment.id, words, cx);
    }
    const role = this.role === "ba" ? "ba" : "manager";
    return this.desk(role === "ba" ? "post-ba" : "post", floor.id, this.later.floor ? `Held for later: ${floor.id}-${role}` : `Sent to ${floor.id}-${role}`, cx, text, () => { this.putDraft(""); this.draft = ""; this.role = "manager"; }, this.later.floor);
  }

  // desk.py's id for a question on show
  idOf(f, q) {
    return this.order?.questions.find((r) => r.floor === f.id && r.from === q.from && r.text === q.text)?.id;
  }

  // UX-094: NEW / UPDATED marks. The mark clears when the item is opened; what was seen is kept in factory/state/seen.json
  async loadSeen(cx) {
    if (this.demo || checking() || !this.root) { this.seen = {}; return; }
    let text = "";
    try { text = await readTextFile(`${this.root}/factory/state/seen.json`); } catch { /* none yet: all new */ }
    this.onDisk.seen = text || null;
    this.seen = seenParse(text);
    cx.notify();
  }

  // `marks-restart`: forget what is in memory and read the seen state back as a panel start does (from the file; in the demo, from what it would have written)
  async restartSeen(cx) {
    const text = seenText(this.seen);
    this.seen = null;
    if (this.demo || checking() || !this.root) this.seen = seenParse(text);
    else await this.loadSeen(cx);
    cx.notify();
  }

  markItems() {
    return [...(this.order?.questions ?? []), ...(this.order?.todos ?? [])].filter((r) => !this.held(r.id));
  }

  marks() {
    return marksOf(this.markItems(), this.seen);
  }

  see(id, cx) {
    const r = id && this.markItems().find((x) => x.id === id);
    if (!r || !this.seen) return;
    this.seen = seenAfter(this.seen, id, r.text);
    const text = seenText(this.seen);
    if (!this.demo && !checking() && this.root) {
      writeTextFile(`${this.root}/factory/state/seen.json`, text, this.onDisk.seen).then(() => { this.onDisk.seen = text; })
        .catch(() => readTextFile(`${this.root}/factory/state/seen.json`).then((t) => { this.onDisk.seen = t; }).catch(() => {}));
    }
    cx?.notify();
  }

  markTag(id, marks) {
    const m = marks.get(id);
    return m ? div().id(`mark-${id}`).px(5).rounded(4).bg(m === "new" ? C.red : C.amber).child(label(m === "new" ? "NEW" : "UPDATED", 10, C.white).font_semibold()) : null;
  }

  // `marks-state` (clipboard `new: n; updated: n`), `marks-reword` (change the first sample question), `marks-open-first`
  marksCmd(op, cx) {
    const marks = this.marks();
    if (op === "state") { const v = [...marks.values()]; this.copy(`new: ${v.filter((x) => x === "new").length}; updated: ${v.filter((x) => x === "updated").length}`, cx); return; }
    if (op === "reword") { const q = this.order?.questions?.[0]; if (q) { const old = q.text; q.text = `${old} (reworded)`; this.state = { ...this.state, [q.floor]: { ...(this.state[q.floor] ?? {}), questions: this.state[q.floor].questions.map((x) => x.text === old ? { ...x, text: q.text } : x) } }; cx.notify(); } return; }
    if (op === "forget") { this.seen = {}; cx.notify(); return; }
    if (op === "restart") { this.restartSeen(cx); return; }
    const first = this.markItems().find((r) => marks.has(r.id));
    if (first) this.see(first.id, cx);
  }

  draftKey({ f, q, todo }) {
    return todo ? `todo ${todo}` : JSON.stringify([f.id, q.from, q.text]);
  }

  // UX-093: a press outside the answer dialog's card closes it; what is typed stays as a draft (keep) for the next open
  clickOff(cx) {
    if (!this.answering) return;
    this.keep();
    this.answering = null; this.stack = null;
    cx.notify();
  }

  // opens the answer dialog on a question or a to-do, with what was last typed and ticked there
  show(f, q, todo) {
    this.answering = { f, q, todo };
    this.see(todo ?? this.idOf(f, q));
    const asked = todo ? { choices: [], any: false } : parseQuestion(q.text);
    const { reply = "", picked = preselected(asked.choices, asked.any) } = this.drafts.get(this.draftKey(this.answering)) ?? {};
    this.reply = reply;
    this.picked = picked;
    this.putReply(reply);
  }

  // what is typed and not sent: saved under factory/state (gitignored, never leaves this machine) every few seconds,
  // when a reload countdown ends, and put back when the panel starts
  typed() {
    return draftsOf({ message: this.draft, answers: [...this.drafts], chats: [...this.chatDrafts], replies: [...this.followUps] });
  }

  async saveDrafts(cx) {
    if (this.demo || checking() || !this.root) return;
    const text = draftsText(this.typed());
    if (text === this.onDisk.drafts) return;
    try {
      await writeTextFile(`${this.root}/factory/state/drafts.json`, text, this.onDisk.drafts);
      this.onDisk.drafts = text;
    } catch (e) {
      try { this.onDisk.drafts = await readTextFile(`${this.root}/factory/state/drafts.json`); } catch { /* next time */ }
    }
  }

  async restore(cx) {
    if (this.demo || checking() || !this.root) return;
    try {
      this.onDisk.drafts = await readTextFile(`${this.root}/factory/state/drafts.json`);
      if (!this.onDisk.drafts) return;
      const d = restoredDrafts(this.onDisk.drafts, { message: this.draft, answers: this.drafts, chats: this.chatDrafts, replies: this.followUps });
      if (d.message && d.message !== this.draft) { this.draft = d.message; this.putDraft(d.message); }
      this.drafts = d.answers;
      this.chatDrafts = d.chats;
      this.followUps = d.replies;
      if (this.opened && !this.followText && this.followUps.get(this.opened.id)) { this.followText = this.followUps.get(this.opened.id); this.putFollow(this.followText); }
      cx.notify();
    } catch (e) {
      this.fail(`Saved drafts not read: ${e.message ?? e}`);
    }
  }

  // `herdr-app do factory.reload` (the building manager asking): always a 30 second countdown with Not now (never at once;
  // only the Reload button reloads with no banner). The answer is in factory/state/reload.json: { answer: go | counting | refused | later | never, at, again_after }
  askReload(cx) {
    const now = Date.now();
    const answer = this.reloadAsk.request(now);
    this.answerReload(answer, cx);
  }

  countdown(cx) {
    if (this.reloadAsk.due === null) return;
    if (this.reloadAsk.tick(Date.now())) {
      this.reloadAsk.done();
      this.saveDrafts(cx).then(() => this.answerReload("go", cx)).then(() => this.selfReload());
    }
    cx.notify();
  }

  // the Reload button: go ahead now, whatever was refused before (the way out of "never")
  reloadNow(cx) {
    this.reloadAsk.pressed();
    this.saveDrafts(cx).then(() => this.answerReload("go", cx, "button")).then(() => this.selfReload());
    cx.notify();
  }

  // a reload the human started: switch the layout away and back, detached, about a second after this returns
  selfReload() {
    if (this.demo || checking() || !this.root) return;
    exec("sh", ["-c", 'nohup sh -c "sleep 1; herdr-app do layout.switch --name main; herdr-app do layout.switch --name factory" >/dev/null 2>&1 &'], { cwd: this.root });
  }

  notNow(cx) {
    this.reloadAsk.notNow(Date.now());
    this.answerReload("refused", cx);
    cx.notify();
  }

  async answerReload(answer, cx, by = null) {
    if (this.demo || checking() || !this.root) return;
    const now = Math.floor(Date.now() / 1000);
    const text = `${JSON.stringify({ answer, ...(by ? { by } : {}), at: now, refused: this.reloadAsk.refused, again_after: answer === "refused" || answer === "later" ? Math.ceil(this.reloadAsk.notBefore / 1000) : null })}\n`;
    const path = `${this.root}/factory/state/reload.json`;
    try {
      this.onDisk.reload = await readTextFile(path);
      await writeTextFile(path, text, this.onDisk.reload);
      this.onDisk.reload = text;
    } catch (e) {
      this.fail(`Reload answer not written: ${e.message ?? e}`);
    }
  }

  // ---- updates from `upstream` (factory/update.py): check, tell, apply -------------------------------------
  async readUpdate(cx) {
    if (this.demo || !this.root) return;
    let next = {};
    try { next = JSON.parse((await readTextFile(`${this.root}/factory/state/update.json`)) || "{}"); } catch { /* none yet */ }
    if (JSON.stringify(next) !== JSON.stringify(this.updateState ?? {})) { this.updateState = next; cx.notify(); }
  }

  // word: check | apply | later | undo. check does nothing without an `upstream` remote (the script knows).
  async runUpdate(word, cx) {
    if (this.demo || checking() || !this.root || this.updating) return;
    this.updating = word;
    cx.notify();
    // a click's cx is valid only during the click: the rest runs on the spawned task's own cx
    return tracked(cx, async (cx) => {
      try {
        await exec("python3", ["-I", `${this.root}/factory/update.py`, word], { cwd: this.root, timeout: 1500000 });
      } catch (e) {
        if (word !== "check") this.fail(`Update ${word} failed: ${e.message ?? e}`);
      }
      this.updating = null;
      await this.readUpdate(cx);
      cx.notify();
    });
  }

  updateBar() {
    const a = updateOffer(this.updateState);
    const busy = !!this.updating;
    const guard = a.guard?.length ? ` It changes ${a.guard.join(", ")}: only you can apply it.` : "";
    const first = (a.changelog ?? "").split("\n").filter((l) => l.startsWith("- ")).slice(0, 3).join("  ");
    return h_flex().id("update-banner").flex_none().px(10).py(6).gap(10).items_center().bg(C.gold).border_b(1).border_color(C.ink)
      .child(label(busy ? "Updating…" : `v${String(a.version).replace(/^v/, "")} is available.${guard} ${first}`, 12, C.ink).font_semibold())
      .child(div().flex_1())
      .when(!busy, (e) => e.child(button("update-now", "Update now", (_e, cx) => this.runUpdate("apply", cx)).bg(C.cream))
        .child(button("update-later", "Later", (_e, cx) => this.runUpdate("later", cx)).bg(C.cream)));
  }

  reloadBar() {
    const left = this.reloadAsk.left(Date.now());
    return h_flex().id("reload-popup").absolute().top(HEADER).left(0).right(0).px(10).py(6).gap(10).items_center().bg(C.gold).border_b(1).border_color(C.ink)
      .child(label(`The panel reloads in ${left} ${left === 1 ? "second" : "seconds"}. What you have typed is saved and comes back.`, 12, C.ink).font_semibold())
      .child(div().flex_1())
      .child(button("reload-go", "Reload now", (_e, cx) => this.reloadNow(cx)).bg(C.cream))
      .child(button("reload-not-now", "Not now", (_e, cx) => this.notNow(cx)).bg(C.cream));
  }

  keep() {
    if (this.answering && !this.answering.done) this.drafts.set(this.draftKey(this.answering), { reply: this.reply, picked: this.picked });
  }

  pick(picked) {
    this.picked = picked;
    this.keep();
  }

  // drops the draft once it has gone, and closes the dialog if it is still the one open
  answered(of) {
    const key = this.draftKey(of);
    this.drafts.delete(key);
    this.leave(of);
  }

  dismiss(f, q, cx) {
    const id = this.idOf(f, q);
    if (!id) return this.desk("dismiss", id, "Dismissed", cx);
    this.hold("dismiss", id, "Dismissed", cx, () => this.answered({ f, q }));
    this.leave({ f, q }); // its draft stays for Undo
  }

  // Out of date (UX-065): the floor's manager is told to update or withdraw it, after the same undo window
  outdated(f, q, cx) {
    const id = this.idOf(f, q);
    if (!id) return this.desk("outdated", id, "Marked out of date", cx);
    this.hold("outdated", id, "Out of date", cx, () => this.answered({ f, q }));
    this.leave({ f, q });
  }

  // Dismiss and Done act ten seconds later, so a slip can be undone: the card is hidden meanwhile
  // and the agent is told only when the time is up
  hold(verb, id, said, cx, then) {
    this.pending.hold(`${verb} ${id}`, { verb, id, said, then }, Date.now());
    cx.notify();
  }

  undo(key, cx) {
    if (this.pending.undo(key)) cx.notify();
  }

  // applies what has waited out its time (all of it, when asked)
  flush(cx, all) {
    for (const p of this.pending.expired(Date.now(), all)) this.desk(p.verb, p.id, p.said, cx, "", p.then);
  }

  held(id) {
    return [...this.pending.items.values()].some((p) => p.id === id);
  }

  // demo: three questions and three to-dos raised 5 minutes, 3 hours and 2 days ago
  agesSample(cx) {
    const f = this.floors[0];
    if (!f) return;
    const now = Date.now() / 1000;
    const at = [300, 3 * 3600, 2 * 86400].map((s) => now - s);
    const questions = at.map((a, i) => ({ from: "ba", text: `Sample question ${i + 1}?`, at: a }));
    this.state = { ...this.state, [f.id]: { ...(this.state[f.id] ?? {}), questions: questions.map(({ from, text }) => ({ from, text })) } };
    this.order = { ...(this.order ?? {}), questions: questions.map((q, i) => ({ ...q, id: `age-q${i}`, floor: f.id })),
      todos: at.map((a, i) => ({ id: `age-${i}`, floor: f.id, from: "ba", text: `Sample to-do ${i + 1} | why | steps | done when`, at: a })) };
    cx.notify();
  }

  // when a listed question was first seen (UX-104)
  askedAt(q) {
    return (this.order?.questions ?? []).find((r) => r.from === q.from && r.text === q.text)?.at;
  }

  askRows() {
    const rows = [...this.floors, BUILDING].flatMap((f) => this.waiting(f, "needs"));
    const ranked = this.order?.questions ?? [];
    const rank = ({ f, q }) => (q ? ranked.findIndex((r) => r.floor === f.id && r.from === q.from && r.text === q.text) : -1);
    return rows.sort((a, b) => rank(a) - rank(b));
  }

  // the header's total: questions waiting for you over every floor; pressing it opens the one at the top of NEEDS YOU
  openTop(cx) {
    const rows = this.visible(this.askRows()).filter((r) => r.q);
    if (!rows.length) return;
    this.open(rows[0].f.id, cx);
    this.stackRows = new Map(rows.map((r) => [stackKey(r.f, r.q), r]));
    this.stack = stackOf(rows.map((r) => stackKey(r.f, r.q)));
    this.show(rows[0].f, rows[0].q);
  }

  // the stack's keys still waiting for you (answered elsewhere drops out)
  stackLive() {
    return this.visible(this.askRows()).filter((r) => r.q).map((r) => stackKey(r.f, r.q));
  }

  // opens the stack's question with this key: answered ones read-only
  showStack(key) {
    const row = this.stackRows.get(key);
    const it = this.stack.items.find((i) => i.key === key);
    if (!row) return;
    if (it?.done) this.answering = { f: row.f, q: row.q, done: true };
    else this.show(row.f, row.q);
  }

  // Undo of a dismissed one: it is open again, in the stack and in the box
  stackReopen(f, q) {
    const it = this.stack?.items.find((i) => i.key === stackKey(f, q));
    if (it) it.done = false;
    this.show(f, q);
  }

  // Previous (-1) or Next (1) in the stack
  stackGo(dir, cx) {
    if (!this.stack || !this.answering) return;
    this.keep();
    const key = stackMove(this.stack, this.stackLive(), dir);
    if (key) this.showStack(key);
    cx.notify();
  }

  // the question in the box is finished: the next open one takes its place, and after the last the box closes
  leave(of) {
    const key = stackKey(of.f, of.q);
    const on = this.answering && this.draftKey(this.answering) === this.draftKey(of);
    const next = this.stack ? stackAnswered(this.stack, this.stackLive(), key) : undefined;
    if (!on) return;
    if (next) { this.showStack(next); return; }
    this.answering = null;
    if (next === null) this.stack = null;
  }

  visible(rows) {
    return rows.filter(({ f, q }) => !(q && this.held(this.idOf(f, q))));
  }

  visibleTodos() {
    return (this.order?.todos ?? []).filter((t) => !this.held(t.id));
  }

  // the slim row that stands where a Dismiss or Done card was, until its undo window ends
  undoRow(id, name) {
    const entry = [...this.pending.items].find(([, p]) => p.id === id);
    if (!entry) return null;
    const [key, p] = entry;
    return h_flex().id(`${name}-held`).flex_none().gap(8).items_center().px(8).py(5).bg(C.navy)
      .child(div().flex_1().min_w(0).child(label(`${p.said}. ${Math.max(1, Math.ceil((p.due - Date.now()) / 1000))}s`, 12, C.cream)))
      .child(div().id(`undo-${key}`).flex_none().px(10).py(3).rounded(5).bg(C.cream).border(1).border_color(C.gold).cursor_pointer()
        .hover((st) => st.bg(C.white)).on_click((_e, cx) => this.undo(key, cx)).child(label("Undo", 13, C.ink).font_semibold()));
  }

  // listed sent messages on one floor with a reply not marked as read (an answer the list no longer shows is not counted)
  unread(id) {
    return (this.order?.sent ?? []).filter((m) => m.floor === id && m.reply && m.listed !== false).length;
  }

  // community drafts waiting for Send on one floor (desk.py counts the files)
  draftCount(id) {
    return this.order?.drafts?.[id] ?? 0;
  }

  // sent messages on one floor still without a reply after 15 minutes (replies.py decides)
  unanswered(id) {
    return (this.order?.sent ?? []).filter((m) => m.floor === id && m.waiting).length;
  }

  // opens the reading dialog; it changes nothing about the message (Mark as read, or a sent reply, takes it off the list)
  read(m, cx) {
    this.opened = m;
    this.followText = this.followUps.get(m.id) ?? "";
    this.followNote = "";
    this.putFollow(this.followText);
    cx.notify();
  }

  // the message is read: it and its badge go (a message with no reply yet stays)
  markSeen(m) {
    if (!m.reply) return;
    this.order = { ...this.order, sent: afterOpening(this.order.sent, m) };
    if (!this.demo && !checking()) exec("python3", ["-I", `${this.root}/factory/desk.py`, "seen", m.id], { cwd: this.root, timeout: 30000 });
  }

  // answers the open message's reply: the agent it was sent to, else its manager, with the earlier exchange in the file.
  // The old message stays listed until the send succeeds
  sendFollow(cx) {
    const m = this.opened, text = this.followText.trim();
    if (!m || m.todo || !m.reply || !text || this.demo || checking()) return;
    const earlier = m.text, said = m.reply.replace(/^([\w-]+): /, "");
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/desk.py`, "followup", m.floor, m.to, earlier, said, text], { cwd: this.root, timeout: 30000 });
      if (out.code !== 0) {
        this.followNote = (out.stdout || out.stderr).trim() || "not sent";
        cx.notify();
        throw new Error(this.followNote);
      }
      this.followUps.delete(m.id);
      this.markSeen(m);
      this.opened = null;
      this.done("Reply sent");
      await this.refresh(cx);
      cx.notify();
    });
  }

  // a to-do in the same reading window, whole: it scrolls, selects and copies, and its files are links
  readTodo(t, cx) {
    this.see(t.id, cx);
    this.opened = { todo: true, id: t.id, floor: t.floor, to: t.from, text: t.text };
    cx.notify();
  }

  // FA-050: a plan opens in the same reading window, with the comment box and Approve / Changes. desk.py finds the file and sends the message
  planOpen(id, cx) {
    if (this.demo || checking() || !this.root) { this.opened = { todo: true, plan: true, id, floor: "demo", to: "manager", text: `---\nplan_for: ${id}\nstatus: planned\n---\n## Outcome\nA sample plan.\n## Exercise\n\`herdr-app do factory.plan-${id}\`` }; cx.notify(); return; }
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/desk.py`, "plan-open", id], { cwd: this.root, timeout: 30000 });
      if (out.code !== 0) { this.fail((out.stdout || out.stderr).trim()); cx.notify(); return; }
      const got = JSON.parse(out.stdout);
      const text = got.text.replace(/^---\n([\s\S]*?)\n---\n/, (_m, head) => `${head.split("\n").map((l) => `- ${l}\n`).join("")}\n`);
      this.opened = { todo: true, plan: true, id, floor: got.floor, to: "manager", text };
      this.followNote = "";
      cx.notify();
    });
  }

  planPress(way, cx) {
    const m = this.opened, text = (this.followText ?? "").trim();
    if (!m?.plan || this.demo || checking()) return;
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/desk.py`, "plan", m.id, way, ...(text ? [text] : [])], { cwd: this.root, timeout: 30000 });
      if (out.code !== 0) { this.followNote = (out.stdout || out.stderr).trim() || "not sent"; cx.notify(); throw new Error(this.followNote); }
      this.followUps.delete(m.id); this.followText = ""; this.putFollow("");
      this.opened = null;
      this.done(way === "approve" ? "Plan approved" : "Changes sent");
      await this.refresh(cx);
      cx.notify();
    });
  }

  // Escalate (UX-095): the item goes to its floor's manager and the building manager; it stays open.
  // Already escalated: the first press asks ("Send again?"), the second sends.
  escalate(id, cx) {
    if (!id) { this.fail("Nothing to escalate yet: this item has no id"); cx.notify(); return; }
    const again = this.escalatedIds().includes(id);
    if (again && this.escalateAsk !== id) { this.escalateAsk = id; cx.notify(); return; }
    this.escalateAsk = null;
    if (!this.demo && !checking()) {
      return this.desk("escalate", id, "Escalated to the managers", cx, again ? "--again" : "", () => { this.order = { ...this.order, escalated: [...new Set([...this.escalatedIds(), id])] }; });
    }
    this.order = { ...this.order, escalated: [...new Set([...this.escalatedIds(), id])] };
    cx.notify();
  }

  escalatedIds() {
    return this.order?.escalated ?? [];
  }

  escalateButton(name, id) {
    const text = this.escalateAsk === id ? "Send again?" : this.escalatedIds().includes(id) ? "Escalated" : "Escalate";
    return button(name, text, (_e, cx) => this.escalate(id, cx));
  }

  // Close (UX-095): stop waiting and leave the list; History keeps it. Acts after ten seconds, so Undo works
  closeMessage(m, cx) {
    this.hold("close", m.id, "Closed", cx);
    if (this.opened?.id === m.id) this.opened = null;
    cx.notify();
  }

  // Stop waiting. Quietly, so the note under the inbox stays
  mark(command, m, cx) {
    const sent = this.order.sent.map((x) => (x.id === m.id ? { ...x, waiting: false } : x));
    this.order = { ...this.order, sent };
    this.opened = { ...m, waiting: false };
    if (!this.demo && !checking()) exec("python3", ["-I", `${this.root}/factory/desk.py`, command, m.id], { cwd: this.root, timeout: 30000 });
    cx.notify();
  }

  markAll(cx) {
    this.order = { ...this.order, sent: this.order.sent.filter((x) => !x.reply) };
    if (!this.demo && !checking()) exec("python3", ["-I", `${this.root}/factory/desk.py`, "seen-all"], { cwd: this.root, timeout: 30000 });
    cx.notify();
  }

  // ---- left: the building from outside -------------------------------------

  summary(f) {
    const seats = this.seats(f);
    const working = seats.filter((s) => s.status === "working").length;
    const ci = this.ciRed(f);
    const blocked = this.waiting(f, "blocked").filter(({ s }) => s.role !== "CI").length;
    const asks = this.waiting(f, "needs").length;
    const text = signText({ asks, blocked, ci, working, staffed: seats.some((s) => s.staffed), why: this.state?.[f.id]?.notReady ?? "", parked: !!this.parkedOf(f) });
    // the colour follows the most urgent state: for you, blocked or failing CI, working, idle
    const color = asks ? "#8A5A00" : blocked || ci ? C.red : working ? C.green : C.muted;
    return { text, color };
  }

  // FA-175: why and what wakes a floor the timer parked; `park-demo` shows it on the first floor without a real one
  parkedOf(f) {
    if (this.parkDemo) return f.id === this.floors[0]?.id ? { why: "reported idle twice with nothing changed", wakes: "a ticket changes, a question is answered, you write to it, or someone starts it" } : null;
    return this.state?.[f.id]?.parked ?? null;
  }

  // the meeting room's one-line state: how many meetings are on now, and what about
  meetingSummary() {
    const on = this.meetings.filter((m) => m.active);
    return on.length ? { text: on.length > 1 ? `${on.length} meetings on` : `On: ${on[0].topic}`, color: C.green, on }
      : { text: "no meeting", color: C.muted, on };
  }

  building(w, h, scroll = false) { // scroll: the narrow stacked layout (UX-162)
    const demo = this.towerDemo; // `do factory.tower-<n>[-red][-seats-<m>]`: n sample floors, for looking at the drawing (UX-119)
    const floors = demo ? Array.from({ length: demo.floors }, (_, i) => ({ id: `tower-${i}`, name: `Floor ${i + 1}`, tower: i })) : this.floors;
    const n = floors.length;
    const seatsOf = (f) => f.tower === undefined ? this.seats(f) : Array.from({ length: demo.seats }, (_, i) => ({ role: "DEV", staffed: true, status: i === 9 ? "blocked" : ["working", "idle", "needs", "blocked"][i % 4] })); // the 10th always wants attention, so 9 vs 10 seats differ
    const redOf = (f) => f.tower === undefined ? this.ciRed(f) : demo.red && f.tower === 0;
    const large = this.largeStorey, plan = storeyPlan(large), WINDOWS = large ? WINDOWS_ART : plan.windows; // the painted windows, in the storey picture (large) or the old placed frame
    const X = 190, TOP = 8; // signs sit left of X
    const tower = large ? towerPlan(n + (BOSS_STOREY ? 1 : 0), X, TOP, BOSS_STOREY) : null; // UX-119: roof, storeys and base fitted to one width; storey 0 is the Building's own, floors follow it one to one
    const STEP = large ? Math.round(tower.step) : plan.step;
    const FLOORS = TOP + 95; // where the highest project floor starts, below the building manager's
    const width = X + (large ? 460 : 504), total = large ? tower.total : FLOORS + STEP * Math.max(0, n - 1) + 504;
    const k = buildingScale(w, h, width, total, scroll);
    const q = (v) => Math.round(v * k);
    const img = picture(q);
    const scene = div().relative().w(q(width)).h(q(total));
    const top = [...floors].reverse(); // top storey first
    const si = (j) => j + (BOSS_STOREY ? 1 : 0); // index of floor j among the tower storeys
    const oy = (j) => large ? (si(j) < 0 ? tower.storeys[0].y - tower.step : tower.storeys[si(j)].y) : FLOORS + j * STEP; // j = -1 is the Building's storey
    const bossY = large ? TOP : FLOORS - 70;
    const boss = this.seats(BUILDING)[0], lit = boss.staffed && LIT[boss.status];
    const bossSeats = demo ? [{ staffed: true, status: "working" }, { staffed: true, status: "needs" }, { staffed: true, status: "idle" }] : this.seats(BUILDING);
    if (large) { const f = tower.pieces.foundation; scene.child(img("foundation", f.x, f.y, f.w, f.h)); }
    if (large) scene.child(img("storey-large-red", 0, 0, 1, 1).opacity(0.01)); // warm the red picture, so a floor that turns red is never one frame of bare foundation (UX-146)
    else if (n) scene.child(img("ground", X - 76, oy(n - 1) + 110, 576, 394));
    // bottom storey first, so each one sits on the one below
    for (let j = n - 1; j >= (large && BOSS_STOREY ? -1 : 0); j--) {
      const f = j < 0 ? BUILDING : top[j], y = oy(j); // large: the Building's own storey is drawn last of these, right under the roof
      if (large && j < 0) { // the Building's own storey: the ornate dark one with the balcony, no panes; its state is the lamp on its sign
        const b = tower.boss; scene.child(img("storey-manager", b.x, y + b.y, b.w, b.h));
        continue;
      }
      const slab = large && (f.tower === undefined ? f.machine : demo.remote && f.tower === 0) ? remoteSlabName(f.tower === undefined ? this.apps[`remote:${f.id}`] : { terminals: demo.remote === "fine" ? [{}] : [] }) : null; // UX-132
      if (slab) { const b = remoteSlabBox(slab, tower.storeys[si(j)].x, y); scene.child(img(slab, b.x, b.y, b.w, b.h)); }
      else scene.child(large ? img(plan.names[redOf(f) ? 1 : 0], tower.storeys[si(j)].x, y, tower.size.w, tower.size.h) // a CI-red floor's wall is the red storey picture; its panes keep their state colours
        : img(plan.names[redOf(f) ? 1 : 0], X + plan.dx, y + plan.dy, plan.w, plan.h));
      // a window per agent; anyone waiting who has no window takes an idle one's
      const seats = j < 0 ? bossSeats : seatsOf(f), count = slab ? SLAB_WINDOWS.length : WINDOWS.length, shown = seats.slice(0, count);
      for (const s of seats.slice(count).filter((s) => s.status === "needs" || s.status === "blocked")) {
        const spare = shown.findIndex((o) => !o.staffed || o.status === "idle");
        if (spare >= 0) shown[spare] = s;
      }
      shown.forEach((s, i) => {
        if (slab) { // UX-148: the slab's own eight holes; a broken remote floor shows no live panes
          const pane = slab === "remote-broken" ? null : paneOf(i, s.staffed ? s.status : null);
          if (!pane) return;
          const sb = remoteSlabBox(slab, tower.storeys[si(j)].x, y), p = slabPaneBox(i);
          scene.child(img(pane, sb.x + p.x, sb.y + p.y, p.w, p.h));
          return;
        }
        const on = s.staffed && LIT[s.status];
        if (large) { // the state is the human's window pane on the painted window (no second picture over it); the pane is exactly the painted hole
          const pane = paneOf(i, s.staffed ? s.status : null);
          if (!pane) return;
          const b = paneBox(i);
          scene.child(img(pane, tower.storeys[si(j)].x + b.x, y + b.y, b.w, b.h));
          return;
        }
        if (!on) return;
        const [wx, wy] = WINDOWS[i];
        scene.child(img(`lit-${s.status}-${i}`, X + wx - 18, y + wy - 32, 36, 64));
        // a mark as well as a colour on the ones that want attention
        if (LIT[s.status][1]) {
          scene.child(div().absolute().left(q(X + wx - 10)).top(q(y + wy - 13)).w(q(20)).h(q(26)).flex().items_center().justify_center()
            .child(label(LIT[s.status][1], Math.max(8, q(24)), C.ink).font_semibold()));
        }
      });
    }
    if (large) { const r = tower.pieces.roof; scene.child(img("rooftop", r.x, r.y, r.w, r.h)); }
    else { scene.child(img("storey-manager", X - 29, bossY - 43, 486, 396)); scene.child(img("roof", X - 4, bossY - 17, 436, 262)); }
    if (lit && !large) {
      const [bx, by] = large ? [X + 132, bossY + 142] : [X + 204, bossY + 232]; // the door
      scene.child(div().absolute().left(q(bx)).top(q(by)).w(q(large ? 12 : 20)).h(q(large ? 22 : 30)).rounded(2).bg(lit[0])
        .flex().items_center().justify_center().child(label(lit[1], Math.max(7, q(large ? 11 : 18)), C.white).font_semibold()));
    }
    const rows = large ? hitRows(tower) : null; // UX-143: one click row per storey, on the panes
    [BUILDING, ...top].forEach((f, k2) => {
      const j = k2 - 1, y = j < 0 && !large ? FLOORS - 95 : oy(j), sum = f.tower === undefined ? this.summary(f) : { text: demo.red && f.tower === 0 ? "CI failing" : "working", color: C.muted }, selected = f.id === this.view;
      scene.child(v_flex().id(`sign-${f.id}`).absolute().left(q(4)).top(q(y + (large ? 150 : 135))).w(q(X - 16)).h(q(large ? 58 : 88)).px(q(6)).justify_center()
        .bg(selected ? C.pale : C.white).rounded(6).border(2).border_color(selected ? C.gold : redOf(f) ? C.red : C.navy).cursor_pointer()
        .on_click((_e, cx) => this.open(f.id, cx))
        .child(h_flex().gap(q(6)).items_center().min_w(0)
          .when(large && j < 0 && !!lit, (e) => e.child(div().flex_none().w(q(10)).h(q(10)).rounded(q(5)).bg(lit[0]))) // the building manager's lamp, beside the name
          .child(label(f.name, Math.max(9, q(large ? 18 : 21)), C.ink).font_semibold().truncate().flex_1().min_w(0)))
        .child(h_flex().gap(q(6)).items_center().min_w(0)
          .child(label(sum.text, Math.max(8, q(large ? 16 : 20)), sum.color).truncate().flex_1().min_w(0))
          .when(!!this.unread(f.id) || !!this.unanswered(f.id) || !!this.draftCount(f.id), (e) => e.child(h_flex().flex_none().gap(q(4))
          .when(!!this.draftCount(f.id), (row) => row.child(div().px(q(7)).rounded(q(12)).bg(C.link)
            .child(label(`✎ ${this.draftCount(f.id)}`, Math.max(8, q(17)), C.white).font_semibold())))
          .when(!!this.unanswered(f.id), (row) => row.child(div().px(q(7)).rounded(q(12)).border(1).border_color(C.ink).bg(C.gold)
            .child(label(`◌ ${this.unanswered(f.id)}`, Math.max(8, q(17)), C.ink).font_semibold())))
          .when(!!this.unread(f.id), (row) => row.child(div().px(q(7)).rounded(q(12)).bg(C.red)
            .child(label(`● ${this.unread(f.id)}`, Math.max(8, q(17)), C.white).font_semibold())))))));
      const row = large ? rows[Math.max(0, si(j))] : null;
      scene.child(div().id(`wall-${f.id}`).absolute().left(q(X)).top(q(row ? row.top : y + 170)).w(q(large ? 278 : 428)).h(row ? q(row.bottom) - q(row.top) : q(STEP))
        .cursor_pointer().on_click((_e, cx) => this.open(f.id, cx)));
    });
    // the meeting room: a sign on the lawn, with a green lamp while a meeting is on
    const mt = this.meetingSummary(), msel = this.view === MEETING.id;
    scene.child(h_flex().id("sign-meeting-room").absolute().left(q(large ? width - 190 : width - 200)).top(q(large ? total - 100 : total - 120)).w(q(large ? 180 : 190)).h(q(large ? 70 : 88)).px(q(6)).gap(q(6)).items_center()
      .bg(msel ? C.pale : C.white).rounded(6).border(2).border_color(msel ? C.gold : C.navy).cursor_pointer()
      .on_click((_e, cx) => this.open(MEETING.id, cx))
      .child(div().flex_none().w(q(22)).h(q(22)).rounded(q(11)).border(2).border_color(C.ink).bg(mt.on.length ? BORDER.working : C.white))
      .child(v_flex().flex_1().min_w(0)
        .child(label(MEETING.name, Math.max(9, q(21)), C.ink).font_semibold().truncate())
        .child(label(mt.text, Math.max(8, q(19)), mt.color).truncate())));
    // an unread edition of the newspaper lies by the front door; pressing it opens the gazette like the side card (UX-083)
    const unread = this.gazette.find((e) => !e.read);
    if (unread) {
      const sum = paperSummary(unread, (f) => this.floorName(f));
      scene.child(v_flex().id("building-gazette").absolute().left(q(X + 10)).top(q(total - 170)).w(q(200)).py(q(6)).px(q(6)).gap(q(2))
        .bg("#FBF8EE").rounded(4).border(1).border_b(4).border_color(C.ink).cursor_pointer()
        .on_click((_e, cx) => this.pressPaper("open", cx))
        .child(label("The Factory Gazette", Math.max(8, q(17)), C.ink).font_family("Georgia").font_bold().truncate())
        .child(label(sum.waiting ? `${sum.waiting} for you` : "New edition", Math.max(8, q(18)), sum.waiting ? C.red : "#55544C").font_semibold().truncate())
        .children(sum.lines.slice(0, 3).map((t, i) => label(t, Math.max(8, q(16)), "#55544C").truncate()))
        .child(label("Open the full page", Math.max(8, q(16)), C.navy).truncate()));
    }
    if (scroll) return v_flex().id("building-scroll").flex_1().min_h(0).items_center().track_scroll(this.buildScroll).overflow_y_scroll().bg(C.navy).child(scene.flex_none()).child(div().id("building-end").flex_none().h(1)); // building-end: the last child, so scroll-building bottom has an item to reveal. flex_none: the drawing keeps its full height, else it shrinks to the pane and nothing scrolls
    return v_flex().flex_1().items_center().justify_center().overflow_hidden().bg(C.navy).child(scene);
  }

  // the Claude plan's limits, and how fast the factory is using them
  meters(link = true) {
    const u = this.demo ? { five: 27, week: 33, perHour: 12, floors: {} } : this.usage;
    const floor = this.floors.find((f) => f.id === this.view);
    const pace = floor && u?.floors?.[floor.id];
    const row = (name, used) => h_flex().gap(8).items_center()
      .child(div().w(48).flex_none().child(label(name, 11, C.ink).font_semibold()))
      .child(div().flex_1().h(10).rounded(3).border(1).border_color(C.navy).bg(C.white).overflow_hidden()
        .child(div().h_full().w(`${Math.min(100, Math.round(used))}%`).bg(used >= 90 ? C.red : used >= 70 ? C.gold : BORDER.working)))
      .child(div().w(36).flex_none().flex().justify_end().child(label(`${Math.round(used)}%`, 11, C.ink)));
    return v_flex().id("usage-pane").flex_none().px(12).py(8).gap(4).bg(C.cream).when(link, (e) => e.cursor_pointer().on_click((_e, cx) => this.openUsage(cx))) // UX-122: a click opens the Usage screen
      .children(this.floors.filter((f) => f.warning).map((f) => label(`⚠ ${f.name}: ${f.warning}`, 11, C.red).font_semibold()))
      .when(!!u?.disk, (e) => e.child(row("Disk", u.disk.disk_used))
        .child(label(`${u.disk.disk_free_gb} GB available · load ${u.disk.load} on ${u.disk.cores} cores`, 11, u.disk.problems.length ? C.red : C.muted)))
      .when(!u, (e) => e.child(label("Usage shows once an agent has done something", 11, C.muted)))
      .when(!!u, (e) => e.child(row("5 hour", u.five)).child(row("Week", u.week))
        .child(label(`Work rate: ${u.perHour === null ? "not measured yet" : `${u.perHour}% of the 5-hour limit per hour`} ${pace ? ` · ${floor.name}: ${pace.pace}${pace.stopAt ? `, stops at ${pace.stopAt}%` : ""}` : ""}`, 11, C.muted)));
  }

  pressRailDoor(cx) { return this.openBreakroom(cx); } // the rail's Break room door card (UX-108); `herdr-app do factory.rail-breakroom`

  // the building collapsed to a side nav, top floor first like the building
  rail() {
    return v_flex().id("rail").flex_1().min_h(0).p(6).gap(6).overflow_y_scrollbar()
      .children([BUILDING, ...[...this.floors].reverse()].map((f) => {
        const sum = this.summary(f), selected = f.id === this.view && !this.closed;
        return v_flex().id(`rail-${f.id}`).flex_none().px(8).py(5).rounded(6).border(2)
          .border_color(selected ? C.gold : this.ciRed(f) ? C.red : C.navy).bg(selected ? C.pale : C.white)
          .cursor_pointer().on_click((_e, cx) => this.open(f.id, cx))
          .child(label(f.name, 12, C.ink).font_semibold().truncate())
          .child(label(sum.text, 11, sum.color).truncate())
          .when(!!this.parkedOf(f), (e) => e.child(label(`Parked: ${this.parkedOf(f).why}. Wakes when ${this.parkedOf(f).wakes}.`, 11, C.muted).whitespace_normal()))
          .when(!!this.unread(f.id), (e) => e.child(label(`● ${this.unread(f.id)}`, 11, C.red).font_semibold()))
          .when(!!this.unanswered(f.id), (e) => e.child(label(`◌ ${this.unanswered(f.id)}`, 11, "#8A5A00").font_semibold()))
          .when(!!this.draftCount(f.id), (e) => e.child(label(`✎ ${this.draftCount(f.id)}`, 11, C.link).font_semibold()))
          .when(f.human_gate === false, (e) => e.child(label("⚠ no human gate", 11, C.red).font_semibold()));
      }).concat([(() => {
        const mt = this.meetingSummary(), selected = this.view === MEETING.id && !this.closed;
        return v_flex().id("rail-meeting-room").flex_none().px(8).py(5).rounded(6).border(2)
          .border_color(selected ? C.gold : C.navy).bg(selected ? C.pale : C.white)
          .cursor_pointer().on_click((_e, cx) => this.open(MEETING.id, cx))
          .child(label(`${mt.on.length ? "● " : ""}${MEETING.name}`, 12, C.ink).font_semibold().truncate())
          .child(label(mt.text, 11, mt.color).truncate());
      })()]));
  }

  // ---- middle: the selected floor ------------------------------------------

  // the meeting room: the table is empty until a meeting is on, then its members sit down. Click for the record.
  meetingView(w, h) {
    const k = Math.max(0.3, Math.min(1.4, (w - 8) / 1010, (h - 8) / 810));
    const q = (v) => Math.round(v * k);
    const img = picture(q);
    const mt = this.meetingSummary(), now = mt.on[0];
    const scene = div().relative().w(q(1010)).h(q(810)).child(img("room-meeting", 0, 0, 1010, 810));
    // each seat: where the empty chair goes, and where the chair's base sits when a person is in it. Far seats face us, near ones face away.
    const SEATS = [{ chair: [360, 300], base: [410, 415], side: "f" }, { chair: [565, 298], base: [605, 415], side: "f" },
      { chair: [347, 432], base: [397, 585], side: "b" }, { chair: [550, 430], base: [602, 585], side: "b" }];
    const members = now?.members ?? [];
    const seat = (i) => {
      const { chair, base, side } = SEATS[i], who = members[i];
      if (!who) return [img(`chair-${i}`, chair[0], chair[1], 96, 152)];
      const pose = i === 0 ? 0 : 1 + ((i - 1) % 3), sc = 0.62, labelY = side === "f" ? base[1] - 300 : base[1] + 15;
      return [img(`meet-${meetingCharacter(who)}${side}${pose}`, base[0] - 190 * sc, base[1] - (side === "f" ? 385 : 350) * sc, 312 * sc, 416 * sc),
        div().absolute().left(q(base[0] - 90)).top(q(labelY)).w(q(180)).flex().justify_center()
          .child(div().px(q(8)).py(q(2)).rounded(6).border(2).border_color(C.ink).bg(i === 0 ? C.gold : C.white)
            .child(label(roleName(who), Math.max(9, q(15)), C.ink).font_semibold()))];
    };
    // the table sits between the far seats and the near ones
    [0, 1].forEach((i) => seat(i).forEach((e) => scene.child(e)));
    scene.child(img("table", 365, 345, 280, 235));
    [2, 3].forEach((i) => seat(i).forEach((e) => scene.child(e)));
    scene.child(div().absolute().left(q(20)).top(q(20)).w(q(520)).px(q(10)).py(q(6)).rounded(6).border(2).border_color(C.ink).bg(C.white)
      .child(label(now ? `In session: ${now.topic}` : "No meeting right now", Math.max(10, q(20)), now ? C.green : C.muted).font_semibold())
      .when(!!now, (e) => e.child(label(`${now.floor}${now.options.length ? ` · options: ${now.options.join(" / ")}` : ""}`, Math.max(9, q(15)), C.ink))));
    return v_flex().id("meeting-room-view").flex_1().items_center().justify_center().overflow_hidden().bg(C.navy)
      .cursor_pointer().on_click((_e, cx) => this.openHistory(now ? { id: now.floor } : BUILDING, cx, "meetings")).child(scene);
  }

  // UX-157: the temporary layout mode. No values are saved: "Copy Layout" puts them on the clipboard.
  officeLayoutCmd(a, cx) {
    if (!this.layout) this.layout = JSON.parse(JSON.stringify(OFFICE_LAYOUT)); // the shell has no structuredClone
    if (a.copy) { this.copy(layoutText(this.layout), cx); return; }
    if (a.key) this.layout = layoutEdit(this.layout, a.key, a.field, a.value);
    else { this.towerDemo = null; this.leaveScreens(); }
    this.view = BUILDING.id; // the command opens the office itself, as `building` does (UX-157)
    this.closed = false;
    this.layoutMode = true;
    cx.notify();
  }

  // the controls beside the office in layout mode: x, y, scale and flip for each sprite
  officeLayoutPanel() {
    const act = (a) => (_e, cx) => this.officeLayoutCmd(a, cx);
    const step = (key, field, d, text) => button(`office-layout-${key}-${field}${d}`, text, act({ key, field, value: d > 0 ? `+${d}` : `${d}` }));
    return v_flex().id("office-layout").w(300).flex_none().h_full().gap(4).p(6).overflow_y_scroll().bg(C.cream).border(1).border_color(C.navy)
      .child(h_flex().gap(4).child(label("Office Layout", 13, C.ink).font_semibold())
        .child(button("office-layout-copy", "Copy Layout", act({ copy: true })))
        .child(button("office-layout-close", "Close", (_e, cx) => { this.layoutMode = false; cx.notify(); })))
      .children(OFFICE_SPRITES.map((p) => {
        const v = this.layout[p.key];
        return v_flex().gap(2).child(label(`${p.name}: x ${v.x} y ${v.y} scale ${v.scale}${v.flip ? " flipped" : ""}`, 11, C.ink).font_semibold())
          .child(h_flex().gap(2).flex_wrap()
            .child(step(p.key, "x", -10, "x-10")).child(step(p.key, "x", -1, "x-1")).child(step(p.key, "x", 1, "x+1")).child(step(p.key, "x", 10, "x+10"))
            .child(step(p.key, "y", -10, "y-10")).child(step(p.key, "y", -1, "y-1")).child(step(p.key, "y", 1, "y+1")).child(step(p.key, "y", 10, "y+10"))
            .child(step(p.key, "scale", -0.05, "s-.05")).child(step(p.key, "scale", 0.05, "s+.05"))
            .child(button(`office-layout-${p.key}-flip`, "Flip", act({ key: p.key, field: "flip", value: "toggle" }))));
      }))
      .child(label("Flip is recorded and marked; the toolkit cannot mirror a picture.", 10, C.muted));
  }

  // the building manager's office, shared with the caretaker, the front desk and the treasurer
  bossView(w, h) {
    if (this.layoutMode && this.layout) return this.officeLayoutView(w, h);
    const k = Math.max(0.35, Math.min(1.4, (w - 8) / 802, (h - 8) / 642));
    const q = (v) => Math.round(v * k);
    const img = picture(q);
    const s = this.seats(BUILDING)[0];
    const bubbles = [], desks = [];
    const scene = div().relative().w(q(802)).h(q(642)).child(img("room-boss", OFFICE_LAYOUT.room.x, OFFICE_LAYOUT.room.y, 802, 575));
    // UX-035: the three desks are floor-sized (hit.js OFFICE), carry no labels (a name tag shows on hover, as on a floor) and
    // a prompt only when that desk needs you or is blocked
    const staff = [s, ...[1, 2].map((i) => this.seats(BUILDING)[i])];
    staff.forEach((p, i) => {
      if (!p.staffed) return;
      const box = placed(i), x = box.left + 82, y = box.top + 77; // the laid-out desk (UX-157); its seat is the same distance in
      scene.child(img(artOf(`${["BOSS", "CARE", "DESK"][i]}-${p.status}`, OFFICE_LAYOUT[["boss", "care", "desk"][i]].flip), box.left, box.top, box.w, box.h));
      desks.push({ key: `building-${i}`, box, seat: p });
      if (this.hovered === `building-${i}`) {
        scene.child(div().absolute().left(q(box.left)).top(q(box.top + box.h)).w(q(box.w)).flex().justify_center()
          .child(div().px(q(6)).bg(C.white).rounded(5).border(1).border_color(C.ink).child(label(roleName(p.role), Math.max(9, q(15)), C.ink).font_semibold())));
      }
      if (p.status === "needs" || p.status === "blocked") {
        const bb = bubbleBox(x, y), id = ["boss", "care", "desk"][i];
        bubbles.push(div().absolute().left(q(bb.left)).top(q(bb.top)).w(q(bb.w)).flex().justify_center()
          .child(div().id(`${id}-say`).px(q(8)).py(q(2)).rounded(6).border(2).border_color(C.ink).bg(p.status === "needs" ? C.gold : C.rose)
            .cursor_pointer().on_click((_e, cx) => this.answerOrPeek(BUILDING, p, cx))
            .child(label(p.status === "needs" ? "⚠ NEEDS YOU" : "■ BLOCKED", Math.max(9, q(15)), p.status === "blocked" ? C.red : C.ink).font_semibold())));
      }
    });
    // the treasurer: a script, not an agent, so it costs nothing. Shows who the budget is shared between.
    const bank = this.demo ? { floors: [this.floors[0]?.name] } : this.usage?.bank;
    if (bank) {
      const tb = placed(3); // UX-155: the treasurer's desk is floor-sized and on the floor, its line just under it
      scene.child(img(artOf(`BANK-${bank.floors.length ? "working" : "idle"}`, OFFICE_LAYOUT.bank.flip), tb.left, tb.top, tb.w, tb.h));
      scene.child(div().absolute().left(q(tb.left + tb.w / 2 - 150)).top(q(tb.top + tb.h - 8)).w(q(300)).flex().justify_center()
        .child(div().px(q(8)).py(q(2)).rounded(6).border(2).border_color(C.ink).bg(C.white).min_w(0)
          .child(label(`Treasurer: ${bank.floors.length ? `budget with ${bank.floors.map((id) => this.floors.find((x) => x.id === id)?.name ?? id).join(", ")}` : "everyone idle"}`, Math.max(9, q(13)), C.ink).truncate())));
    }
    this.deskAreas(scene, q, desks, BUILDING); // the same click areas as on every floor
    for (const b of bubbles) scene.child(b);
    scene.child(div().absolute().left(q(8)).top(q(4)).child(div().p(2).rounded(6).bg(C.cream).child(button("office-layout-open", "Layout", (_e, cx) => this.officeLayoutCmd({}, cx))))); // UX-157: temporary
    return v_flex().flex_1().items_center().justify_center().overflow_hidden().bg(C.navy).child(scene);
  }

  officeLayoutView(w, h) {
    const pw = 300, k = Math.max(0.35, Math.min(1.4, (w - pw - 12) / 802, (h - 8) / 642));
    const q = (v) => Math.round(v * k), img = picture(q);
    const scene = div().relative().w(q(802)).h(q(642));
    for (const p of OFFICE_SPRITES) {
      const v = this.layout[p.key], sw = p.box.w * v.scale, sh = p.box.h * v.scale;
      scene.child(img(artOf(p.art, v.flip), v.x, v.y, sw, sh));
      if (v.flip && !FLIPPED.has(p.art.split("-")[0])) scene.child(div().absolute().left(q(v.x)).top(q(v.y)).px(3).bg(C.gold).child(label("flipped", Math.max(9, q(13)), C.ink)));
    }
    return h_flex().flex_1().gap(4).items_start().justify_center().overflow_hidden().bg(C.navy)
      .child(v_flex().flex_1().items_center().justify_center().child(scene)).child(this.officeLayoutPanel());
  }

  // Who sits where: rows and columns like a real office. n desks go in ceil(n/4) rows with the same columns in each, spread
  // over the whole room. Shuffled only when Settings says so (UX-061, default off: seat i keeps place i, so an agent keeps its desk
  // across reloads); a shuffle is chosen once per panel start and kept, so desks do not jump about on a redraw.
  // Returns one [u, v] place per desk (steps along the walls; 4 across and 3 deep is the most a floor holds).
  slotsFor(id, n) {
    this.slotCache ??= {};
    const key = `${id}:${n}:${this.shuffle ? "s" : "k"}`;
    if (!this.slotCache[key]) {
      const places = slotPlaces(n);
      for (let i = places.length - 1; this.shuffle && i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [places[i], places[j]] = [places[j], places[i]];
      }
      this.slotCache[key] = places;
    }
    return this.slotCache[key];
  }

  // the click area of each desk in `desks` ({ key, box, seat }), on the floor view and the building manager's office alike
  deskAreas(scene, q, desks, f) {
    hitAreas(desks.map((d) => d.box)).forEach((r, i) => {
      const { key, seat } = desks[i], right = q(r.left + r.w), bottom = q(r.top + r.h);
      scene.child(div().id(`desk-${key}`).absolute().left(q(r.left)).top(q(r.top)).w(right - q(r.left)).h(bottom - q(r.top))
        .on_hover((over, cx) => { this.hovered = over ? key : this.hovered === key ? null : this.hovered; cx.notify(); })
        .cursor_pointer().on_click((_e, cx) => this.openChat(seat, cx, f)));
    });
  }

  floorView(f, w, h) {
    const k = Math.max(0.35, Math.min(1.4, (w - 8) / 802, (h - 8) / 642));
    const q = (v) => Math.round(v * k);
    const img = picture(q);
    const size = Math.max(9, q(15));
    const all = this.seats(f), slots = this.slotsFor(f.id, all.length);
    const seats = all.map((s, i) => {
      // four across, three deep; each row is set back a little so name tags stay clear. The floor is 6.2 steps
      // each way and a desk with its chair covers 1.4, so neither may pass 4.7.
      return { ...s, i, ...seatAt(slots[i]) };
    });
    const devs = seats.filter((s) => s.role === "DEV").map((s) => s.i);
    const name = (s) => (s.role === "DEV" && devs.length > 1 ? `${roleName("DEV")} ${devs.indexOf(s.i) + 1}` : roleName(s.role));
    seats.sort((a, b) => a.y - b.y); // far desks first
    const scene = div().relative().w(q(802)).h(q(642)).child(img(this.ciRed(f) ? "room-red" : "room", 0, 34, 802, 575));
    // UX-152: the iron store room door is on the floor's right wall, in the bare stretch past the whiteboard, drawn before the desks so none is covered; it opens the store room
    scene.child(img("door-store", STORE_DOOR.x, STORE_DOOR.y, STORE_DOOR.w, STORE_DOOR.h));
    scene.child(img("door-break", BREAK_DOOR.x, BREAK_DOOR.y, BREAK_DOOR.w, BREAK_DOOR.h)); // UX-154: the wooden break room door
    const typing = typingSeats(seats);
    this.typing = typing.filter(Boolean).length;
    const frame = (s, i) => typing[i] ? `dev-type-${String(typingFrame(Date.now(), TYPING_FRAMES, TYPING_MS, s.i)).padStart(2, "0")}` : null;
    for (const [i, s] of seats.entries()) {
      const key = frame(s, i) ?? (s.staffed ? `${ART[s.role] || s.role}-${s.status}` : `${s.role === "MGR" ? "MGR" : "DEV"}-empty`);
      scene.child(img(key, s.x + 64 - DESK[0], s.y + 62 - DESK[1], DESK[0], DESK[1]));
    }
    // a name tag shows while the pointer is on that desk
    for (const s of seats.filter((s) => s.staffed && this.hovered === `${f.id}-${s.i}`)) {
      const px = s.x - 32, py = s.y + 52;
      scene.child(div().absolute().left(q(px - 70)).top(q(py + 3)).w(q(140)).flex().justify_center()
        .child(div().px(q(6)).bg(C.white).rounded(5).border(1).border_color(C.ink)
          .child(label(name(s), size, C.ink).font_semibold())));
    }
    // click a desk (screen or person) to read that agent's chat; Terminal there opens the terminal. One area per desk, as
    // big as its picture but never over another desk's: where two meet, the nearer desk centre wins (hit.js)
    const staffed = seats.filter((s) => s.staffed);
    this.deskAreas(scene, q, staffed.map((s) => ({ key: `${f.id}-${s.i}`, box: deskBox(s.x, s.y), seat: s })), f);
    // UX-154: each door has a small label under it and a bigger one on hover
    const doorHover = (key) => (over, cx) => { this.hovered = over ? key : this.hovered === key ? null : this.hovered; cx.notify(); };
    const doorTag = (door, text, key) => div().absolute().left(q(door.x - 28)).top(q(door.y + door.h + 2)).w(q(door.w + 56)).flex().justify_center()
      .child(div().px(q(this.hovered === key ? 6 : 3)).bg(this.hovered === key ? C.white : C.cream).rounded(4).border(1).border_color(C.ink)
        .child(label(text, this.hovered === key ? size : Math.max(9, size - 3), C.ink).font_semibold()));
    scene.child(div().id("floor-storeroom-door").absolute().left(q(STORE_DOOR.x)).top(q(STORE_DOOR.y)).w(q(STORE_DOOR.w)).h(q(STORE_DOOR_HIT))
      .on_hover(doorHover("door-store")).cursor_pointer().on_click((_e, cx) => this.openStoreroom(cx))); // after the desk areas: the door's upper part is clickable even where a desk box reaches it
    scene.child(div().id("floor-breakroom-door").absolute().left(q(BREAK_DOOR.x)).top(q(BREAK_DOOR.y)).w(q(BREAK_DOOR.w)).h(q(BREAK_DOOR_HIT))
      .on_hover(doorHover("door-break")).cursor_pointer().on_click((_e, cx) => this.pressRailDoor(cx)));
    scene.child(doorTag(STORE_DOOR, "Store Room", "door-store")).child(doorTag(BREAK_DOOR, "Break Room", "door-break"));
    // bubbles last, so no desk covers them. A bubble is the only thing clickable where it is, above its own desk.
    for (const s of staffed.filter((s) => s.say || s.status === "needs" || s.status === "blocked")) {
      const top = bubbleBox(s.x, s.y).top;
      const loud = s.status === "needs" || s.status === "blocked";
      const flag = s.status === "blocked" ? this.state[f.id]?.flagged?.[s.name] : null; // UX-163
      const text = s.status === "needs" ? "⚠ NEEDS YOU" : s.status === "blocked" ? `■ BLOCKED${flag ? ` · ${flag.line.replace(/^flagged to \S+ at /, "flagged ")}` : ""}` : s.say;
      const bubble = div().id(`say-${f.id}-${s.i}`).px(q(8)).py(q(2)).rounded(6).border(2)
        .border_color(loud ? C.ink : BORDER[s.status]).bg(s.status === "needs" ? C.gold : s.status === "blocked" ? C.rose : C.white)
        .cursor_pointer().on_click((_e, cx) => this.answerOrPeek(f, s, cx))
        .child(label(text, size, s.status === "blocked" ? (flag && !flag.red ? C.ink : C.red) : C.ink).font_semibold());
      const holder = div().id(`hold-${f.id}-${s.i}`).absolute().left(q(s.x - 132)).top(q(top)).w(q(200)).flex().justify_center().child(bubble);
      if (s.status === "needs") holder.loop("top", { from: q(top), to: q(top - 10), period: 800 });
      scene.child(holder);
    }
    return v_flex().flex_1().items_center().justify_center().overflow_hidden().bg(C.navy).child(scene);
  }

  // ---- right: inbox and alerts ----------------------------------------------

  // cap: the height its cards may take before they scroll under the header
  alerts(title, want, head, body, cap) {
    const marks = this.marks();
    // prompts first (that agent has stopped), then questions as the front desk would ask them
    const all = want === "needs" ? this.askRows() : [...this.floors, BUILDING].flatMap((f) => this.waiting(f, want));
    const rows = want === "needs" ? this.visible(all) : all; // held cards stay in place as an Undo row
    return v_flex().flex_none().rounded(8).border(2).border_color(head).bg(body).overflow_hidden()
      .child(div().px(8).py(4).bg(head).child(label(`${title} (${rows.length})`, 13, want === "needs" ? C.ink : C.white).font_semibold()))
      .child(v_flex().id(`${want}-cards`).when(!!cap, (list) => list.max_h(cap).overflow_y_scroll())
        .children(all.map(({ f, s, q }, i) => (q && this.undoRow(this.idOf(f, q), `${want}-${i}`)) || v_flex().id(`${want}-${i}`).flex_none().px(8).py(5).gap(3)
        // clicking a question opens it to answer (not the whole row: its buttons would set that off too)
        .child(v_flex().id(`${want}-text-${i}`).gap(3)
          .child(h_flex().gap(6).justify_between()
            .child(h_flex().gap(5).child(label(`${f.name} · ${roleName(s.role)}`, 12, C.ink).font_semibold()).when(!!q && marks.has(this.idOf(f, q)), (e) => e.child(this.markTag(this.idOf(f, q), marks))))
            .when(!!q && !!this.askedAt(q), (e) => e.child(label(ageOf(this.askedAt(q)), 11, stale(this.askedAt(q)) ? C.amber : C.muted))))
          .child(label(preview(s.say), 12, C.ink))
          .when(!!q, (e) => e.cursor_pointer().hover((st) => st.bg(C.white))
            .on_click((_e, cx) => { this.open(f.id, cx); this.show(f, q); cx.notify(); })))
        // anything else opens the agent's chat (its terminal only at a permission prompt)
        .when(!q, (e) => e.cursor_pointer().hover((st) => st.bg(C.white)).on_click((_e, cx) => { this.open(f.id, cx); this.openChat(s, cx, f); }))
        .children(q ? this.linkRows(`file-${i}`, q.text) : [])
        .when(!!q, (e) => e.child(h_flex().gap(4).flex_wrap()
          .child(button(`park-${i}`, "To-Do", (_e, cx) => this.desk("park", this.idOf(f, q), "Moved to your to-do", cx)))
          .child(button(`dismiss-${i}`, "Dismiss", (_e, cx) => this.dismiss(f, q, cx)))
          .child(this.escalateButton(`escalate-ask-${i}`, this.idOf(f, q)))
          .when(!!s.address, (row) => row.child(button(`peek-${i}`, "Terminal", () => this.peek(s)))))))))
      .when(!all.length, (e) => e.child(div().px(8).py(5).child(label("Nothing waiting", 12, C.muted))));
  }

  // the human's to-do list: parked questions and what agents need done by hand; click one to read it all
  todo() {
    const rows = this.visibleTodos();
    const all = this.order?.todos ?? [];
    const name = (id) => [...this.floors, BUILDING].find((f) => f.id === id)?.name ?? id;
    const marks = this.marks();
    return v_flex().flex_none().rounded(8).border(2).border_color(C.navy).bg(C.surface).overflow_hidden()
      .child(div().id("todo-head").px(8).py(4).bg(C.navy).cursor_pointer()
        .on_click((_e, cx) => { this.todoShut = !this.todoShut; cx.notify(); })
        .child(label(`YOUR TO-DO (${rows.length}) ${this.todoShut ? "▸" : "▾"}`, 13, C.cream).font_semibold()))
      .children((this.todoShut ? [] : all).map((t, i) => this.undoRow(t.id, `todo-${i}`) || v_flex().id(`todo-${i}`).px(8).py(5).gap(3)
        .child(h_flex().gap(6).justify_between()
          .child(h_flex().gap(5).child(label(`${name(t.floor)} · ${roleName(t.from)}`, 12, C.ink).font_semibold()).when(marks.has(t.id), (e) => e.child(this.markTag(t.id, marks))))
          .when(!!t.at, (e) => e.child(label(ageOf(t.at), 11, stale(t.at) ? C.amber : C.muted))))
        .child(div().id(`todo-text-${i}`).cursor_pointer()
          .on_click((_e, cx) => this.readTodo(t, cx))
          .child(label(preview(t.text.split(" | ")[0]), 12, C.ink)))
        .children(this.linkRows(`todo-file-${i}`, t.text))
        .child(h_flex().gap(4).flex_wrap()
          .child(button(`todo-done-${i}`, "Done", (_e, cx) => this.hold("done", t.id, "Done", cx)))
          .child(button(`todo-say-${i}`, "Message", (_e, cx) => this.message(t, cx)))
          .child(this.escalateButton(`todo-escalate-${i}`, t.id))
          .child(button(`todo-copy-${i}`, "Copy", (_e, cx) => this.copy(lines(t.text).join("\n"), cx)))
          .when(!!link(t.text), (e) => e.child(button(`todo-link-${i}`, "Copy link", (_e, cx) => this.copy(link(t.text), cx)))))))
      .when(!all.length && !this.todoShut, (e) => e.child(div().px(8).py(5).child(label("Nothing parked", 12, C.muted))));
  }

  // Send now: a held message goes at once, through desk.py
  releaseHeld(m, cx) {
    if (checking() || this.demo) return;
    return this.desk("release", m.id, "Sent", cx);
  }

  // Cancel: a held message is never delivered (the file stays as a record); Undo for 10 seconds puts it back (UX-068)
  cancelHeld(m, cx) {
    if (checking() || this.demo) return;
    return this.desk("cancel", m.id, "Cancelled", cx, "", () => this.cancels.set(m.id, Date.now() + UNDO_MS));
  }

  uncancel(id, cx) {
    this.cancels.delete(id);
    if (checking() || this.demo) return;
    return this.desk("uncancel", id, "Held again", cx);
  }

  dropCancels(cx) {
    for (const [id, due] of this.cancels) if (due <= Date.now()) { this.cancels.delete(id); cx.notify(); }
  }

  // Follow up: the box opens to the same recipient with the held message quoted; Send later keeps the new one held too
  followHeld(m, cx) {
    this.opened = this.answering = this.docs = this.ticketList = this.stack = null;
    this.view = m.floor;
    this.target = m.floor;
    this.role = m.to === "ba" ? "ba" : "manager";
    const quote = `Following up on my message: "${m.text.split("\n")[0].slice(0, 200)}"\n\n`;
    const text = this.draft?.trim() ? `${this.draft.replace(/\s+$/, "")}\n\n${quote}` : quote; // never wipe what is already typed
    this.draft = text;
    this.putDraft(text);
    this.closed = false;
    cx.notify();
  }

  // what you answered or sent, until you mark its reply as read: one line each, `floor · first words · age`; click opens it whole
  messages() {
    const rows = (this.order?.sent ?? []).filter((m) => m.listed !== false && (!m.cancelled || this.cancels.has(m.id)));
    const held = rows.filter((m) => m.held);
    const name = (id) => [...this.floors, BUILDING].find((f) => f.id === id)?.name ?? id;
    const tag = (text, bg, color) => div().px(5).rounded(6).bg(bg).child(label(text, 10, color).font_semibold());
    const words = (text) => { const t = text.split("\n")[0]; return t.length > 40 ? `${t.slice(0, 39)}…` : t; };
    return v_flex().flex_none().rounded(8).border(2).border_color(C.navy).bg(C.surface).overflow_hidden()
      .child(h_flex().id("messages-head").px(8).py(4).bg(C.navy).items_center().cursor_pointer()
        .on_click((_e, cx) => { this.msgShut = !this.msgShut; cx.notify(); })
        .child(label(`YOUR MESSAGES (${rows.filter((m) => !m.cancelled).length}) ${this.msgShut ? "▸" : "▾"}`, 13, C.cream).font_semibold())
        .child(div().flex_1())
        .when(rows.some((m) => m.reply), (e) => e.child(button("sent-read-all", "Mark all as read", (_e, cx) => this.markAll(cx)).bg(C.cream))))
      .when(!!(this.weekFullDemo || this.usage?.weekFull), (e) => e.child(h_flex().id("week-full").w_full().min_w(0).px(8).py(4).bg(C.gold)
        .child(label(weekBanner(true, this.weekFullDemo ? Date.now() / 1000 + 172800 : this.usage.weekReset, held.length), 12, C.ink).font_semibold().flex_1().min_w(0).whitespace_normal())))
      .children((this.msgShut ? [] : rows).map((m, i) => (m.cancelled && this.cancelRow(m, `sent-${i}`)) || this.undoRow(m.id, `sent-${i}`) || v_flex().id(`sent-${i}`).px(8).py(3).gap(3).cursor_pointer().when(!!m.reply, (e) => e.bg(C.pale))
        .on_click((_e, cx) => this.read(m, cx))
        .child(h_flex().gap(6).items_center()
          .child(div().flex_1().min_w(0).overflow_hidden().child(label(`${name(m.floor)} · ${words(m.text)}`, 12, C.ink)))
          .when(!!m.reply, (e) => e.child(tag("REPLIED", C.red, C.white)))
          .when(!!m.waiting, (e) => e.child(tag("WAITING", C.gold, C.ink)))
          .when(!!m.held, (e) => e.child(tag("✉ QUEUED", C.gold, C.ink)))
          .child(label(ageOf(m.at), 11, C.muted)))
        .when(!!m.waiting, (e) => e.child(h_flex().gap(6).items_center() // a waiting one: Escalate or Close (UX-095)
          .child(this.escalateButton(`escalate-message-${i + 1}`, m.id).bg(C.cream))
          .child(button(`close-message-${i + 1}`, "Close", (_e, cx) => this.closeMessage(m, cx)).bg(C.cream))))
        .when(!!m.held, (e) => e.child(h_flex().gap(6).items_center() // a held message keeps its three buttons, on a row of their own
          .child(button(`send-now-${i}`, "Send now", (_e, cx) => this.releaseHeld(m, cx)).bg(C.cream))
          .child(button(`cancel-held-${held.indexOf(m) + 1}`, "Cancel", (_e, cx) => this.cancelHeld(m, cx)).bg(C.cream))
          .child(button(`follow-held-${held.indexOf(m) + 1}`, "Follow up", (_e, cx) => this.followHeld(m, cx)).bg(C.cream))))))
      .when(!rows.length && !this.msgShut, (e) => e.child(div().px(8).py(5).child(label("Nothing sent", 12, C.muted))));
  }

  // something blocked on any floor: NEEDS SUPPORT is drawn only then
  hasSupport() {
    return [...this.floors, BUILDING].some((f) => this.waiting(f, "blocked").length > 0);
  }

  // the slim row where a cancelled message was, for its ten seconds of Undo
  cancelRow(m, name) {
    return h_flex().id(`${name}-cancelled`).flex_none().gap(8).items_center().px(8).py(5).bg(C.navy)
      .child(div().flex_1().min_w(0).child(label(`Cancelled. ${Math.max(1, Math.ceil(((this.cancels.get(m.id) ?? 0) - Date.now()) / 1000))}s`, 12, C.cream)))
      .child(div().id("undo-cancel").flex_none().px(10).py(3).rounded(5).bg(C.cream).border(1).border_color(C.gold).cursor_pointer()
        .hover((st) => st.bg(C.white)).on_click((_e, cx) => this.uncancel(m.id, cx)).child(label("Undo", 13, C.ink).font_semibold()));
  }

  // a link in a reading view: a web address opens in the browser, a file of the repository in the file reader
  followLink(url, cx) {
    return /^https?:/.test(url) ? exec("open", [url]) : this.file(url) && this.openFile(url, cx);
  }

  // one message and its reply, whole
  reader() {
    const todo = !!this.opened.todo, plan = !!this.opened.plan;
    const m = todo ? { ...this.opened, reply: "" } : this.order?.sent?.find((x) => x.id === this.opened.id) ?? this.opened;
    const name = [...this.floors, BUILDING].find((f) => f.id === m.floor)?.name ?? m.floor;
    // TextView scrolls, selects and copies, and lays out lists; a single newline needs two spaces to stay one
    const text = (say) => say.replace(/\n/g, "  \n");
    const reply = m.reply.replace(/^([\w-]+): /, "");
    const body = todo ? linkFiles(text(lines(m.text).join("\n")), this.root)
      : `**You wrote**\n\n${text(m.text)}\n\n---\n\n**Reply**\n\n${linkFiles(text(reply || "No reply yet"), this.root)}`;
    return div().id("reader").flex_1().min_h(0).flex().items_center().justify_center().bg(C.navy)
      .child(v_flex().w(Math.min(760, Math.max(480, this.size.width - 40))).h(Math.max(320, this.size.height - 80)).p(16).gap(10).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(label(plan ? `${name} · plan ${m.id}` : todo ? `${name} · ${roleName(m.to)} · to-do` : `${name} · ${roleName(m.to)}${m.waiting ? " · WAITING" : ""}`, 13, C.muted).font_semibold())
        .child(div().flex_1().min_h(0).p(12).rounded(8).bg(theme().surface).text_size(13).text_color(theme().foreground)
          .child(TextView.markdown(`${todo ? "todo" : "message"}-${m.id}`, body).raw_html(false).selectable().scrollable()
          .on_link_click((url, cx) => this.followLink(url, cx))))
        .children(this.linkRows("reader-link", `${m.text}\n${reply}`))
        .when((!todo && !!m.reply) || plan, (e) => e.child(boxed(Textarea.new(this.followInput)).text_size(13)))
        .when(((!todo && !!m.reply) || plan) && !!this.followNote, (e) => e.child(label(this.followNote, 11, C.red)))
        .child(this.readerRow(m, { todo, plan })));
  }

  // End Message (UX-174): asks once, "End It?" for three seconds, then closes the waiting message (Undo still works)
  endMessage(m, cx) {
    if (this.endAsk?.id === m.id && Date.now() < this.endAsk.until) { this.endAsk = null; this.closeMessage(m, cx); return; }
    this.endAsk = { id: m.id, until: Date.now() + 3000 };
    cx.timer?.after?.(3020, (cx2) => { if (this.endAsk && Date.now() >= this.endAsk.until) { this.endAsk = null; cx2.notify(); } });
    cx.notify();
  }

  // the reading window's button row: Back (and End Message, apart) at the left; the quiet message actions and the one
  // solid Send Reply at the right (UX-174). What each says and when it is enabled is readerButtons in text.js
  readerRow(m, { todo, plan }) {
    const ending = this.endAsk?.id === m.id && Date.now() < this.endAsk.until;
    const specs = readerButtons({ todo, plan, reply: !!m.reply, waiting: !!m.waiting, typed: this.followText,
      starred: this.isStarred("answer", m.floor, `${m.id}`, m.text, m.reply), escalated: this.escalatedIds().includes(m.id), escalateAsk: this.escalateAsk === m.id, endAsk: ending });
    const act = {
      "reader-close": (_e, cx) => { this.opened = null; cx.notify(); },
      "reader-stop": (_e, cx) => this.endMessage(m, cx),
      "reader-seen": (_e, cx) => { this.markSeen(m); this.opened = null; cx.notify(); },
      "reader-star": (_e, cx) => this.star("answer", m.floor, `${m.id}`, m.text, cx, m.reply),
      "reader-escalate": (_e, cx) => this.escalate(m.id, cx),
      "reader-send": (_e, cx) => this.sendFollow(cx),
    };
    // the same button the to-do section uses (UX-176); only End Message (red) and Send Reply (disabled until typed) keep their own look
    const shared = (b) => {
      const dark = b.id === "reader-escalate" && !specs.some((x) => x.id === "reader-send"); // Escalate is the main action where no reply is
      return button(b.id, b.label, act[b.id], dark)
        .when(b.id === "reader-escalate" && !dark, (e) => e.bg(C.pale))
        .when(b.id === "reader-star" && b.label.startsWith("★"), (e) => e.bg(C.pale).border(2));
    };
    const own = (b) => {
      const solid = b.kind === "primary", plain = b.kind === "leave", off = !!b.disabled;
      const press = (e, cx) => { cx?.stop_propagation?.(); if (!off) pressed(b.id, act[b.id], e, cx); };
      return div().id(b.id).flex_none().px(solid ? 12 : 8).py(solid ? 5 : 1).rounded(solid ? 7 : 5).cursor_pointer().opacity(off ? 0.4 : 1)
        .when(solid, (e) => e.bg(C.navy).hover((st) => st.bg(C.ink)))
        .when(!solid && !plain, (e) => e.border(1).border_color(b.red ? C.red : C.navy).hover((st) => st.bg(C.white)))
        .when(b.kind === "alert", (e) => e.bg(C.pale))
        .when(b.id === "reader-star" && b.label.startsWith("★"), (e) => e.bg(C.pale).border(2))
        .on_click(press)
        .child(label(b.label, solid ? 12 : 11, solid ? C.cream : b.red ? C.red : C.ink).truncate());
    };
    const face = (b) => (b.kind === "end" || b.kind === "primary" ? own(b) : shared(b));
    const left = specs.filter((b) => b.kind === "leave" || b.kind === "end"), right = specs.filter((b) => b.kind !== "leave" && b.kind !== "end");
    return h_flex().flex_none().gap(6).items_center()
      .child(h_flex().flex_none().gap(72).items_center().children(left.map(face))) // End Message sits a button width from Back
      .child(div().flex_1().min_w(0))
      .child(h_flex().flex_none().gap(6).items_center().children(right.map(face))
        .when(plan, (r) => r.child(button("plan-changes", "Changes", (_e, cx) => this.planPress("changes", cx))).child(button("plan-approve", "Approve", (_e, cx) => this.planPress("approve", cx)))));
  }

  // the answer dialog, for writing to whoever left a to-do; it stays on the list
  message(t, cx) {
    const f = [...this.floors, BUILDING].find((x) => x.id === t.floor) ?? { id: t.floor, name: t.floor };
    this.show(f, { from: t.from, text: t.text }, t.id);
    this.clearNote();
    cx.notify();
  }

  // the tickets screen of a floor, or of every floor (`floor: "all"`): Workflow, Backlog and Docs, as board.py last gathered them
  // read in a spawned task: after an await, a click's own context no longer redraws until something else is pressed
  showTickets(cx, { floor, sub, doc } = {}) {
    const known = [...this.floors, BUILDING].some((f) => f.id === (floor ?? this.view));
    const at = floor ?? (known ? this.view : "all");
    return tracked(cx, async (cx) => {
      try {
        this.ticketList = await this.readTickets(at);
        this.tixDocs = null;
        if (at !== "all") {
          try { this.tixDocs = JSON.parse(await readTextFile(`${this.root}/factory/state/docs-${at}.json`)); } catch { /* the Docs view says so */ }
        }
        this.tix = { floor: at, sub: sub ?? this.tix?.sub ?? "workflow", doc: doc ?? 0 };
        this.folded ??= new Set(["Done"]);
        this.laneFold ??= new Set(["done", "later"]);
        if (this.tix.sub === "backlog") this.folded.delete("Backlog");
        this.clearNote();
      } catch (e) {
        this.fail(`No ticket list gathered yet: ${e.message ?? e}`);
      }
      cx.notify();
    });
  }

  // state/tickets-<floor>.json, one small file per floor (a single file passed the host's read limit); "all" puts every floor's together
  async readTickets(at) {
    const ids = at === "all" ? [...this.floors, BUILDING].map((f) => f.id) : [at];
    const sections = [];
    for (const id of ids) {
      let part;
      try { part = JSON.parse(await readTextFile(`${this.root}/factory/state/tickets-${id}.json`)); } catch (e) { if (at !== "all") throw e; continue; }
      for (const s of part) {
        const into = sections.find((x) => x.name === s.name);
        if (into) into.tickets.push(...s.tickets); else sections.push({ name: s.name, tickets: [...s.tickets] });
      }
    }
    if (!sections.length) throw new Error("no tickets-<floor>.json yet");
    return sections;
  }

  foldTickets(id) {
    this.folded ??= new Set(["Done"]);
    this.laneFold ??= new Set(["done", "later"]);
    const lane = this.tix?.sub === "workflow";
    const name = lane ? String(id).toLowerCase() : (this.ticketList ?? []).find((x) => x.name.toLowerCase() === String(id).toLowerCase())?.name ?? id; // `done` or `Done`
    const set = lane ? this.laneFold : this.folded;
    set.has(name) ? set.delete(name) : set.add(name);
  }

  // a section or lane draws at most TICKET_ROWS rows until its "Show all" is pressed: hundreds of rows made the render run out of time
  moreTickets(id) {
    const name = this.tix?.sub === "workflow" ? `lane:${String(id).toLowerCase()}` : (this.ticketList ?? []).find((x) => x.name.toLowerCase() === String(id).toLowerCase())?.name ?? id;
    this.showAll ??= new Set();
    this.showAll.has(name) ? this.showAll.delete(name) : this.showAll.add(name);
  }

  // Up/Down on a ticket (not Done), or Park as later: a script rewrites its `order`, `priority` or `status` line (no agent), then the list is read again
  moveTicket(way, id, cx) {
    if (this.moving) return; // one move at a time: a second press would rewrite the same files
    this.moving = true;
    const verb = way === "park" ? "park" : "move";
    return tracked(cx, async (cx) => {
      let failed = false;
      try {
        const out = await exec("python3", ["-I", `${this.root}/factory/reorder.py`, way, id], { cwd: `${this.root}/factory`, timeout: 30000 });
        if (out.code) { failed = true; this.fail((out.stdout || out.stderr).trim().split("\n").pop() || `Could not ${verb} ${id}`); } // never a silent ok
        else { this.clearNote(); this.ticketList = await this.readTickets(this.tix?.floor ?? "all"); }
      } catch (e) {
        failed = true;
        this.fail(`Could not ${verb} ${id}: ${e.message ?? e}`);
      }
      this.moving = false;
      cx.notify();
      if (failed) throw new Error(this.note);
    });
  }

  // Comment on a node floor's ticket: reorder.py adds it under `## Comments` in the node's file, then the copy; nothing changes if the node is unreachable
  commentNode(id, words, cx) {
    return tracked(cx, async (cx) => {
      let failed = false;
      try {
        const out = await exec("python3", ["-I", `${this.root}/factory/reorder.py`, "comment", id, words], { cwd: `${this.root}/factory`, timeout: 60000 });
        if (out.code) { failed = true; this.fail((out.stdout || out.stderr).trim().split("\n").pop() || `Could not comment on ${id}`); }
        else { this.clearNote(); this.putDraft(""); this.draft = ""; this.nodeComment = null; this.ticketList = await this.readTickets(this.tix?.floor ?? "all"); }
      } catch (e) {
        failed = true;
        this.fail(`Could not comment on ${id}: ${e.message ?? e}`);
      }
      cx.notify();
      if (failed) throw new Error(this.note);
    });
  }

  // Comment: the inbox box, to that floor's analyst, started with the ticket; a half-typed message is kept and added to
  commentOn(t, cx) {
    const floor = [...this.floors, BUILDING].find((f) => f.id === t.floor) ?? [...this.floors, BUILDING].find((f) => f.id === this.tix?.floor);
    if (!floor) return;
    const start = `Comment on ${t.id} (${t.title}): `;
    const text = this.draft.trim() ? `${this.draft.trimEnd()}\n\n${start}` : start;
    this.nodeComment = floor.machine ? { id: t.id, start } : null;
    this.target = floor.id;
    this.role = "ba";
    this.draft = text;
    this.putDraft(text);
    this.ticketList = null; this.tix = null; this.docs = null;
    this.clearNote();
    cx.notify();
  }

  // the ticket's text is not in the list (it is big): read it off the disk now, front matter drawn as a list as board.py does
  openTicket(t, cx) {
    return tracked(cx, async (cx) => {
      try {
        const text = (await readTextFile(t.file)).replace(/^---\n([\s\S]*?)\n---\n/, (_m, head) => `${head.split("\n").map((l) => `- ${l}\n`).join("")}\n`);
        this.docs = { title: "Ticket", tabs: [], files: { [t.file]: text }, at: [t.file] };
        this.clearNote();
      } catch (e) {
        this.fail(`Could not open ${t.id}: ${e.message ?? e}`);
      }
      cx.notify();
    });
  }

  // one ticket row, with the buttons its screen part offers
  ticketRow(t, { move, park }) {
    const all = this.tix.floor === "all";
    const tag = (text) => div().flex_none().px(5).rounded(6).bg(C.pale).child(label(text, 10, C.ink).font_semibold());
    return h_flex().w_full().min_w(0).gap(8).items_start().p(6).rounded(6).bg(C.white).border(1).border_color(C.navy)
      .child(div().id(`ticket-${t.id}`).flex_none().cursor_pointer().on_click((_e, cx) => this.openTicket(t, cx)).child(label(t.id, 13, C.ink).font_semibold().underline()))
      .child(v_flex().flex_1().min_w(0)
        .child(label(t.title, 13, C.ink).font_semibold().w_full().min_w(0).whitespace_normal())
        .when(!!t.summary, (c) => c.child(label(t.summary, 12, C.muted).w_full().min_w(0).whitespace_normal())))
      .when(all, (r) => r.child(tag([...this.floors, BUILDING].find((f) => f.id === t.floor)?.name ?? t.floor)))
      .when(!!t.mark, (r) => r.child(tag(t.mark)))
      .when(move && !all, (r) => r
        .child(button(`tickets-up-${t.id}`, "Up", (_e, cx) => this.moveTicket("up", t.id, cx)))
        .child(button(`tickets-down-${t.id}`, "Down", (_e, cx) => this.moveTicket("down", t.id, cx))))
      .when(park && !["doing", "review", "check", "done", "later"].includes(t.lane), (r) => r.child(button(`tickets-park-${t.id}`, "Park as later", (_e, cx) => this.moveTicket("park", t.id, cx))))
      .child(button(`tickets-comment-${t.id}`, "Comment", (_e, cx) => this.commentOn(t, cx)))
      .child(label(titleCase(t.status), 11, C.muted).flex_none().max_w(120).whitespace_normal());
  }

  // a heading that folds, its rows (the first TICKET_ROWS, then "Show all"), or "No tickets"
  ticketGroup(key, name, tickets, folded, row, between) {
    const shown = tickets.slice(0, this.showAll?.has(key) ? undefined : TICKET_ROWS);
    return v_flex().w_full().min_w(0).gap(4)
      .child(button(`tickets-fold-${name}`, `${folded ? "▸" : "▾"} ${name} (${tickets.length})`, (_e, cx) => { this.foldTickets(name); cx.notify(); }))
      .when(!folded, (e) => e.children(shown.flatMap((t, n) => [...(between?.(tickets, t, n) ?? []), row(t)])))
      .when(!folded && tickets.length > TICKET_ROWS, (e) => e.child(button(`tickets-more-${name}`, this.showAll?.has(key) ? "Show fewer" : `Show all ${tickets.length}`, (_e, cx) => { this.moreTickets(name); cx.notify(); })))
      .when(!folded && !tickets.length, (e) => e.child(label("No tickets", 12, C.muted).px(6)));
  }

  ticketsView() {
    const { floor, sub, doc } = this.tix;
    const mine = (t) => floor === "all" || t.floor === floor;
    const to = (next) => (_e, cx) => this.showTickets(cx, { floor, sub, doc: 0, ...next });
    const picks = [...this.floors, BUILDING].map((f) => [f.id, f.name]).concat([["all", "All floors"]]);
    const on = (b, yes) => b.when(yes, (x) => x.bg(C.pale).border_color(C.gold));
    let body;
    if (sub === "workflow") {
      const all = this.ticketList.flatMap((s) => s.tickets).filter(mine);
      const lanes = ["idea", "refine", "ready", "doing", "review", "check", "human", "done", "later"];
      body = lanes.map((l) => this.ticketGroup(`lane:${l}`, l[0].toUpperCase() + l.slice(1), all.filter((t) => t.lane === l).sort((a, b) => a.priority - b.priority || a.id.localeCompare(b.id)),
        this.laneFold.has(l), (t) => this.ticketRow(t, { park: true })));
    } else if (sub === "backlog") {
      body = this.ticketList.filter((s) => s.name !== "Done").map((s) => this.ticketGroup(s.name, s.name, s.tickets.filter(mine), this.folded.has(s.name), (t) => this.ticketRow(t, { move: true }),
        (list, t, n) => (s.name === "Backlog" && (n === 0 || list[n - 1].group !== t.group) ? [label(t.group || "No group", 12, C.ink).font_semibold().px(6)] : [])));
    } else {
      const tabs = (this.tixDocs?.tabs ?? []).filter((t) => !["Tickets", "Backlog"].includes(t.name));
      const at = tabs[doc] ?? tabs[0];
      const text = at && this.tixDocs.files[at.path];
      body = [
        h_flex().flex_none().gap(6).children(tabs.map((t, i) => on(button(`tickets-doc-${i}`, t.name, to({ doc: i })), t === at))),
        ...(floor === "all" ? [label("Pick a floor to read its documents", 12, C.muted)]
          // a fixed height, as the message reader has: the markdown view scrolls only inside a height it is given, and in a flex
          // box with none it laid out its whole text at once, which drew nothing for a long document (the Herdr floor's)
          // plain text, headings kept, as the chat is (UX-009): the markdown view drew nothing for the Herdr floor's documents
          : text ? [v_flex().id("tickets-doc").flex_1().min_h(0).min_w(0).p(12).gap(3).rounded(8).bg(C.white).border(1).border_color(C.navy).overflow_y_scrollbar()
            .children(plainLines(text).map((l) => (l.text ? label(l.text, l.level ? Math.max(13, 19 - l.level * 2) : 13, C.ink).w_full().min_w(0).whitespace_normal().when(!!l.level, (x) => x.font_semibold())
              : div().h(6))))]
          : [label("No documents for this floor yet", 12, C.muted)])];
    }
    return div().id("tickets").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`Board · ${picks.find(([id]) => id === floor)?.[1] ?? floor}`, 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("tickets-close", "Close", (_e, cx) => { this.ticketList = null; this.tix = null; this.clearNote(); cx.notify(); })))
        .child(floorPicker("tickets-floor-", picks, floor, (id, e, cx) => to({ floor: id })(e, cx)))
        .child(h_flex().flex_none().gap(4).children(["workflow", "backlog", "docs"].map((v) => on(button(`tickets-view-${v}`, v[0].toUpperCase() + v.slice(1), to({ sub: v })), v === sub))))
        .when(!!this.note, (e) => e.child(this.noteLine(11, C.red)))
        .child(sub === "docs" ? v_flex().id("tickets-docs").flex_1().min_h(0).min_w(0).gap(8).children(body)
          : v_flex().id("tickets-list").flex_1().min_h(0).min_w(0).gap(8).overflow_y_scrollbar().children(body)));
  }

  follow(url, cx) {
    const path = follow(this.docs.at[this.docs.at.length - 1], url);
    if (/^https?:/.test(path)) exec("open", [path]);
    else if (this.docs.files[path] !== undefined) this.docs = { ...this.docs, at: [...this.docs.at, path] };
    else return this.followFile(path, url, cx);
    cx.notify();
  }

  // a link out of the gathered documents (a README, a picture): read it off the disk, never run it
  followFile(path, url, cx) {
    return tracked(cx, async (cx) => {
      const file = url.split("#")[0].endsWith("/") ? `${path}/README.md` : path;
      try {
        if (file.endsWith(".md")) {
          const text = await readTextFile(file);
          this.docs = { ...this.docs, files: { ...this.docs.files, [file]: text }, at: [...this.docs.at, file] };
        } else {
          const shown = /\.(png|jpe?g|svg|gif)$/.test(file) ? [file] : ["-t", file];
          if ((await exec("open", shown))?.code) throw new Error("not there");
        }
      } catch {
        this.fail(`There is no file there: ${url}`);
      }
      cx.notify();
    });
  }

  docsView() {
    const { title, tabs, files, at } = this.docs;
    const path = at[at.length - 1];
    const name = tabs.find((t) => t.path === path)?.name ?? path.slice(path.lastIndexOf("/") + 1);
    const to = (paths) => (_e, cx) => { this.docs = { ...this.docs, at: paths }; this.clearNote(); cx.notify(); };
    return v_flex().id("docs").flex_1().min_h(0).p(8).bg(C.navy)
      .child(v_flex().flex_1().min_h(0).p(16).gap(10).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`${title} · ${name}`, 14, C.ink).font_semibold().truncate())
          .child(div().flex_1())
          .children(tabs.map((t, i) => button(`doc-tab-${i}`, t.name, to([t.path])).when(t.path === at[0] && at.length === 1, (b) => b.bg(C.pale).border_color(C.gold))))
          .when(at.length > 1, (e) => e.child(button("doc-back", "‹ Back", to(at.slice(0, -1)))))
          .child(button("doc-close", "Close", (_e, cx) => { this.docs = null; this.clearNote(); cx.notify(); })))
        .when(!!this.note, (e) => e.child(this.noteLine(11, C.red)))
        // TextView draws in the app theme's text colours, so it gets that theme's background
        .child(div().flex_1().min_h(0).p(12).rounded(8).bg(theme().surface).text_size(13).text_color(theme().foreground)
          .child(TextView.markdown(`doc-${path}`, files[path]).raw_html(false).selectable().scrollable()
            .on_link_click((url, cx) => this.follow(url, cx)))));
  }

  // a text file of the factory's (or its design notes) that a to-do or question names; opened in the editor, never run
  // images open in Preview, everything else as text
  openFile(text, cx) {
    const path = this.file(text);
    if (!path.endsWith(".md")) return exec("open", /\.(png|jpe?g)$/.test(path) ? [path] : ["-t", path]);
    return tracked(cx, async (cx) => {
      this.docs = { title: "File", tabs: [], files: { [path]: await readTextFile(path) }, at: [path] };
      this.clearNote();
      cx.notify();
    });
  }

  // the header's Changelog: this machine's CHANGELOG.md, read like any other document (opens at once, works offline)
  openChangelog(cx) {
    const path = `${this.root}/CHANGELOG.md`;
    return tracked(cx, async (cx) => {
      this.docs = { title: "Changelog", tabs: [], files: { [path]: await readTextFile(path) }, at: [path] };
      this.clearNote();
      cx.notify();
    });
  }

  // the community manager's drafts for the floor in view: a script lists them, Send posts one under the floor's GitHub App (no agent)
  openDrafts(cx) {
    const floor = this.floors.find((f) => f.id === this.view);
    if (!floor) return;
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/community.py`, "list", floor.id], { cwd: `${this.root}/factory`, timeout: 30000 });
      if (out.code) throw new Error((out.stdout || out.stderr).trim().split("\n").pop() || "Could not list the drafts");
      const note = this.cm?.floor === floor.id ? this.cm.note : ""; // read before the screens are cleared, so a "Posted" note survives the reload
      this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = null;
      this.cm = { floor: floor.id, name: floor.name, list: JSON.parse(out.stdout || "[]"), note };
      cx.notify();
    });
  }

  // opens a draft's item in the browser; in a check run its URL goes to the clipboard instead
  openDraftLink(l, cx) {
    if (checking()) this.copy(l.url, cx); else exec("open", [l.url]);
  }

  // Send posts publicly and cannot be taken back: the first press arms the draft, the second sends it
  pressSend(d, cx) {
    if (!this.cm || this.cm.sending) return;
    if (this.cm.armed !== d.file) { this.cm.armed = d.file; this.cm.note = ""; cx.notify(); return; }
    this.sendDraft(d, cx);
  }

  sendDraft(d, cx) {
    if (checking() || this.demo || !this.cm || this.cm.sending) return;
    const floor = this.cm.floor;
    this.cm.sending = d.file; this.cm.armed = null;
    return tracked(cx, async (cx) => {
      let failed = "";
      try {
        const out = await exec("python3", ["-I", `${this.root}/factory/community.py`, "send", floor, d.file, d.hash], { cwd: `${this.root}/factory`, timeout: 60000 });
        const said = (out.stdout || out.stderr).trim().split("\n").pop();
        if (out.code) failed = said || `Could not send ${d.file}`;
        else if (this.cm) this.cm.note = said;
      } catch (e) { failed = `Could not send ${d.file}: ${e.message ?? e}`; }
      if (this.cm) { this.cm.sending = null; if (failed) this.cm.note = failed; }
      cx.notify();
      if (failed) throw new Error(failed);
      this.openDrafts(cx);
    });
  }

  // the item's link, opened only when it is a github.com issue or pull URL; otherwise plain text
  draftLinkView(d, i) {
    const l = draftLink(d.link);
    if (!l) return label(d.link, 12, C.ink).font_semibold().truncate().flex_1();
    return div().id(`draft-link-${i + 1}`).flex_1().min_w(0).cursor_pointer().on_click((_e, cx) => this.openDraftLink(l, cx))
      .child(label(l.label, 12, C.link).font_semibold().underline().truncate());
  }

  draftsView() {
    const { name, list, note, sending, armed } = this.cm;
    return v_flex().id("drafts").flex_1().min_h(0).p(8).bg(C.navy)
      .child(v_flex().flex_1().min_h(0).p(16).gap(10).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`Drafts · ${name}`, 14, C.ink).font_semibold().truncate())
          .child(div().flex_1())
          .child(button("drafts-close", "Close", (_e, cx) => { this.cm = null; cx.notify(); })))
        .when(!!note, (e) => e.child(label(note, 11, /^Posted/.test(note) ? C.ink : C.red)))
        .child(label(labelsLine(this.order?.labels?.[this.cm.floor]), 11, C.muted))
        .child(label(findingsLine(this.order?.findings?.[this.cm.floor]), 11, C.muted))
        .child(v_flex().id("drafts-list").flex_1().min_h(0).gap(8).overflow_y_scrollbar()
          .children(list.length ? list.map((d, i) => v_flex().gap(4).p(10).rounded(8).bg(C.white).border(1).border_color(C.navy)
            .child(h_flex().gap(6).items_center()
              .child(this.draftLinkView(d, i))
              .when(armed === d.file && !sending, (e) => e.child(label("Posts publicly", 11, C.red)))
              .when(armed === d.file && !sending, (e) => e.child(button(`drafts-cancel-${i + 1}`, "Cancel", (_e, cx) => { this.cm.armed = null; cx.notify(); })))
              .child(button(`drafts-send-${i + 1}`, sending === d.file ? "Sending…" : armed === d.file ? "Confirm send" : "Send", (_e, cx) => this.pressSend(d, cx))))
            .child(label(d.reply, 13, C.ink).w_full().min_w(0).whitespace_normal()))
            : [label("No drafts waiting for this floor", 12, C.muted)])));
  }

  // UX-165: every link a text holds (a file the panel may open, a web address), one row each, ids `<prefix>-<n>` from 1
  linksOf(text) {
    return linksIn(text, this.root);
  }

  linkRows(prefix, text) {
    return this.linksOf(text).map((l, i) => fileLink(`${prefix}-${i + 1}`, l.kind === "file" ? l.target.replace(`${this.root}/`, "") : l.target, (_e, cx) => this.pressLink(l, cx)));
  }

  pressLink(l, cx) {
    return this.followLink(l.target, cx);
  }

  // the link to the file a text names
  linkTo(id, text) {
    const path = this.file(text); // null for a path outside the repository: shown as plain text, never a crash
    return path ? fileLink(id, path.replace(`${this.root}/`, ""), (_e, cx) => this.openFile(text, cx)) : label(String(text), 12, C.muted);
  }

  // UX-106: a command is copied, never run; the button reads Copied until the dialog changes
  copyCommand(n, command, cx) {
    this.put(command, cx);
    this.copied = `${this.draftKey(this.answering)}#${n}`;
    cx.notify();
  }

  file(text) {
    return resolveFile(text, this.root);
  }

  copy(text, cx, asked) {
    this.put(text, cx, asked);
    this.done("Copied");
    cx.notify();
  }

  // park, done or reply, through the front desk's own code
  desk(verb, id, said, cx, message, then, hold = false) {
    if (checking() || this.demo) return;
    if (!id) {
      this.fail("This question has no id yet: answer it in the terminal");
      cx.notify();
      return;
    }
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/desk.py`, verb, id, ...(hold ? ["--hold"] : []), ...(message ? [message] : [])], { cwd: this.root, timeout: 30000 });
      if (out.code === 0) this.done(verb === "release" && out.stdout.trim() ? (out.stdout.trim() === "sent" ? said : out.stdout.trim()) : said); else this.fail((out.stdout || out.stderr).trim());
      if (out.code === 0) then?.();
      await this.refresh(cx);
      cx.notify();
      if (out.code !== 0) throw new Error(this.note);
    });
  }

  async loadHistory(cx) {
    if (!this.history) return;
    const tab = this.history.tab;
    const days = tab === "meetings" ? (this.demo ? SAMPLE_MEETINGS : await meetingRecords(this.root, this.history.floor, this.search))
      : this.demo ? SAMPLE_DAYS : await managerHistory(this.root, this.history.floor, this.search);
    if (this.history && this.history.tab === tab && JSON.stringify(days) !== JSON.stringify(this.history.days)) { this.history = { ...this.history, days }; cx.notify(); }
  }

  openHistory(floor, cx, tab = "reports") {
    this.history = { floor: floor.id, tab, days: [] };
    this.search = "";
    this.searchInput.set_value("");
    const job = tracked(cx, (cx) => this.loadHistory(cx));
    cx.notify();
    return job;
  }

  // Manager notes page (UX-026): the last N notes of one floor (N is `notes.cap` on the Settings page), read-only, starred ones bold
  openNotes(cx) {
    const f = [...this.floors, BUILDING].find((x) => x.id === this.view) ?? BUILDING;
    this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = this.breakroom = this.storeroom = this.settings = null;
    return this.loadNotes(f.id, cx);
  }

  // The Usage screen (UX-122), from the usage pane: plan limits and tokens today per floor. It shares the notes page's slot.
  openUsage(cx) {
    this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = this.breakroom = this.storeroom = this.settings = null;
    this.notesPage = { usage: true };
    cx.notify();
  }

  usageView() {
    return div().id("usage-page").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label("Usage", 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("usage-back", "Close", (_e, cx) => this.closeNotes(cx))))
        .child(v_flex().id("usage-body").flex_1().min_h(0).min_w(0).gap(8).overflow_y_scrollbar()
          .child(this.meters(false))
          .child(this.spend())));
  }

  closeNotes(cx) {
    this.notesPage = null;
    cx.notify();
  }

  loadNotes(floor, cx) {
    this.notesPage = { floor, notes: [], note: "" };
    cx.notify();
    return tracked(cx, async (cx) => {
      let notes = [], note = "";
      try {
        notes = this.demo ? [{ text: "manager: CI broken since 14:02", star: true }, { text: "dev: waiting on mockup", star: false }] : JSON.parse(await this.py("notes.py", ["json", floor]));
      } catch (e) {
        note = `Notes not read: ${e.message ?? e}`;
      }
      if (this.notesPage?.floor === floor) this.notesPage = { floor, notes, note };
      cx.notify();
    });
  }

  notesView() {
    const p = this.notesPage;
    if (p.usage) return this.usageView();
    const floors = [...this.floors, BUILDING];
    return div().id("notes-page").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center().flex_wrap()
          .child(label("Manager Notes", 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("notes-back", "Close", (_e, cx) => this.closeNotes(cx))))
        .child(floorPicker("notes-floor-", floors.map((f) => [f.id, f.name]), p.floor, (id, _e, cx) => this.loadNotes(id, cx)))
        .when(!!p.note, (e) => e.child(label(p.note, 12, C.red).w_full().min_w(0).whitespace_normal()))
        .when(!p.notes.length && !p.note, (e) => e.child(label("No Notes Yet", 12, C.muted)))
        .child(v_flex().id("notes-body").flex_1().min_h(0).min_w(0).gap(4).overflow_y_scrollbar()
          .children([...p.notes].reverse().map((n) => label(`• ${n.star ? "★ " : ""}${n.text}`, 12, C.ink).w_full().min_w(0).whitespace_normal().when(n.star, (l) => l.font_semibold())))));
  }

  // Settings (UX-041): factory/settings.py reads and writes my/budget.json; the page rereads it after each change
  openSettings(cx, from = null) { // UX-184: from "breakroom" (the label) makes Close return there
    this.settingsBack = from;
    this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = this.breakroom = this.storeroom = null;
    this.settings = { data: null, note: "" }; this.rulesDrawn = -1;
    return tracked(cx, async (cx) => { await this.loadSettings(cx); });
  }

  async loadSettings(cx) {
    if (!this.settings) return;
    try {
      const data = this.demo ? SAMPLE_SETTINGS : JSON.parse(await this.py("settings.py", ["show"]));
      if (this.settings) this.settings = { ...this.settings, data };
    } catch (e) {
      if (this.settings) this.settings = { ...this.settings, note: `Settings not read: ${e.message ?? e}` };
    }
    cx.notify();
  }

  setSetting(key, value, cx) {
    if (checking() || this.demo || !this.settings) return;
    return tracked(cx, async (cx) => {
      let note;
      try {
        note = (await this.py("settings.py", ["set", key, `${value}`])) === "changed" ? `Saved ${key}: ${value}` : "Already set";
      } catch (e) {
        note = e.message ?? `${e}`;
      }
      if (this.settings) this.settings = { ...this.settings, note };
      await this.loadSettings(cx);
      await this.refresh(cx);
    });
  }

  // runs one of the factory's Python scripts (isolated) and returns what it printed
  async py(name, args, timeout = 30000) {
    const out = await exec("python3", ["-I", `${this.root}/factory/${name}`, ...args], { cwd: this.root, timeout });
    if (out.code !== 0) throw new Error(out.stderr.trim() || `${name} failed`);
    return out.stdout.trim();
  }

  openRulesFloor(id, cx) { this.settings = null; this.open(id, cx); }

  // UX-166: one row per floor, one column per rule, read-only; a press opens the floor
  rulesTable(rules) {
    const cols = [["id", "Floor", 0], ["repo", "Repo", 0], ["tool", "Tool", 52], ["push", "Push", 0], ["merge", "Merges", 0], ["approval", "Human OK", 52], ["green", "Green Check", 56], ["cm", "Community", 70], ["pace", "Pace", 52]];
    this.rulesDrawn = rules.length;
    const cell = (text, w, bold) => label(text, 12, text === "unknown" ? C.muted : C.ink).min_w(0).whitespace_normal().when(w > 0, (e) => e.w(w).flex_none()).when(w === 0, (e) => e.flex_1()).when(bold, (e) => e.font_semibold());
    return v_flex().id("rules-table").w_full().min_w(0).gap(2)
      .child(h_flex().gap(6).p(5).children(cols.map(([_k, t, w]) => cell(t, w, true))))
      .children(rules.map((r) => h_flex().id(`rules-row-${r.id}`).gap(6).p(4).rounded(5).bg(C.white).border(1).border_color(C.navy).cursor_pointer()
        .on_click((_e, cx) => this.openRulesFloor(r.id, cx))
        .children(cols.map(([k, _t, w]) => cell(`${r[k] ?? "unknown"}`, w, k === "id")))))
      .when(rules.length === 0, (e) => e.child(label("No floors read.", 12, C.muted)));
  }

  settingsView() {
    const d = this.settings.data;
    const set = (key, value) => (_e, cx) => this.setSetting(key, value, cx);
    const step = (id, key, now, by, low, high) => h_flex().gap(4).items_center()
      .child(button(`${id}-down`, "−", set(key, Math.max(low, now - by))))
      .child(label(`${now}`, 13, C.ink).w(44).text_center())
      .child(button(`${id}-up`, "+", set(key, Math.min(high, now + by))));
    const row = (text, ...kids) => h_flex().w_full().min_w(0).gap(8).items_center().p(8).rounded(7).bg(C.white).border(1).border_color(C.navy)
      .child(label(text, 13, C.ink).font_semibold().flex_1().min_w(0)).children(kids);
    const until = d && typeof d.week.ignore === "number" ? new Date(d.week.ignore * 1000).toLocaleString() : null;
    return div().id("settings").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label("Settings", 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("settings-close", "Close", (_e, cx) => { const back = this.settingsBack; this.settings = null; this.settingsBack = null; if (back === "breakroom") this.openBreakroom(cx); else cx.notify(); })))
        .child(label("Saved in factory/my/budget.json on this machine; the timer reads it on its next run. Safety limits, guard rules and permissions are not changed here.", 12, C.muted).w_full().min_w(0).whitespace_normal())
        .when(!!this.settings.note, (e) => e.child(label(this.settings.note, 12, C.ink).font_semibold().w_full().min_w(0).whitespace_normal()))
        .when(!d, (e) => e.child(label("Reading the settings…", 12, C.muted)))
        .when(!!d, (e) => e.child(v_flex().id("settings-body").flex_1().min_h(0).min_w(0).gap(8).track_scroll(this.settingsScroll).overflow_y_scrollbar()
          .child(label(`Use now: 5 hours ${d.five === null ? "not seen yet" : `${Math.round(d.five)}%`}, week ${d.week_used === null ? "not seen yet" : `${Math.round(d.week_used)}%`}`, 13, C.ink))
          .child(label("Network", 12, C.muted).font_semibold())
          .child(row(d.offline ? "Offline mode: ON (nothing new starts, messages held)" : "Offline mode: off",
            ...(d.offline ? [button("offline-refresh", "Check again", (_e, cx) => this.loadSettings(cx))] : []),
            button("offline-toggle", d.offline ? "Back online" : "Go offline", set("offline", d.offline ? "off" : "on"))))
          .when(!!d.offline, (e) => e.child(label(!Array.isArray(d.working) ? "Could not tell who is still working: check again before you disconnect."
              : d.working.length === 0 ? "Safe to disconnect: every agent is quiet."
              : `Not yet: ${d.working.length} still working (${d.working.slice(0, 6).join(", ")}${d.working.length > 6 ? ", …" : ""}). They finish their turn; press Check again.`,
            13, !Array.isArray(d.working) || d.working.length ? C.ink : C.navy).font_semibold().w_full().min_w(0).whitespace_normal()))
          .child(label("Offline stops all nudges and wakes and holds every message, as a full week does; a turn already running cannot be paused and finishes on its own. Turn it off and work resumes by itself.", 11, C.muted))
          .child(label("Week", 12, C.muted).font_semibold())
          .child(row("Weekly ceiling (max, %)", step("week-max", "week.max", d.week.max, 5, 5, 100)))
          .child(row("Head start (points ahead of an even pace)", step("week-head", "week.head_start", d.week.head_start, 5, 0, 100)))
          .child(row(until ? `Weekly limit ignored until ${until}` : d.week.ignore === true ? "Weekly limit ignored" : "Ignore the weekly limit",
            button("week-ignore", d.week.ignore ? "Stop ignoring" : "Ignore until reset", set("week.ignore", d.week.ignore ? "off" : "on"))))
          .child(label("The hourly limit keeps applying. The ignore clears itself at the weekly reset.", 11, C.muted))
          .child(label("Manager Notes", 12, C.muted).font_semibold())
          .child(row("Notes listed per floor (the rest stay in the file)", step("notes-cap", "notes.cap", d.notes_cap ?? 100, 10, 1, 1000)))
          .child(label("Updates", 12, C.muted).font_semibold())
          .child(row(this.version ? `Version v${this.version}` : "Version",
            button("update-check", this.updating === "check" ? "Checking…" : "Check for updates", (_e, cx) => this.runUpdate("check", cx)),
            ...(this.updateState?.previous ? [button("update-undo", "Undo update", (_e, cx) => this.runUpdate("undo", cx))] : []),
            button("changelog", "Changelog", (_e, cx) => this.openChangelog(cx))))
          .child(label("Office", 12, C.muted).font_semibold())
          .child(row(d.shuffle ? "Shuffle desks: on (agents change desks)" : "Shuffle desks: off (agents keep their desk)",
            button("shuffle-desks", d.shuffle ? "Turn off" : "Turn on", set("desks.shuffle", d.shuffle ? "off" : "on"))))
          .child(label("Floors", 12, C.muted).font_semibold())
          .children(d.floors.map((f) => row(f.id,
            button(`pace-${f.id}`, `Pace: ${f.pace}`, set(`floor.${f.id}.pace`, d.paces[(d.paces.indexOf(f.pace) + 1) % d.paces.length])),
            label("weight", 11, C.muted), step(`weight-${f.id}`, `floor.${f.id}.weight`, f.weight, 1, 1, 10))))
          .child(label("Floor Rules (read-only; worked out from each floor's setup; press a row to open the floor)", 12, C.muted).font_semibold())
          .child(this.rulesTable(d.rules ?? [])))));
  }

  // Break room (UX-066): starred answers and reports (pins.py, this machine only) and links to reference files
  openBreakroom(cx) {
    this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = this.settings = this.notesPage = this.storeroom = null;
    this.breakroom = { open: -1, note: "", room: "" };
    cx.notify();
    return tracked(cx, async (cx) => { await this.loadPins(cx); });
  }

  async loadPins(cx) {
    try {
      this.pins = this.demo ? (this.pinsDemo ?? SAMPLE_PINS) : JSON.parse(await this.py("pins.py", ["show"]));
    } catch (e) {
      if (this.breakroom) this.breakroom = { ...this.breakroom, note: `Pins not read: ${e.message ?? e}` };
    }
    cx.notify();
  }

  isStarred(kind, floor, when, text) {
    return this.pins.some((p) => p.kind === kind && p.floor === floor && p.when === when && p.text === text);
  }

  star(kind, floor, when, text, cx, reply = "") {
    if (checking() || this.demo) return;
    return tracked(cx, async (cx) => {
      try { await this.py("pins.py", ["toggle", kind, floor, when, text, ...(reply ? [reply] : [])]); } catch (e) { this.fail(e.message ?? `${e}`); }
      await this.loadPins(cx);
    });
  }

  starButton(id, kind, floor, when, text, reply = "") {
    const on = this.isStarred(kind, floor, when, text);
    return button(id, on ? "★ Starred" : "☆ Star", (_e, cx) => this.star(kind, floor, when, text, cx, reply)).when(on, (b) => b.bg(C.pale).border(2));
  }

  breakCommand(cmd, cx) {
    const room = () => this.breakroom ?? this.openBreakroom(cx) ?? this.breakroom;
    if (cmd.breakroom === "open") return this.openBreakroom(cx);
    if (cmd.breakroom === "demo-pins") { // QA, demo only: n sample stars (the first has 3000 characters) so the long list and the whole-item check can be seen
      if (!this.demo) { this.copy("demo only", cx); return; }
      this.pinsDemo = this.pins = Array.from({ length: cmd.n }, (_, i) => ({ id: `d${i}`, kind: i % 2 ? "report" : "answer", floor: "lamp", when: `2026-12-${String(1 + (i % 28)).padStart(2, "0")}`, text: i === 0 ? "x".repeat(3000) : `Sample starred item ${i + 1}: a short answer kept for later.`, reply: i % 3 ? "" : `lamp: reply ${i + 1}`, at: cmd.n - i }));
      this.openBreakroom(cx); this.copy(`pins: ${this.pins.length}`, cx); return;
    }
    if (cmd.breakroom === "pin") { // star the nth answer you sent (`answer`) or the nth report of the open History (`report`)
      if (cmd.kind === "answer") { const m = (this.order?.sent ?? [])[cmd.n - 1]; if (m) return this.star("answer", m.floor, `${m.id}`, m.text, cx, m.reply); return; }
      const e = (this.history?.days ?? []).flatMap((d) => d.entries.map((x) => ({ ...x, day: d.day })))[cmd.n - 1];
      if (e) return this.star("report", this.history.floor, `${e.day} ${e.time}`, e.text, cx);
      return;
    }
    room();
    if (!this.breakroom) return;
    if (cmd.breakroom === "unstar") { const p = this.pins[cmd.n - 1]; if (p) { this.breakroom = { ...this.breakroom, open: -1 }; this.star(p.kind, p.floor, p.when, p.text, cx); } return; }
    if (cmd.breakroom === "show") { if (this.pins[cmd.n - 1]) this.breakroom = { ...this.breakroom, open: cmd.n - 1 }; cx.notify(); return; }
    if (cmd.breakroom === "label" && cmd.name === "settings") return this.openSettings(cx, "breakroom"); // UX-184: one click, no side panel
    if (cmd.breakroom === "label") { const ok = ["starred", "settings", "reference", "resting", ""]; if (ok.includes(cmd.name)) this.breakroom = { ...this.breakroom, room: cmd.name, open: -1 }; cx.notify(); return; } // UX-159: a label on the floor
    if (cmd.breakroom === "scroll-end") { const h = this.breakScroll, spot = () => `offset: ${Math.round(h.offset().y)} content: ${Math.round(h.content_size().height)} view: ${Math.round(h.viewport_size().height)}`, before = spot(); const to = cmd.item ?? this.breakLast ?? 0; h.scroll_to_item(to); cx.notify(); this.paneSpot = { text: `breakroom scroll-end (item ${to}) | before: ${before} | after: `, spot, ticks: 0 }; return; } // UX-164: the clipboard says where the list was and, 1 s later, where it is
    if (cmd.breakroom === "back") { this.breakroom = { ...this.breakroom, open: -1 }; cx.notify(); return; }
    if (cmd.breakroom === "fit") { const p = this.pins[this.breakroom.open]; this.copy(p ? breakFit(this.breakroom.open + 1, p.text, shownOf(p.text), pinReply(p)) : "open: none", cx); return; }
    if (cmd.breakroom === "resting") { const r = this.resting(); this.copy(`resting: ${r.length}${r.length ? ` | ${r.map((a) => `${a.floor} ${a.role}`).join(", ")}` : ""}`, cx); return; } // UX-159
    if (cmd.breakroom === "link") { const l = BREAK_LINKS[cmd.n - 1]; if (l) { if (l.settings) return this.openSettings(cx, "breakroom"); return this.readDoc(`${this.root}/${l.path}`, cx); } }
  }

  // Store room (UX-158): a basement of filing cabinets, each a subject that is not a repo (cabinets.py); the panel only makes one and starts its agent
  openStoreroom(cx) {
    this.docs = this.ticketList = this.answering = this.opened = this.history = this.chat = this.cm = this.settings = this.notesPage = this.breakroom = null;
    this.storeroom = { open: -1, note: "", started: {}, runs: {} };
    cx.notify();
    for (const ms of [250, 1000, 2500]) cx.timer.after(ms, (cx) => cx.notify()); // the sprite loads after the first paint: repaint so it shows on first open
    return tracked(cx, async (cx) => {
      this.archive = await this.readArchive();
      if (this.storeroom && this.archiveWhy) this.storeroom = { ...this.storeroom, note: `The cabinets could not be read: ${this.archiveWhy}` };
      await this.readRuns(cx);
      cx.notify();
    });
  }

  // UX-151: reads the cabinets with a limit, whatever the script does (missing, failing, hanging); never throws, sets this.archiveWhy
  async readArchive() {
    if (this.demo) { this.archiveWhy = ""; return this.archive.length ? this.archive : SAMPLE_CABINETS; }
    const t0 = Date.now();
    try { // the runtime has no timers: exec's own timeout kills the script; a kill (no output, no error text, the full wait) reads as "timeout"
      const out = await this.py("cabinets.py", ["list"], ARCHIVE_TIMEOUT);
      const list = JSON.parse(out);
      if (!Array.isArray(list)) throw new Error("not a list");
      this.archiveWhy = ""; return list;
    } catch (e) {
      const msg = `${e.message ?? e}`.split("\n")[0].slice(0, 160);
      this.archiveWhy = Date.now() - t0 >= ARCHIVE_TIMEOUT - 250 || /timed? ?out|killed|signal/i.test(msg) ? "timeout" : msg || "failed"; return [];
    }
  }

  storeCommand(cmd, cx) {
    if (cmd.storeroom === "open") return this.openStoreroom(cx);
    if (cmd.storeroom === "count") { // reads the cabinets itself if the screen is not open; "unreadable: <reason>" when it cannot
      return tracked(cx, async (cx) => { if (!this.storeroom) this.archive = await this.readArchive(); this.copy(this.archiveWhy ? `unreadable: ${this.archiveWhy}` : `${this.archive.length}`, cx); });
    }
    if (cmd.storeroom === "demo-long") { // QA, demo only: a cabinet whose transcript has n lines, opened
      if (!this.demo) { this.copy("demo only", cx); return; }
      const transcript = Array.from({ length: cmd.n }, (_, i) => `${i % 2 ? "Agent" : "You"}: line ${i + 1} of the cabinet transcript`).join("\n");
      this.archive = [...SAMPLE_CABINETS, { id: "long", label: "Long cabinet", archive: false, notes: [], memory: "# Long cabinet", transcript }];
      this.openStoreroom(cx); this.storeroom = { ...this.storeroom, open: this.archive.length - 1 }; this.copy(`transcript lines: ${cmd.n}`, cx); return;
    }
    if (!this.storeroom) return;
    if (cmd.storeroom === "show") { if (this.archive[cmd.n - 1]) this.storeroom = { ...this.storeroom, open: cmd.n - 1, note: "" }; cx.notify(); return; }
    if (cmd.storeroom === "scroll-end") { // QA: the open cabinet's text to its "End of list" row; the clipboard says where it was and, 1 s later, where it is (a frame must be drawn: shoot or look)
      const h = this.storeScroll, spot = () => `offset: ${Math.round(h.offset().y)} content: ${Math.round(h.content_size().height)} view: ${Math.round(h.viewport_size().height)}`, before = spot();
      h.scroll_to_item(this.storeLast ?? 0); cx.notify(); this.paneSpot = { text: `storeroom scroll-end (item ${this.storeLast ?? 0}) | before: ${before} | after: `, spot, ticks: 0 }; return;
    }
    if (cmd.storeroom === "back") { this.storeroom = { ...this.storeroom, open: -1, note: "" }; cx.notify(); return; }
    if (cmd.storeroom === "new") return this.newCabinet(cmd.name || this.cabinetInput.value(), cx);
    if (cmd.storeroom === "start") return this.startCabinet(cx);
    if (cmd.storeroom === "stop") return this.stopCabinet(cx);
    if (cmd.storeroom === "terminal") return this.cabinetTerminal(cx);
    if (cmd.storeroom === "state") return tracked(cx, async (cx) => { await this.readRuns(cx); this.copy(this.archive.filter((c) => !c.archive).map((c) => `${c.id}: ${this.runOf(c).running ? "running" : "not running"}`).join("\n") || "no cabinets", cx); });
  }

  // UX-185: is each cabinet's agent running? cabinets.py state reads `hc ls`; unreadable is "not running" with the reason (the demo only remembers Start and Stop)
  runOf(c) {
    if (this.demo) return { running: !!this.storeroom?.started[c.id], address: "", why: "" };
    return this.storeroom?.runs?.[c.id] ?? { running: false, address: "", why: "" };
  }

  async readRuns(cx) {
    if (!this.storeroom || this.demo) return;
    let runs = {};
    try { runs = JSON.parse(await this.py("cabinets.py", ["state"], 20000)); } catch (e) { runs = {}; for (const c of this.archive) runs[c.id] = { running: false, address: "", why: `${e.message ?? e}`.split("\n")[0].slice(0, 160) }; }
    if (this.storeroom) this.storeroom = { ...this.storeroom, runs };
    cx.notify();
  }

  // Stop: ends that one cabinet's agent only; its folder, notes and memory stay, and Start brings it back
  stopCabinet(cx) {
    const c = this.archive[this.storeroom.open];
    if (!c || c.archive) return;
    return tracked(cx, async (cx) => {
      try {
        if (!this.demo) await this.py("cabinets.py", ["stop", c.id], 30000);
        this.storeroom = { ...this.storeroom, started: { ...this.storeroom.started, [c.id]: false }, note: `Stopped the agent in ${c.label}` };
        await this.readRuns(cx);
      } catch (e) { this.storeroom = { ...this.storeroom, note: `${e.message ?? e}`.split("\n")[0].slice(0, 160) }; }
      cx.notify();
    });
  }

  // Open terminal: the agent's terminal over the panel, the way a desk's Terminal button does it
  cabinetTerminal(cx) {
    const c = this.archive[this.storeroom.open];
    const r = c && !c.archive ? this.runOf(c) : null;
    if (!r?.running) { this.storeroom = { ...this.storeroom, note: "Start the agent first: no terminal to open" }; cx.notify(); return; }
    if (this.demo || !r.address) { this.storeroom = { ...this.storeroom, note: `Terminal of cabinet-${c.id} (demo: nothing opens)` }; cx.notify(); return; }
    this.peek({ address: r.address });
    cx.notify();
  }

  // New cabinet: makes the folder and its memory.md (demo and sandbox: a sample one in memory, never a real folder)
  newCabinet(name, cx) {
    return tracked(cx, async (cx) => {
      try {
        if (this.demo) {
          const id = name.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
          if (!id || this.archive.some((c) => c.id === id)) throw new Error(id ? `There is already a cabinet called ${id}` : "Give the cabinet a name");
          this.archive = [{ id, label: id, notes: [], memory: `# ${name.trim()}\n\nWhat is worth remembering about this subject.\n`, transcript: "", archive: false }, ...this.archive];
        } else { await this.py("cabinets.py", ["new", name], 20000); this.archive = await this.readArchive(); }
        this.cabinetInput.set_value("");
        this.storeroom = { ...this.storeroom, note: `Made the cabinet ${name.trim()}` };
      } catch (e) { this.storeroom = { ...this.storeroom, note: `${e.message ?? e}`.split("\n")[0].slice(0, 160) }; }
      cx.notify();
    });
  }

  // Start agent: one agent in the open cabinet's folder; demo and sandbox only mark it started, nothing runs
  startCabinet(cx) {
    const c = this.archive[this.storeroom.open];
    if (!c || c.archive) return;
    return tracked(cx, async (cx) => {
      try {
        if (!this.demo) await this.py("cabinets.py", ["start", c.id], 60000);
        this.storeroom = { ...this.storeroom, started: { ...this.storeroom.started, [c.id]: true }, note: `Started the agent in ${c.label}` };
        await this.readRuns(cx);
        for (const ms of [1500, 4000, 8000]) cx.timer.after(ms, (cx) => { this.readRuns(cx); }); // the agent takes a moment to appear in `hc ls`
      } catch (e) { this.storeroom = { ...this.storeroom, note: `${e.message ?? e}`.split("\n")[0].slice(0, 160) }; }
      cx.notify();
    });
  }

  // UX-158: the store room is a basement floor; cabinets and racks are sprites on it, each with a label. Only a label opens its text.
  storeroomView() {
    const s = this.storeroom, c = this.archive[s.open], making = s.open === -2;
    const width = this.widthCap ? Math.min(this.widthCap, this.size.width) : this.size.width;
    const lit = (b) => div().flex_none().rounded(6).bg(C.cream).child(b); // light buttons: the plain button is ink on nothing, near invisible on the dark floor
    const note = s.note ? [label(s.note, 12, C.white).font_semibold().w_full().min_w(0).whitespace_normal()] : [];
    const box = (id, title, text) => v_flex().w_full().min_w(0).gap(3).p(8).rounded(7).bg(C.white)
      .child(label(title, 11, C.muted).font_semibold())
      .child(div().id(id).w_full().min_w(0).child(label(text || "(empty)", 13, C.ink).w_full().min_w(0).whitespace_normal()));
    this.storeLast = c ? 3 + c.notes.length : 0; // the "End of list" row of the open cabinet
    const wide = width >= STORE_WIDE, open = !!c || making;
    const drawerW = wide ? 340 : Math.max(300, width - 44);
    const drawer = v_flex().id("storeroom-drawer").flex_none().w(drawerW).h_full().min_h(0).gap(8).p(10).rounded(8).bg("#3A3E46")
      .child(h_flex().flex_none().gap(6).items_center()
        .child(label(c ? `Cabinet: ${c.label}` : making ? "New cabinet" : "Cabinets", 14, C.white).font_semibold().flex_1().min_w(0))
        .when(!!c && !c.archive && this.runOf(c).running, (e) => e.child(lit(button("cabinet-terminal", "Open Terminal", (_e, cx) => this.storeCommand({ storeroom: "terminal" }, cx)))).child(lit(button("cabinet-stop", "Stop", (_e, cx) => this.storeCommand({ storeroom: "stop" }, cx)))))
        .when(!!c && !c.archive && !this.runOf(c).running, (e) => e.child(lit(button("cabinet-start", "Start", (_e, cx) => this.storeCommand({ storeroom: "start" }, cx)))))
        .when(open, (e) => e.child(lit(button("storeroom-back", "Back", (_e, cx) => this.storeCommand({ storeroom: "back" }, cx))))))
      .when(!!c && !c.archive, (e) => e.child(label(this.runOf(c).running ? "running" : `not running${this.runOf(c).why ? `: ${this.runOf(c).why}` : ""}`, 12, this.runOf(c).running ? C.gold : C.white).font_semibold().flex_none().w_full().min_w(0).whitespace_normal()))
      .child(label(c ? "Read-only: notes, memory and the chat. A shut cabinet runs nothing until you start an agent; Stop loses nothing." : "Shut cabinets cost nothing. Click a label on the floor to read it.", 12, C.white).flex_none().w_full().min_w(0).whitespace_normal())
      .children(note)
      .when(making, (e) => e.child(h_flex().flex_none().gap(6).items_center().child(boxed(Input.new(this.cabinetInput)).h(30).text_size(13).flex_1().min_w(0))
        .child(lit(button("cabinet-new", "Make cabinet", (_e, cx) => this.storeCommand({ storeroom: "new" }, cx))))))
      .when(!!c, (e) => e.child(v_flex().id("cabinet-body").flex_1().min_h(0).min_w(0).gap(8).track_scroll(this.storeScroll).overflow_y_scrollbar()
        .child(box("cabinet-memory", "Memory", c.memory))
        .child(box("cabinet-transcript", "Chat Transcript", c.transcript))
        .child(label(`Notes (${c.notes.length})`, 12, C.white).font_semibold())
        .children(c.notes.map((n, i) => box(`cabinet-note-${i}`, n.name, n.text)))
        .child(label("End of list", 11, C.white).w_full().py(6))))
      .when(!c && !making, (e) => e.child(v_flex().id("storeroom-body").flex_1().min_h(0).min_w(0).gap(6).overflow_y_scrollbar()
        .when(!this.archive.length, (x) => x.child(label(this.archiveWhy ? "Not read: nothing can be shown (see the line above)" : "No cabinets: none made yet", 12, C.white).w_full().min_w(0).whitespace_normal()))
        .children(this.archive.map((x, i) => h_flex().w_full().min_w(0).gap(6).items_center().p(6).rounded(7).bg(C.white)
          .child(label(x.label, 13, C.ink).font_semibold().flex_1().min_w(0))
          .when(!x.archive, (e) => e.child(label(this.runOf(x).running ? "running" : "not running", 11, C.muted)))
          .child(label(`${x.notes.length} ${x.notes.length === 1 ? "note" : "notes"}`, 11, C.muted))
          .child(button(`cabinet-list-${i}`, "Open", (_e, cx) => { this.storeroom = { ...s, open: i, note: "" }; cx.notify(); }))))));
    // the floor: the basement sprite with the cabinets and racks standing on it, scaled to the room left over
    const availW = width - 44 - (wide ? drawerW + 12 : 0), availH = this.size.height - HEADER - 16 - 24 - 52 - 8;
    const k = Math.max(0.2, Math.min(availW / STORE_FLOOR.w, availH / STORE_FLOOR.h)), q = (v) => Math.round(v * k);
    const spots = storeSpots(this.archive);
    const tag = (id, text, x, y, on, fn) => { // drawn after every sprite, so it sits over them
      const t = text.length > 18 ? `${text.slice(0, 17)}…` : text, w = t.length * 6.5 + 14;
      return div().id(id).absolute().left(q(x) - Math.round(w / 2)).top(q(y) - 9).px(5).rounded(3).border(1.5).border_color("#7a5b25").bg(on ? C.gold : id === "cabinet-add" ? "#e8f3df" : "#fffbe9")
        .cursor_pointer().on_click(fn).child(label(t, 11, "#3b2a0c").font_semibold().whitespace_nowrap());
    };
    const floor = div().id("storeroom-floor").relative().flex_none().w(q(STORE_FLOOR.w)).h(q(STORE_FLOOR.h))
      .child(image(`${CUT}/basement-floor.png`).absolute().left(0).top(0).w(q(STORE_FLOOR.w)).h(q(STORE_FLOOR.h)))
      .children(STORE_FURNITURE.map(([n, x, y, w, h]) => image(`${CUT}/${n}.png`).absolute().left(q(x)).top(q(y)).w(q(w)).h(q(h))))
      .children(spots.map((p) => image(`${CUT}/${p.sprite}.png`).absolute().left(q(p.x)).top(q(p.y)).w(q(p.w)).h(q(p.h))))
      .children(spots.map((p) => tag(`cabinet-show-${p.i}`, p.label, p.lx, p.ly, s.open === p.i, (_e, cx) => { this.storeroom = { ...s, open: p.i, note: "" }; cx.notify(); })))
      .child(tag("cabinet-add", "+ New cabinet", STORE_NEW.x, STORE_NEW.y, making, (_e, cx) => { this.storeroom = { ...s, open: -2, note: "" }; cx.notify(); }));
    return div().id("storeroom").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(10).gap(8).rounded(10).overflow_hidden().bg("#2A2D33").border(2).border_color(C.ink)
        .child(h_flex().flex_none().gap(6).items_center().child(image(`${CUT}/door-store.png`).w(25).h(44).flex_none()).child(label("Store room", 15, C.white).font_semibold()).child(div().flex_1())
          .child(lit(button("storeroom-close", "Close", (_e, cx) => { this.storeroom = null; cx.notify(); }))))
        .child(h_flex().flex_1().min_h(0).min_w(0).gap(12).items_start()
          .when(wide || !open, (e) => e.child(div().flex_1().min_w(0).flex().justify_center().child(floor)))
          .when(wide || open, (e) => e.child(drawer))));
  }

  // the command's way to open a reference file; a click goes through the link helper
  readDoc(path, cx) {
    return tracked(cx, async (cx) => {
      this.docs = { title: "File", tabs: [], files: { [path]: await readTextFile(path) }, at: [path] };
      cx.notify();
    });
  }

  // one starred item on its own, whole: the reading window's text view scrolls, selects and copies
  pinView(p, i) {
    const name = [...this.floors, BUILDING].find((f) => f.id === p.floor)?.name ?? p.floor;
    const body = linkFiles(pinBody(p), this.root);
    return div().id("pin-open").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`${p.kind === "answer" ? "Answer" : "Report"}  ·  ${name}  ·  ${p.when}`, 13, C.muted).font_semibold().flex_1().min_w(0))
          .child(button("pin-back", "Close", (_e, cx) => this.breakCommand({ breakroom: "back" }, cx)))
          .child(button("pin-unstar", "★ Unstar", (_e, cx) => { this.breakroom = { ...this.breakroom, open: -1 }; this.star(p.kind, p.floor, p.when, p.text, cx); }).bg(C.pale)))
        .child(div().flex_1().min_h(0).p(12).rounded(8).bg(theme().surface).text_size(13).text_color(theme().foreground)
          .child(TextView.markdown(`pin-${i}`, body).raw_html(false).selectable().scrollable()
            .on_link_click((url, cx) => this.followLink(url, cx)))));
  }

  // UX-159: the agents that are staffed and idle (nothing to do, no question open), on every floor and in the building
  resting() {
    return [...this.floors, BUILDING].flatMap((f) => this.seats(f).filter((s) => s.staffed && s.status === "idle").map((s) => ({ floor: f.name ?? f.id, role: s.role })));
  }

  breakroomView() {
    const b = this.breakroom;
    if (this.pins[b.open]) return this.pinView(this.pins[b.open], b.open);
    const width = this.widthCap ? Math.min(this.widthCap, this.size.width) : this.size.width;
    const lit = (x) => div().flex_none().rounded(6).bg(C.cream).child(x);
    const name = (id) => [...this.floors, BUILDING].find((f) => f.id === id)?.name ?? id;
    const room = b.room || "", resting = this.resting();
    const byFloor = Object.entries(resting.reduce((m, a) => { (m[a.floor] ??= []).push(roleName(a.role)); return m; }, {}));
    const pin = (p, i) => v_flex().w_full().min_w(0).gap(3).p(8).rounded(7).bg(C.white)
      .child(h_flex().gap(6).items_center()
        .child(label(`${p.kind === "answer" ? "Answer" : "Report"}  ·  ${name(p.floor)}  ·  ${p.when}`, 11, C.muted).font_semibold().flex_1().min_w(0))
        .child(button(`pin-show-${i}`, "Open", (_e, cx) => { this.breakroom = { ...b, open: i }; cx.notify(); }))
        .child(button(`pin-unstar-${i}`, "★ Unstar", (_e, cx) => this.star(p.kind, p.floor, p.when, p.text, cx)).bg(C.pale)))
      .child(label(preview(p.text), 13, C.ink).w_full().min_w(0).whitespace_normal())
      .when(!!pinReply(p), (e) => e.child(label(`Reply: ${preview(pinReply(p))}`, 13, C.muted).w_full().min_w(0).whitespace_normal()));
    const say = (t, c = C.white) => label(t, 12, c).flex_none().w_full().min_w(0).whitespace_normal();
    this.breakLast = room === "starred" ? Math.max(1, this.pins.length) : room === "resting" ? Math.max(1, byFloor.length) : BREAK_LINKS.length - 1; // the "End of list" row, for `breakroom-scroll-end`
    const end = () => label("End of list", 11, C.white).w_full().py(6);
    const title = { starred: "Starred", reference: "Reference", resting: `Resting (${resting.length})` }[room] ?? "Break Room";
    const wide = width >= BREAK_WIDE, open = !!room;
    const drawerW = wide ? 340 : Math.max(300, width - 44);
    const drawer = v_flex().id("breakroom-drawer").flex_none().w(drawerW).h_full().min_h(0).gap(8).p(10).rounded(8).bg("#4A3F36")
      .child(h_flex().flex_none().gap(6).items_center()
        .child(label(title, 14, C.white).font_semibold().flex_1().min_w(0))
        .when(open, (e) => e.child(lit(button("breakroom-room-back", "Back", (_e, cx) => this.breakCommand({ breakroom: "label", name: "" }, cx))))))
      .child(say("Nothing runs here and no tokens are spent. Stars are kept on this machine only (factory/state/pins.json), never in the repository."))
      .when(!!b.note, (e) => e.child(say(b.note)))
      .when(!room, (e) => e.child(say("Click a label on the floor: Starred on the board, Settings on the kitchen units (opens Settings), Reference on the shelf, Resting on the floor.")))
      .when(room === "reference", (e) => e.child(v_flex().id("breakroom-body").flex_1().min_h(0).min_w(0).gap(8).track_scroll(this.breakScroll).overflow_y_scrollbar()
        .children(BREAK_LINKS.slice(1).map((l, i) => h_flex().w_full().min_w(0).gap(8).items_center().p(8).rounded(7).bg(C.white)
          .child(label(l.text, 13, C.ink).font_semibold().flex_1().min_w(0))
          .child(this.linkTo(`break-link-${i + 2}`, `${this.root}/${l.path}`))))
        .child(end())))
      .when(room === "resting", (e) => e.child(v_flex().id("breakroom-body").flex_1().min_h(0).min_w(0).gap(6).track_scroll(this.breakScroll).overflow_y_scrollbar()
        .when(!resting.length, (x) => x.child(say("Nobody is resting: everyone is working or waiting on you")))
        .children(byFloor.map(([floor, roles]) => v_flex().w_full().min_w(0).gap(2).p(8).rounded(7).bg(C.white)
          .child(label(`${floor} (${roles.length})`, 13, C.ink).font_semibold().w_full().min_w(0))
          .child(label(roles.join(", "), 12, C.muted).w_full().min_w(0).whitespace_normal())))
        .child(end())))
      .when(room === "starred", (e) => e.child(v_flex().id("breakroom-body").flex_1().min_h(0).min_w(0).gap(6).track_scroll(this.breakScroll).overflow_y_scrollbar()
        .when(!this.pins.length, (x) => x.child(say("Nothing starred yet: star an answer in the reader, or a report in History")))
        .children(this.pins.map(pin))
        .child(end())));
    // the floor: the empty room sprite with the furniture on it, the resting agents sitting, and a label on the board, the units, the shelf and the floor
    const availW = width - 44 - (wide ? drawerW + 12 : 0), availH = this.size.height - HEADER - 16 - 24 - 52 - 8;
    const k = Math.max(0.2, Math.min(availW / BREAK_ROOM_AT.w, availH / BREAK_ROOM_AT.h)), q = (v) => Math.round(v * k);
    const tag = (id, text, x, y, on, fn) => div().id(id).absolute().left(q(x) - Math.round((text.length * 6.5 + 14) / 2)).top(q(y) - 9).px(5).rounded(3).border(1.5).border_color("#7a5b25").bg(on ? C.gold : "#fffbe9")
      .cursor_pointer().on_click(fn).child(label(text, 11, "#3b2a0c").font_semibold().whitespace_nowrap());
    const seated = resting.slice(0, BREAK_SEATS.length);
    const go = (n) => (_e, cx) => this.breakCommand({ breakroom: "label", name: n }, cx);
    const floor = div().id("breakroom-floor").relative().flex_none().w(q(BREAK_ROOM_AT.w)).h(q(BREAK_ROOM_AT.h))
      .child(image(`${CUT}/room-break-empty.png`).absolute().left(0).top(0).w(q(BREAK_ROOM_AT.w)).h(q(BREAK_ROOM_AT.h)))
      .children(BREAK_FURNITURE.map(([n, x, y, w, nw, nh]) => image(`${CUT}/furniture-${n}.png`).absolute().left(q(x)).top(q(y)).w(q(w)).h(q(w * nh / nw))))
      .children(seated.map((a, i) => image(`${CUT}/meet-${meetingCharacter(a.role)}f0.png`).absolute().left(q(BREAK_SEATS[i][0])).top(q(BREAK_SEATS[i][1])).w(q(36)).h(q(48))))
      .children(BREAK_LABELS.map(([id, text, x, y]) => tag(`breakroom-label-${id}`, text, x, y, room === id, go(id))))
      .child(tag("breakroom-label-resting", `Resting (${resting.length})${resting.length > seated.length ? `  +${resting.length - seated.length}` : ""}`, BREAK_RESTING_AT.x, BREAK_RESTING_AT.y, room === "resting", go("resting")));
    return div().id("breakroom").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(10).gap(8).rounded(10).overflow_hidden().bg("#2E2924").border(2).border_color(C.ink)
        .child(h_flex().flex_none().gap(6).items_center().child(image(`${CUT}/door-break.png`).w(25).h(44).flex_none()).child(label("Break Room", 15, C.white).font_semibold()).child(div().flex_1())
          .child(lit(button("breakroom-close", "Close", (_e, cx) => { this.breakroom = null; cx.notify(); }))))
        .child(h_flex().flex_1().min_h(0).min_w(0).gap(12).items_start()
          .when(wide || !open, (e) => e.child(div().flex_1().min_w(0).flex().justify_center().child(floor)))
          .when(wide || open, (e) => e.child(drawer))));
  }

  // everything the managers reported, whole and timed, newest first: the human's window into the work done
  historyView() {
    const all = [...this.floors, BUILDING];
    const f = all.find((x) => x.id === this.history.floor);
    const days = this.history.days;
    const meet = this.history.tab === "meetings";
    const show = (tab) => (_e, cx) => { this.history = { ...this.history, tab, days: [] }; const job = tracked(cx, (cx) => this.loadHistory(cx)); cx.notify(); return job; };
    const flat = days.flatMap((d) => d.entries);
    const n = (_d, e) => flat.indexOf(e) + 1;
    const card = (m) => v_flex().w_full().min_w(0).gap(3).p(8).rounded(7).bg(C.white).border(1).border_color(C.navy)
      .child(label(`${m.date}  ·  ${m.floor}`, 11, C.muted).font_semibold())
      .child(label(m.topic, 14, C.ink).font_semibold().w_full().min_w(0).whitespace_normal())
      .child(label(`In the room: ${m.members.map(roleName).join(", ") || "not recorded"}`, 12, C.ink).w_full().min_w(0).whitespace_normal())
      .when(!!m.options.length, (e) => e.child(label("Options", 11, C.muted).font_semibold())
        .children(m.options.map((o) => label(`• ${o}`, 12, C.ink).w_full().min_w(0).whitespace_normal())))
      .child(label(m.decision ? `Decision: ${m.decision}` : "No decision yet", 12, m.decision ? C.ink : C.muted).font_semibold().w_full().min_w(0).whitespace_normal());
    return div().id("history").flex_1().min_h(0).min_w(0).flex().p(8)
      .child(v_flex().flex_1().min_h(0).min_w(0).p(12).gap(8).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(h_flex().flex_none().gap(6).items_center()
          .child(label(`${meet ? "Meetings" : "History"} · ${f?.name ?? ""}`, 15, C.ink).font_semibold())
          .child(div().flex_1())
          .child(button("tab-reports", "Reports", show("reports")).when(!meet, (b) => b.bg(C.pale).border(2)))
          .child(button("tab-meetings", "Meetings", show("meetings")).when(meet, (b) => b.bg(C.pale).border(2)))
          .child(button("history-close", "Close", (_e, cx) => { this.history = null; cx.notify(); })))
        .child(floorPicker("history-", all.map((x) => [x.id, x.name]), this.history.floor, (id, _e, cx) => { this.history = { floor: id, tab: this.history.tab, days: [] }; const job = tracked(cx, (cx) => this.loadHistory(cx)); cx.notify(); return job; }))
        .child(boxed(Input.new(this.searchInput)).h(30).text_size(13))
        .child(v_flex().id("history-days").flex_1().min_h(0).min_w(0).gap(10).overflow_y_scrollbar()
          .when(!days.length, (e) => e.child(label(this.search ? "Nothing matches" : meet ? "No meetings yet: agents' meetings appear here once held" : "No history yet: managers' reports appear here from now on", 12, C.muted)))
          .children(meet ? days.map(card) : days.map((d) => v_flex().w_full().min_w(0).gap(6)
            .child(label(d.day, 12, C.muted).font_semibold())
            .children(d.entries.map((e) => v_flex().w_full().min_w(0).gap(2).p(8).rounded(7).bg(C.white).border(1).border_color(C.navy)
              .child(label(`${e.time}  ${roleName(e.who)}  ·  ${e.kind}`, 11, C.muted).font_semibold())
              .child(label(e.text, 13, C.ink).w_full().min_w(0).whitespace_normal())
              .child(h_flex().child(this.starButton(`star-report-${n(d, e)}`, "report", this.history.floor, `${d.day} ${e.time}`, e.text)))))))));
  }

  // bars compare floors with the busiest one; cache reads are listed apart as they are far cheaper
  spend() {
    const of = (f) => this.tokens[f.id] ?? { used: 0, cached: 0 };
    const most = Math.max(1, ...this.floors.map((f) => of(f).used));
    const total = (key) => this.floors.reduce((sum, f) => sum + of(f)[key], 0);
    return v_flex().flex_none().p(8).gap(5).rounded(8).border(1).border_color(C.navy).bg(C.surface)
      .child(label(`TOKENS TODAY · ${amount(total("used"))}`, 12, C.ink).font_semibold())
      .children(this.floors.map((f) => h_flex().gap(6).items_center()
        .child(div().w(88).flex_none().child(label(f.name, 11, C.ink).truncate()))
        .child(div().flex_1().h(10).rounded(3).border(1).border_color(C.navy).bg(C.white).overflow_hidden()
          .child(div().h_full().w(Math.round((of(f).used / most) * 104)).bg(BORDER.working)))
        .child(div().w(36).flex_none().flex().justify_end().child(label(amount(of(f).used), 11, C.ink)))))
      .child(label(`plus ${amount(total("cached"))} read from cache`, 11, C.muted))
      .child(this.agentTable())
      .child(label(`Opus: ${this.floors.filter((f) => of(f).opus).map((f) => `${f.name} ${amount(of(f).opus)}`).join(", ") || "none today"}`, 11, C.muted));
  }

  // FA-176: the worst agents today by cached tokens: the same rows `usage-agents` returns
  agentLines() {
    const k = (n) => amount(n);
    return this.agentTokens.slice(0, 8).map((a) => `${a.floor} ${a.role}: ${a.turns} turns · context max ${k(a.max_context)} mean ${k(a.mean_context)} · cached ${k(a.cached)} · fresh ${k(a.fresh)} · ${a.ratio}x${this.startLine(a)}`);
  }

  // FA-178: what the role loads at start (estimate: chars / 4), from startup.json
  startLine(a) {
    const w = this.startup?.[a.floor]?.[a.role] ?? this.startup?.[a.floor]?.[a.role.replace(/\d+$/, "")];
    return w ? ` · starts with ~${amount(w.tokens)}` : "";
  }

  agentTable() {
    const lines = this.agentLines();
    return v_flex().id("agent-tokens").flex_none().gap(2)
      .child(label("WORST AGENTS TODAY (turns · context max/mean · cached · fresh · cached per fresh · starts with, estimate)", 11, C.ink).font_semibold())
      .children(lines.length ? lines.map((t) => label(t, 11, C.ink).w_full().min_w(0).whitespace_normal()) : [label("no agent turns counted today", 11, C.muted)]);
  }

  // Send later (snailmail): the toggle beside Send, remembered per box type
  laterToggle(kind) {
    const on = this.later[kind];
    return button(`later-${kind}`, on ? "✉ Send later: on" : "✉ Send later", (_e, cx) => { this.later[kind] = !this.later[kind]; cx.notify(); }).bg(on ? C.gold : C.cream);
  }

  inbox(narrow = false) {
    const targets = [...this.floors, BUILDING];
    const target = targets.find((f) => f.id === this.target);
    // NEEDS YOU and what is above it stay put; only the area below scrolls
    const top = v_flex().flex_none().p(10).gap(10)
      .child(h_flex().flex_none().flex_wrap().gap(4).children(targets.map((f) => div().id(`to-${f.id}`).px(7).py(2).rounded(6).border(1)
        .border_color(C.navy).bg(f.id === this.target ? C.navy : C.white).cursor_pointer()
        .on_click((_e, cx) => { this.target = f.id; this.role = "manager"; this.clearNote(); this.liveRead(f, cx); cx.notify(); })
        .child(label([f.name, this.unread(f.id) && `● ${this.unread(f.id)}`, this.unanswered(f.id) && `◌ ${this.unanswered(f.id)}`, this.draftCount(f.id) && `✎ ${this.draftCount(f.id)}`].filter(Boolean).join(" "), 11, f.id === this.target ? C.cream : C.ink)))))
      .child(boxed(Textarea.new(this.input)).text_size(12))
      .child(v_flex().flex_none().gap(6).items_start()
        .child(button("send", sendLabel(this.later.floor, target, this.role), (_e, cx) => this.send(cx), true))
        .child(this.laterToggle("floor")))
      .when(this.later.floor, (e) => e.child(label(LATER_NOTE, 11, C.muted)))
      .when(!!this.note, (e) => e.child(this.noteLine(11, C.muted)))
      .child(this.alerts("NEEDS YOU", "needs", C.gold, C.pale, Math.round((this.size.height - HEADER - 50) * 0.4)));
    const fold = this.fold();
    const rest = v_flex().id("side").flex_1().min_h(0).px(10).pb(10).gap(10).overflow_y_scrollbar()
      .when(!!fold, (e) => e.child(fold))
      .when(this.hasSupport(), (e) => e.child(this.alerts("NEEDS SUPPORT", "blocked", C.red, C.rose)))
      .child(this.todo())
      .child(this.messages());
    if (narrow) { // UX-162: stacked, the whole inbox is one scrolling list, so the form at the top can never leave the list no room
      const kids = [top.flex_none(), ...(fold ? [fold] : []), ...(this.hasSupport() ? [this.alerts("NEEDS SUPPORT", "blocked", C.red, C.rose)] : []), this.todo(), this.messages()];
      this.inboxKids = kids.length;
      return v_flex().id("inbox-scroll").flex_1().min_h(0).gap(10).track_scroll(this.inboxScroll).overflow_y_scroll().children(kids.map((k, i) => i ? v_flex().flex_none().px(10).child(k) : k));
    }
    return v_flex().flex_1().min_h(0).child(top).child(rest);
  }

  // every ticked choice, in the order offered, then "Other" and anything typed
  sendAnswer(cx) {
    const asked = this.answering, { todo } = asked;
    if (asked.done) return; // an answered one is shown to read only
    if (todo) {
      if (this.reply.trim()) return this.desk("reply", todo, "Message sent", cx, this.reply.trim(), () => this.answered(asked));
      return;
    }
    const { f, q } = this.answering;
    const typed = this.reply.trim();
    const ticked = parseQuestion(q.text).choices.map((c) => c.label).filter((c) => c !== OTHER && this.picked.includes(c));
    const other = this.picked.includes(OTHER);
    // "Other" alone tells the asker nothing, and sending would close the question
    if (other && !typed) {
      this.fail("Say what \"Other\" is in the box, then send.");
      cx.notify();
      return;
    }
    const answer = [...ticked, other ? `${OTHER}: ${typed}` : typed].filter(Boolean).join("; ");
    if (answer) return this.desk("give", this.idOf(f, q), this.later.answer ? "Answer held for later" : "Answer sent", cx, answer, () => this.answered(asked), this.later.answer);
  }

  // runs one of the factory scripts and shows what it said
  async script(name, args) {
    const out = await exec(`${this.root}/factory/${name}`, args, { cwd: this.root, timeout: 300000 });
    if (out.code !== 0) throw new Error(out.stderr.trim() || `${name} failed`);
    return out.stdout.trim();
  }

  // the one note line (UX-105): a failure stays until closed or replaced, anything else clears itself after NOTE_LIFE
  get note() { return noteShown(this.noteState, Date.now())?.text ?? ""; }
  fail(text) { this.noteState = noteFail(text); }
  done(text) { this.noteState = noteDone(text, Date.now()); }
  clearNote() { this.noteState = null; }
  noteTick(cx) { if (this.noteState && !noteShown(this.noteState, Date.now())) { this.noteState = null; cx.notify(); } }
  noteLine(size, color) {
    const failed = !!this.noteState?.failed;
    const text = label(this.note, size, failed ? C.red : color).whitespace_normal(); // a long note wraps in full (UX-141)
    if (!failed) return text;
    return h_flex().gap(6).items_center().child(div().flex_1().min_w(0).child(text))
      .child(button("note-close", "×", (_e, cx) => { this.clearNote(); cx.notify(); }));
  }

  // starts the floor's app with made-up data and opens it, or stops it (factory/demo.py)
  runDemo(floor, command, cx) {
    if (checking() || this.demo) return;
    if (command === "start") this.done(`Opening the ${floor.name} demo…`); else this.clearNote();
    cx.notify();
    return tracked(cx, async (cx) => {
      const out = await exec("python3", ["-I", `${this.root}/factory/demo.py`, command, floor.id], { cwd: this.root, timeout: 60000 });
      if (out.code !== 0) this.fail(out.stderr.trim()); else if (out.stdout.startsWith("Not started")) this.done(out.stdout.trim()); else this.clearNote();
      await this.refresh(cx);
      cx.notify();
    });
  }

  // a node floor's inbox is read live when opened (remote.py keeps a 5 s cache), then the panel reloads what it copied
  liveRead(floor, cx) {
    if (checking() || this.demo || !floor.machine) return;
    return tracked(cx, async (cx) => {
      await exec("python3", ["-I", `${this.root}/factory/remote.py`, "live", floor.id], { cwd: this.root, timeout: 60000 });
      await this.refresh(cx);
      cx.notify();
    });
  }

  // how fresh a node floor's state is: its age, or that the node cannot be reached and a copy is shown
  liveLine(rem) {
    const l = rem.live;
    if (!l) return "";
    const age = (t) => { const s = Math.max(0, Math.round(Date.now() / 1000 - t)); return s < 90 ? `${s} s` : `${Math.round(s / 60)} min`; };
    return l.ok ? ` · live ${age(l.at)} ago` : ` · node unreachable, showing the copy from ${age(l.copy)} ago`;
  }

  remoteLine(floor, rem) {
    return `On ${rem.machine}${floor.node_agents ? "" : ", read-only"} · ${rem.terminals.length} terminals (${rem.terminals.filter((t) => t.state === "live").length} live)${rem.branch ? ` · ${rem.branch}: ${rem.commit}` : ""}${this.state?.[floor.id]?.mirrorFrom ? ` · tickets from ${this.state[floor.id].mirrorFrom}` : ""}${this.ci[floor.id]?.note ? ` · ${this.ci[floor.id].note}` : ""}${this.state?.[floor.id]?.notReady ? ` · Start floor will say: ${this.state[floor.id].notReady}` : ""}`;
  }

  // UX-144: selectable text (Cmd+C copies it); the same id and text on a refresh keeps the selection
  barView(floor, lines) {
    this.barSelectable = true;
    return div().min_w(0).text_size(11).line_height("15px")
      .child(TextView.html(`demo-bar-${floor.id}`, barHtml(lines)).selectable());
  }

  // the line above the floor while its demo is starting, up or broken: address and sign-in
  demoLine(floor) {
    const rem = this.apps[`remote:${floor.id}`];
    if (rem) {
      const live = this.liveLine(rem).replace(/^ · /, "");
      return h_flex().flex_none().items_start().gap(8).px(10).py(4).bg(C.pale)
        .child(this.barView(floor, [this.remoteLine(floor, rem)]).flex_1())
        .when(!!live, (e) => e.child(label(live, 11, C.ink).flex_none()));
    }
    const app = this.apps[floor.id];
    const lines = demoBarLines(floor.id, app);
    if (!lines) return null;
    return div().flex_none().px(10).py(4).bg(app.status === "failed" ? C.rose : C.pale).child(this.barView(floor, lines));
  }

  // UX-144: what the bar above a floor shows, as plain text (the remote floor's line included)
  barText(floor) {
    const rem = this.apps[`remote:${floor.id}`];
    if (rem) return [this.remoteLine(floor, rem), this.liveLine(rem).replace(/^ · /, "")].filter(Boolean).join("\n");
    return (demoBarLines(floor.id, this.apps[floor.id]) ?? []).join("\n");
  }

  // the interview is held in an agent's terminal, shown over the panel
  interview(cx) {
    if (checking() || this.demo) return;
    this.done("Opening your interview…");
    cx.notify();
    return tracked(cx, async (cx) => {
      try {
        this.peek({ address: (await this.script("start-interview.sh", [])).split("\n").pop() });
        this.clearNote();
      } catch (e) {
        this.fail(e.message ?? `${e}`);
      }
      cx.notify();
    });
  }

  // a floor's product page: a page that exists opens as a document; without one (or from `do factory.product-<floor>`,
  // which is the interview itself) the interview starts, seeding the draft first, shown over the panel
  productPage(floor, cx, interview = false) {
    if (checking() || this.demo) return;
    const path = `${this.root}/factory/my/briefs/${floor.id}.md`;
    this.done("Opening the product page…");
    cx.notify();
    return tracked(cx, async (cx) => {
      try {
        const text = interview ? null : await readTextFile(path).catch(() => null);
        if (text !== null) {
          this.docs = { title: "Product page", tabs: [], files: { [path]: text }, at: [path] };
        } else {
          this.peek({ address: (await this.script("start-interview.sh", [floor.id])).split("\n").pop() });
        }
        this.clearNote();
      } catch (e) {
        this.fail(e.message ?? `${e}`);
      }
      cx.notify();
    });
  }

  // starts a floor's agents, or restarts those that are not busy
  power(floor, restart, cx) {
    if (checking() || this.demo || this.powering) return;
    this.powering = floor.id;
    this.done(`${restart ? "Restarting" : "Starting"} ${floor.name}…`);
    cx.notify();
    return tracked(cx, async (cx) => {
      try {
        const said = await this.script(restart ? "restart-floor.sh" : "start-floor.sh", [floor.id]);
        const left = said.split("\n").filter((l) => l.startsWith("left ")).length;
        this.done(`${floor.name} ${restart ? "restarted" : "started"}${restart && left ? `; ${left} busy, left alone` : ""}`);
      } catch (e) {
        this.fail(e.message ?? `${e}`);
      }
      this.powering = null;
      await this.refresh(cx);
      cx.notify();
    });
  }

  addFloor(start, cx) {
    if (checking() || this.demo) return;
    const { name, path, note } = this.form;
    return tracked(cx, async (cx) => {
      try {
        const id = (await this.script("add_floor.py", [name, path, note])).split("\n").pop();
        this.floors = JSON.parse(await readTextFile(`${this.root}/factory/my/floors.json`)).floors;
        this.adding = false;
        this.startNow = false;
        this.open(id, cx);
        this.target = id;
        this.done(`Added ${name}`);
        if (start) this.power(this.floors.find((f) => f.id === id), false, cx);
      } catch (e) {
        this.fail(e.message ?? `${e}`);
      }
      cx.notify();
    });
  }

  // when you are not sure of the details, or the form will not do: say it in words
  askForFloor(cx) {
    const { name, path, note } = this.form;
    this.adding = false;
    this.startNow = false;
    this.target = BUILDING.id;
    this.draft = `Set up a new floor. Name: ${name || "?"}. Folder: ${path || "?"}. ${note}`;
    this.send(cx);
  }

  addForm() {
    const field = (key) => boxed(Input.new(this.fields[key])).h(34).text_size(13);
    return div().id("adding").flex_1().min_h(0).flex().items_center().justify_center().bg(C.navy)
      .child(v_flex().w(520).p(16).gap(10).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .child(label("Add a floor", 15, C.ink).font_semibold())
        .child(field("name")).child(field("path")).child(field("note"))
        .child(label("A new floor's agents may not push or merge: set push and merge in factory/my/floors.json to allow it. Starting costs no tokens; its pace decides whether it takes work by itself.", 11, C.muted))
        .when(!!this.note, (e) => e.child(this.noteLine(12, C.red)))
        .child(h_flex().gap(6).justify_end()
          .child(button("add-cancel", "Cancel", (_e, cx) => { this.adding = false; this.startNow = false; this.clearNote(); cx.notify(); }))
          .child(button("add-ask", "Ask the building manager", (_e, cx) => this.askForFloor(cx)))
          .child(button("add-start-now", this.startNow ? "☑ Start now" : "☐ Start now", (_e, cx) => { this.startNow = !this.startNow; cx.notify(); }).bg(this.startNow ? C.gold : C.cream))
          .child(button("add-only", "Add", (_e, cx) => this.addFloor(this.startNow, cx), true))));
  }

  // the whole question, any choices offered after " | ", and a box for your own words
  dialog() {
    const { f, q, todo, done } = this.answering;
    // the stack the header count opened: where this one stands, and Previous / Next
    const stack = this.stack && !todo ? stackView(this.stack, this.stackLive()) : null;
    const held = done && [...this.pending.items].find(([, p]) => p.id === this.idOf(f, q));
    // a to-do is shown whole, with nothing to tick
    const { question, why, any, choices } = todo ? { question: lines(q.text).join("\n\n"), why: "", any: false, choices: [] } : parseQuestion(q.text);
    const permit = /\[permit \w+\]$/.test(question); // only its own choices can allow anything
    const rows = done ? [] : choices.length && !permit ? [...choices.filter((c) => c.label !== OTHER), { label: OTHER, consequence: "Say what below" }] : choices;
    const toggle = (name, on, cx) => {
      this.pick(on ? this.picked.filter((c) => c !== name) : any ? [...this.picked, name] : [name]);
      cx.notify();
    };
    return div().id("answer").flex_1().min_h(0).flex().items_center().justify_center().bg(C.navy)
      .child(v_flex().id("answer-card").w(520).max_h(Math.max(300, this.size.height - 80)).p(16).gap(10).rounded(10).bg(C.cream).border(2).border_color(C.navy)
        .on_mouse_down_out((_e, cx) => this.clickOff(cx))
        .child(h_flex().w_full().gap(8).items_center()
          .child(div().flex_1().min_w(0).child(label(todo ? `Message ${f.name} · ${roleName(q.from)} about your to-do` : `${f.name} · ${roleName(q.from)} ${done ? "was asked" : "asks"}`, 13, C.muted).font_semibold()))
          .when(!!stack, (e) => e.child(label(`${stack.n + 1} of ${stack.items.length}`, 13, C.ink).font_semibold())))
        .when(done, (e) => e.child(label(held ? "Dismissed. It is still undoable for a few seconds." : "Answered. It is shown to read only.", 12, C.green)))
        .child(scrolls("question", Math.max(160, this.size.height - 340), v_flex().gap(10).pr(10)
          .child(label(question, 14, C.ink))
          .when(!!why, (e) => e.child(label(`Why: ${why}`, 12, C.ink)))
          .when(!!choices.length, (e) => e.child(label(permit ? "Allow once, alone, lets that command run once" : any ? "Pick any that apply" : "Pick one", 11, C.muted)))
          .children(rows.map((choice, i) => {
            const on = this.picked.includes(choice.label);
            const mark = any ? (on ? "☑" : "☐") : on ? "◉" : "○";
            return v_flex().id(`choice-${i}`).flex_none().px(10).py(6).rounded(7).border(on ? 2 : 1).border_color(on ? C.gold : C.navy)
              .bg(choice.recommended ? C.mint : on ? C.pale : C.white).cursor_pointer()
              .on_click((_e, cx) => toggle(choice.label, on, cx))
              .child(h_flex().w_full().gap(8).items_center()
                .child(div().flex_1().min_w(0).child(label(`${mark}  ${choice.label}`, 13, C.ink)))
                .when(choice.recommended, (r) => r.child(label("recommended ★", 12, C.green).font_semibold())))
              .when(!!choice.consequence, (e) => e.child(label(choice.consequence, 11, C.muted)));
          }))))
        .children(this.linkRows("dialog-link", q.text))
        .children(commandsOf(q.text).map((c, i) => h_flex().id(`command-${i + 1}`).flex_none().w_full().gap(6).items_center().px(8).py(4).rounded(6).bg(C.white).border(1).border_color(C.navy)
          .child(div().flex_1().min_w(0).child(label(c, 12, C.ink).w_full().min_w(0).whitespace_normal()))
          .child(button(`copy-command-${i + 1}`, this.copied === `${this.draftKey(this.answering)}#${i + 1}` ? "Copied" : "Copy", (_e, cx) => this.copyCommand(i + 1, c, cx)))))
        .when(!done, (e) => e.child(boxed(Textarea.new(this.replyInput)).text_size(13)))
        .when(!done && !todo && this.later.answer, (e) => e.child(label(LATER_NOTE, 11, C.muted)))
        .when(!!this.note, (e) => e.child(this.noteLine(11, C.muted)))
        .child(h_flex().flex_none().gap(6).justify_end().flex_wrap() // six buttons can be too wide for the dialog
          .when(!!stack, (row) => row
            .child(button("stack-prev", "Previous", (_e, cx) => this.stackGo(-1, cx)))
            .child(button("stack-next", "Next", (_e, cx) => this.stackGo(1, cx))))
          .child(button("dialog-cancel", "Close", (_e, cx) => { this.answering = null; this.stack = null; cx.notify(); }))
          .when(!!held, (row) => row.child(button("dialog-undo", "Undo", (_e, cx) => { this.undo(held[0], cx); this.stackReopen(f, q); })))
          .when(!todo && !done, (row) => row.child(button("dialog-dismiss", "Dismiss question", (_e, cx) => this.dismiss(f, q, cx))))
          .when(!todo && !done, (row) => row.child(button("dialog-outdated", "Out of date", (_e, cx) => this.outdated(f, q, cx))))
          .when(!todo, (row) => row.child(button("dialog-copy", "Copy", (_e, cx) => this.copy(q.text.split(" | ").join("\n"), cx))))
          .when(!todo && !!link(q.text), (row) => row.child(button("dialog-link", "Copy link", (_e, cx) => this.copy(link(q.text), cx))))
          .when(!done && !todo, (row) => row.child(this.laterToggle("answer")))
          .when(!done, (row) => row.child(button("dialog-send", todo ? "Send message" : this.later.answer ? "Hold for later" : "Send answer", (_e, cx) => this.sendAnswer(cx))))));
  }

  render() {
    this.typing = 0; // floorView sets it again when a developer types on the floor shown
    const floor = [...this.floors, BUILDING].find((f) => f.id === this.view);
    const meeting = this.view === MEETING.id;
    const { height } = this.size;
    const width = this.widthCap ? Math.min(this.widthCap, this.size.width) : this.size.width;
    const narrow = isNarrow(width);
    const free = Math.max(500, width - SIDE - 32);
    const leftW = this.slim ? RAIL : this.closed ? free : Math.round(free * 0.42);
    const inner = height - HEADER - 16 - 38;
    const number = floor ? this.floors.indexOf(floor) + 1 : 0;
    const title = meeting ? "Meeting room" : floor === BUILDING ? "Building manager's office" : floor ? `Floor ${number}: ${floor.name}${this.ciRed(floor) ? " (CI FAILING)" : ""}${floor.warning ? " ⚠ DEPLOYS WITHOUT YOU" : ""}` : "Floor";
    const add = button("add-floor", "+ Add floor", (_e, cx) => { this.adding = true; this.answering = null; this.clearNote(); cx.notify(); });
    // one of the full building and the floor is always on screen
    const shrink = button("shrink", "‹", (_e, cx) => { this.slim = true; this.closed = false; cx.notify(); });
    const grow = button("grow", "›", (_e, cx) => { this.slim = false; cx.notify(); });
    const close = button("close-floor", "✕", (_e, cx) => { this.closed = true; this.slim = false; cx.notify(); });
    const running = !!(floor && this.live[floor.id]?.length);
    const app = floor && this.demoLine(floor);
    const appOn = ["starting", "up"].includes(this.apps[floor?.id]?.status);
    const controls = h_flex().gap(4)
      .when(!!(floor?.path || floor?.machine), (e) => e.child(button("power", this.powering === floor.id ? "Working…" : running ? "Restart floor" : "Start floor", (_e, cx) => this.power(floor, running, cx))))
      .when(!!floor?.demo, (e) => e.child(button("demo", "Demo", (_e, cx) => this.runDemo(floor, "start", cx))))
      .when(appOn, (e) => e.child(button("demo-stop", "Stop demo", (_e, cx) => this.runDemo(floor, "stop", cx))))
      .when(!!floor && !meeting && !!floor.roles?.includes?.("CM"), (e) => e.child(button("drafts-open", draftsButton(this.draftCount(floor.id)), (_e, cx) => this.openDrafts(cx))))
      .when(!!(floor?.path || floor?.machine) && floor !== BUILDING, (e) => e.child(button("product-page", "Product page", (_e, cx) => this.productPage(floor, cx))))
      .child(button("history-open", "History", (_e, cx) => meeting ? this.openHistory(this.meetings[0] ? { id: this.meetings[0].floor } : BUILDING, cx, "meetings") : this.openHistory(floor ?? BUILDING, cx)))
      .child(close);
    const building = this.slim && !narrow
      ? card("FLOORS", grow).w(RAIL).flex_none().child(this.rail())
      : card("BUILDING OVERVIEW", h_flex().gap(4).child(add).child(shrink))
        .when(this.closed || narrow, (e) => e.flex_1().min_w(0)).when(!this.closed && !narrow, (e) => e.w(leftW).flex_none())
        .child(this.building(narrow ? width - 36 : leftW - 4, narrow ? NARROW_BUILDING - 112 : inner - 112, narrow)).child(this.meters());
    return v_flex().id("factory").size_full().when(!!this.heightCap, (e) => e.h(this.heightCap)).when(!!this.widthCap, (e) => e.w(this.widthCap)).overflow_hidden().bg(C.surface)
      .on_size_change((size, cx) => { this.size = size; cx.notify(); })
      .child(h_flex().when(!narrow, (e) => e.h(HEADER)).when(narrow, (e) => e.min_h(HEADER).flex_wrap().py(6).gap_y(6)).flex_none().px(16).gap(14).items_center().bg(C.navy)
        .child(v_flex()
          .child(label("SOFTWARE FACTORY — Agent HQ", 17, C.cream).font_semibold())
          .child(label(meeting ? "Building  ›  Meeting room" : floor ? `Building  ›  ${floor.name}` : "Building", 11, C.cream)))
        .child(div().flex_1())
        .child((() => { const n = this.visible(this.askRows()).length; const k = this.marks().size;
          return div().id("for-you-total").flex_none().px(10).py(4).rounded(6).bg(n ? C.gold : C.navy).border(1).border_color(n ? C.ink : C.cream)
            .when(!!n, (e) => e.cursor_pointer().on_click((_e, cx) => { this.openTop(cx); cx.notify(); }))
            .child(label(n || k ? `${n} for you${k ? ` · ${k} marked` : ""}` : "none for you", 13, n ? C.ink : C.cream).font_semibold()); })())
        .when(!!this.version, (e) => e.child(label(`v${this.version}`, 11, C.cream).id("version")))
        .child(button("tickets-open", "Tickets", (_e, cx) => this.showTickets(cx)).bg(C.cream))
        .child(button("settings-open", "Settings", (_e, cx) => this.openSettings(cx)).bg(C.cream))
        .child(button("reload-now", "Reload", (_e, cx) => this.reloadNow(cx)).bg(C.cream))
        .child(button("profile", "Your profile", (_e, cx) => this.interview(cx)).bg(C.cream))
        .child(label(this.demo ? "SAMPLE DATA" : this.error || (this.ci && Object.keys(this.ci).length ? "Live" : "Live · waiting for the first CI check"), 11, C.gold)))
      .when(!!updateOffer(this.updateState), (e) => e.child(this.updateBar()))
      // the dialog takes the place of the panels, so nothing behind it can be clicked
      .when(!!this.chat, (e) => { // the chat takes the right two-thirds; the chat's floor stays in view on the left
        const cf = this.chat.floor ?? floor, cw = Math.round((width - 32) / 3);
        return e.child(h_flex().flex_1().min_h(0).items_stretch().p(8).overflow_hidden()
          .child(card(cf === BUILDING ? "Building manager's office" : cf?.name ?? "Floor").w(cw).flex_none().min_h(0).overflow_hidden()
            .child(cf === BUILDING ? this.bossView(cw - 16, inner) : cf ? this.floorView(cf, cw - 16, inner) : div().flex_1().bg(C.navy)))
          .child(v_flex().flex_1().min_w(0).min_h(0).h_full().overflow_hidden().child(this.chatView())));
      })
      .when(!this.chat && !!this.cm, (e) => e.child(this.draftsView()))
      .when(!this.chat && !this.cm && !!this.docs, (e) => e.child(this.docsView()))
      .when(!this.chat && !this.docs && !!this.ticketList, (e) => e.child(this.ticketsView()))
      .when(!this.chat && !this.docs && !this.ticketList && !!this.answering, (e) => e.child(this.dialog()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !!this.opened, (e) => e.child(this.reader()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !!this.history, (e) => e.child(this.historyView()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.history && !this.settings && !!this.notesPage, (e) => e.child(this.notesView()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.history && !!this.settings, (e) => e.child(this.settingsView()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.history && !this.settings && !this.notesPage && !!this.breakroom, (e) => e.child(this.breakroomView()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.history && !this.settings && !this.notesPage && !!this.storeroom, (e) => e.child(this.storeroomView()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && this.adding, (e) => e.child(this.addForm()))
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.adding && !this.history && !this.settings && !this.notesPage && !this.breakroom && !this.storeroom && !narrow, (e) => e.child(h_flex().flex_1().min_h(0).p(8).gap(8)
        .child(building)
        .when(!this.closed && !!this.openEdition(), (e) => e.child(this.paperView()))
        .when(!this.closed && !this.openEdition(), (e) => e.child(card(title, controls).flex_1().min_w(0)
          .when(!!app, (c) => c.child(app))
          .child(meeting ? this.meetingView(free - leftW - 4, inner) : floor === BUILDING ? this.bossView(free - leftW - 4, inner) : floor ? this.floorView(floor, free - leftW - 4, app ? inner - 40 : inner) : div().flex_1().bg(C.navy))))
        .child(card("INBOX").w(SIDE).flex_none().child(this.inbox()))))
      // UX-162: a narrow window stacks building, floor and inbox in one column that scrolls, each pane at a fixed height that scrolls inside
      .when(!this.chat && !this.docs && !this.ticketList && !this.answering && !this.opened && !this.adding && !this.history && !this.settings && !this.notesPage && !this.breakroom && !this.storeroom && narrow, (e) => {
        const fw = width - 36, fh = Math.max(NARROW_PANE, inner);
        return e.child(v_flex().id("narrow-body").flex_1().min_h(0).p(8).gap(8).track_scroll(this.pageScroll).overflow_y_scroll()
          .child(building.h(NARROW_BUILDING).flex_none())
          .when(!this.closed && !!this.openEdition(), (e) => e.child(this.paperView().h(fh).flex_none()))
          .when(!this.closed && !this.openEdition(), (e) => e.child(card(title, controls).flex_none().h(fh).min_w(0)
            .when(!!app, (c) => c.child(app))
            .child(meeting ? this.meetingView(fw, fh - 40) : floor === BUILDING ? this.bossView(fw, fh - 40) : floor ? this.floorView(floor, fw, app ? fh - 80 : fh - 40) : div().flex_1().bg(C.navy))))
          .child(card("INBOX").w_full().flex_none().h(NARROW_PANE).child(this.inbox(true))));
      })
      .when(this.reloadAsk.due !== null, (e) => e.child(this.reloadBar())); // last: drawn over every view
  }
}
