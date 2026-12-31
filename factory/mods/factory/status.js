// Live agent status from herdr-core. Agents are named "<floor id>-<name>" and labelled role=.
import { hc, exec, readTextFile } from "herdr";
import { floorTerminals, agentRole, readFloors, viaArgs, VIA_TIMEOUT } from "./text.js";

const short = (s) => (s.length > 26 ? `${s.slice(0, 25)}…` : s);

// Claude Code reports its state to herdr-core (t.status.state), where "blocked" means it is waiting
// for the human. The agent's own report (factory/report.py) says when it needs support instead.
// Hook labels and the title spinner are fallbacks for programs that report nothing.
function read(t, floorId) {
  const labels = t.labels ?? {};
  const spinning = /^[\u2800-\u28ff]/.test(t.title ?? "");
  const reported = t.status?.state ?? labels.status ?? (spinning ? "working" : "idle");
  const status = labels.state === "blocked" ? "blocked"
    : labels.ask || reported === "blocked" || reported === "needs" ? "needs"
    : reported === "working" ? "working" : "idle";
  const say = status === "working" ? labels.task ?? "Working"
    : status === "needs" ? labels.ask ?? "Waiting for your approval"
    : status === "blocked" ? labels.task ?? "Blocked" : "";
  return { address: t.address, name: t.name, role: agentRole(t, floorId), task: labels.task, status, say: short(say), box: t.status?.kind === "question" };
}

// Claude Code's own spinner line while it cannot reach the API. Only a line that starts with a spinner counts,
// so an agent quoting these words is not flagged.
export const retrying = (screen) => /^\s*[·✢✳✶✻✽∗*]\s.*(will retry|Retrying in|check your network)/m.test(screen);

const run = (via, args) => (via.length ? (([cmd, ...rest]) => exec(cmd, [...rest, "hc", ...args], { timeout: VIA_TIMEOUT }))(viaArgs(via)) : hc(args));

async function stuck(agent, via = []) {
  if (agent.status !== "working") return agent;
  const out = await run(via, ["read", "--lines", "15", agent.address ?? agent.name]);
  return out.code === 0 && retrying(out.stdout) ? { ...agent, status: "blocked", say: "Retrying its connection" } : agent;
}

async function json(args, via = []) {
  const out = await run(via, [...args, "--json"]);
  if (out.code !== 0) throw new Error(out.stderr.trim() || `hc ${args[0]} failed`);
  return JSON.parse(out.stdout);
}

// FA-107: the host's attach shells for an address (labelled attach=<address> by the Terminal button)
export async function attachShells(address) {
  try { return (await json(["ls", "--label", `attach=${address}`])).terminals ?? []; } catch { return []; }
}

// { floor id: [{ role, status, say }] }. Floors are read at once, each within VIA_TIMEOUT (FA-108); a floor that does not
// answer keeps its last agents and is in `lost` until a read works again.
let lastAgents = {};
export const lost = new Set();
export async function liveAgents(floors) {
  const { found, unreachable } = await readFloors(floors, async (floor) => { // a floor on another machine is read through its via: the host hc has no such machine
    const terminals = await floorTerminals(floor, (via, args) => json(args, via));
    return Promise.all(terminals.map(({ via, terminal }) => stuck(read(terminal, floor.id), via)));
  }, lastAgents);
  lastAgents = found;
  lost.clear();
  unreachable.forEach((id) => lost.add(id));
  return found;
}

// UX-163: flagged.json, written by the timer, is {agent: {line, red}} for each blocked agent.
// The floor manager's findings: factory/state/<floor>/{questions,notes}.md.
// Open questions are lines like "- [ ] dev: which colour?"; notes are "- ..." lines, newest last.
// FA-175: a floor the timer parked ({ why, wakes }), or null
async function parkedOf(file) {
  try {
    const got = JSON.parse((await readTextFile(file)) ?? "null");
    return got?.parked ? { why: got.why, wakes: got.wakes } : null;
  } catch { return null; }
}

export async function floorState(root, floors) {
  const state = {};
  for (const floor of floors) {
    const dir = `${root}/factory/state/${floor.id}`;
    const lines = async (file) => ((await readTextFile(`${dir}/${file}`)) ?? "").split("\n");
    const flagText = (await lines("flagged.json")).join("");
    state[floor.id] = {
      questions: (await lines("questions.md")).map((l) => l.match(/^- \[ \] ([\w-]+): (.+)$/)).filter(Boolean).map((m) => ({ from: m[1], text: m[2] })),
      mirrorFrom: ((await lines("mirror-from.txt"))[0] ?? "").trim(), // a node floor's tickets come from this commit of its main
      notReady: lost.has(floor.id) ? "unreachable: its machine did not answer, the last good state is shown" : ((await lines("not-ready.txt"))[0] ?? "").trim(), // a floor on another machine that cannot start agents says why (FA-108: or that it is unreachable)
      flagged: (() => { try { return JSON.parse((flagText) || "{}"); } catch { return {}; } })(),
      parked: await parkedOf(`${dir}/parked.json`),
      notes: (await lines("notes.md")).filter((l) => l.startsWith("- ")).slice(-4).map((l) => l.slice(2)),
    };
  }
  return state;
}

// The managers' history for one floor, newest first, from factory/history.py: [{ day, entries: [{ time, who, kind, text }] }]
export async function managerHistory(root, floor, word = "") {
  const out = await exec("python3", ["-I", `${root}/factory/history.py`, "json", floor, word], { cwd: root, timeout: 30000 });
  return out.code === 0 ? JSON.parse(out.stdout) : [];
}

// Meetings held on one floor, newest first, from factory/meetings.py: [{ floor, date, topic, members, options, decision }]
export async function meetingRecords(root, floor, word = "") {
  const out = await exec("python3", ["-I", `${root}/factory/meetings.py`, "json", floor, word], { cwd: root, timeout: 30000 });
  return out.code === 0 ? JSON.parse(out.stdout) : [];
}

// Open questions ranked as the front desk asks them, and the human's to-do list: { questions, todos }
export async function questionOrder(root) {
  const out = await exec("python3", ["-I", `${root}/factory/desk.py`, "order"], { cwd: root, timeout: 30000 });
  return out.code === 0 ? JSON.parse(out.stdout) : { questions: [], todos: [] };
}

// Tokens used today per floor, written by factory/tokens.py: { floor id: { used, cached } }
export async function tokensToday(root) {
  const text = await readTextFile(`${root}/factory/state/tokens.json`);
  if (!text) return {};
  const { date, floors } = JSON.parse(text);
  const now = new Date(), two = (n) => String(n).padStart(2, "0");
  return date === `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}` ? floors : {};
}

// The worst agents today, written by factory/tokens.py: [{ floor, role, turns, max_context, mean_context, cached, fresh, ratio }]
export async function tokenAgents(root) {
  const text = await readTextFile(`${root}/factory/state/tokens.json`);
  if (!text) return [];
  const { date, agents } = JSON.parse(text);
  const now = new Date(), two = (n) => String(n).padStart(2, "0");
  return date === `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}` ? agents ?? [] : [];
}

// What each role loads at start, written by factory/startup_weight.py: { floor id: { role: { bytes, tokens } } }
export async function startupWeights(root) {
  const text = await readTextFile(`${root}/factory/state/startup.json`);
  if (!text) return {};
  try { return JSON.parse(text); } catch { return {}; }
}

// Todo, doing and done per floor, written by factory/board.py: { floor id: { doing: { count, top }, todo, done } }
export async function ticketBoard(root) {
  const text = await readTextFile(`${root}/factory/state/board.json`);
  return text ? JSON.parse(text) : {};
}

// Failing builds per floor, written by factory/ci.py: { floor id: { red, problems, unknown } }
export async function buildStatus(root) {
  const text = await readTextFile(`${root}/factory/state/ci.json`);
  return text ? JSON.parse(text) : {};
}

// What each floor's demo is doing, written by factory/demo.py: { floor id: { status, url, note } }
export async function demoStatus(root, floors) {
  const found = {};
  await Promise.all(floors.filter((f) => f.demo).map(async (f) => {
    const text = await readTextFile(`${root}/factory/state/demo/${f.id}.json`);
    if (text) found[f.id] = JSON.parse(text);
  }));
  await Promise.all(floors.filter((f) => f.machine).map(async (f) => { // a floor on another machine (factory/remote.py): read-only state
    const text = await readTextFile(`${root}/factory/state/remote/${f.id}.json`);
    if (text) found[`remote:${f.id}`] = JSON.parse(text);
    const live = await readTextFile(`${root}/factory/state/${f.id}/live.json`); // remote.py live: when the node was last read, and whether it answered
    if (text && live) found[`remote:${f.id}`].live = JSON.parse(live);
  }));
  return found;
}

// The plan's limits (factory/limits.py) and the budget settings: { five, week, perHour, floors: { id: { pace, stopAt } } } or null
export async function planUsage(root) {
  const [limits, budget, machine] = await Promise.all([readTextFile(`${root}/factory/state/limits.json`), readTextFile(`${root}/factory/my/budget.json`),
    readTextFile(`${root}/factory/state/machine.json`)]);
  const shares = await readTextFile(`${root}/factory/state/allocation.json`);
  if (!limits || !budget) return null;
  const { five_hour, seven_day, samples = [] } = JSON.parse(limits);
  const now = Date.now() / 1000;
  const used = (w) => (!w || w.resets_at <= now ? 0 : w.used_percentage); // a window that has reset is empty
  const first = samples[0], last = samples[samples.length - 1];
  const span = first ? last[0] - first[0] : 0;
  const { paces, floors, week = {} } = JSON.parse(budget);
  const ignored = week.ignore === true || (typeof week.ignore === "number" && week.ignore > now);
  const weekFull = !ignored && used(seven_day) >= (week.max ?? 99); // BL-166: same rule as budget.week_full
  const bank = shares ? { floors: Object.keys(JSON.parse(shares).weights) } : null;
  return { bank, disk: machine ? JSON.parse(machine) : null, five: used(five_hour), week: used(seven_day), weekFull, weekReset: weekFull ? seven_day.resets_at : null, perHour: span >= 300 ? Math.round(((last[1] - first[1]) * 3600) / span) : null,
    floors: Object.fromEntries(Object.entries(floors).map(([id, f]) => [id, { pace: f.pace, stopAt: paces[f.pace]?.five_hour_max ?? null }])) };
}

// The newspaper's editions, newest first, from factory/gazette.py: [{ id, number, day, at, since, floors, finished, waiting, stories, asks, read }]
export async function gazetteEditions(root) {
  const out = await exec("python3", ["-I", `${root}/factory/gazette.py`, "json"], { cwd: root, timeout: 30000 });
  return out.code === 0 ? JSON.parse(out.stdout) : [];
}

export async function markGazetteRead(root, id) {
  const out = await exec("python3", ["-I", `${root}/factory/gazette.py`, "read", id], { cwd: root, timeout: 30000 });
  if (out.code !== 0) throw new Error(`could not mark read: ${(out.stderr || "").trim().slice(0, 80)}`);
}
