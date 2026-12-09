# Software Factory

A one-screen control room for a team of coding agents. You see an isometric office tower with one storey per project;
click a storey and its desks appear in the middle, with an inbox on the right for questions, ideas and token use.
Windows in the tower light up as agents work, wait for you or get stuck.

![Software Factory](preview.png)

## What you see
One layout, one block (`mod: factory`) filling the window. Page background `#1B3B4B` (navy); panels cream `#F6F3E7`
with a 2px navy border and 10px corners; text ink `#2F2E27`. Three columns under a 52px navy header:
- **Header:** title "SOFTWARE FACTORY — Agent HQ" (white, 18px), a breadcrumb "Building › <floor>", a "Your profile" button
  and, in gold `#E3A72E`, "SAMPLE DATA" (demo) or "Live".
- **Left, "BUILDING OVERVIEW":** the tower, scaled to fit. The top storey is the building manager's; project storeys sit
  below it, the first project at the bottom, on a lawn. A sign left of each storey: floor name and a one-line summary
  (`CI FAILING` red, `N blocked` red, `N for you` brown `#8A5A00`, `N working` green `#2F4B3C`, `idle`/`empty` grey).
  The selected sign has a pale `#FBF0D2` fill and gold border; a red-pipeline storey is drawn red. Buttons "+ Add floor"
  and "‹"/"›" (narrow the tower to a slim list of floors). Below: a red warning line for any floor with a `warning`,
  then two bars "5 hour" and "Week" (percent used) and a "Work rate" line.
- **Middle, "Floor N: <name>":** an isometric room with one desk per role (MGR, BA, DEV, QA, UX, DOCS, SUP, INFRA, RES,
  SEC; or the floor's own `roles` list, with MGR always first). Each seated person has a speech bubble with what they
  are doing. Buttons: "Start floor", "Board" (opens that floor's tickets), "History", "Pace: <pace>", "✕". The building manager's office has the caretaker,
  front desk and treasurer instead. A "Meeting room" sign on the lawn opens a room whose members sit down while a meeting is on.
- **Right, "INBOX" (270px):** floor chips, an "Idea or direction, then Enter" box with a "SEND TO <FLOOR>" button,
  a collapsible "YOUR TO-DO (n)", "NEEDS YOU (n)" (gold header), "NEEDS SUPPORT (n)" (red header), "TICKETS · <floor>"
  (doing / todo / done counts and top tickets), "MANAGER NOTES", and "TOKENS TODAY" with a bar per floor.

## How it behaves
Statuses: **working** (green `#3E7A47` window, no mark), **needs** you (gold `#E3A72E`, "!"), **blocked** (red
`#B44532`, "✕"), **idle** (pale blue `#8FA9BF`). A desk shows the same colour on its border.
- Clicking a storey's sign or wall opens that floor; clicking a desk shows that agent's terminal (`terminal.peek`).
- A row in NEEDS YOU opens a dialog with the question, its choices (tick any that apply) and a free-text box;
  "Send answer", "Dismiss question", "Cancel", and "Open file" when the text names a file.
- The Pace button cycles off → manual → slow → steady → fast (tooltips: no new work, works only when you ask, every 2 hours,
  every 30 min, every 5 min). "+ Add floor" opens a form (name, folder, note) with Cancel, Ask the building manager,
  Add, Add and start. "History" is a full-screen list of a manager's reports by day, with a search box.
- A floor whose default branch has a failing pipeline turns red and gets a blocked row "CI is failing".
- Polling runs every few seconds in the background; nothing moves otherwise.

## Built from
- **Layout** `layouts/factory.json`: `{"id":"factory-root","type":"column","theme":"graphite","children":[{"id":"factory-tower",
  "type":"block","size":{"weight":1},"content":{"mod":"factory","props":{...}}}]}`. Props: `root` (a checkout of the factory
  repo; unused in demo), `demo` (true: sample floors and data, no files read, nothing sent), `start` (floor id to open),
  `ask`, `adding`, `history`, `slim`, `closed` (open a view for screenshots).
- **Mod** `mods/factory/`: `mod.json` is `{"place":"none"}`; `main.js` (the panel, a `View` using `gpui-kit` `div`/`image`
  and `gpui-base` `h_flex`/`v_flex`/`Input`), `status.js` (reads agents and state).
  Art is `assets/cut14/*.png`: `storey`, `storey-red`, `storey-boss`, `roof`, `ground`, `lit-<status>-<0..7>`,
  desk sprites and the room pictures, each placed by pixel coordinates in `main.js` (a storey is 428×342, a step along
  a wall is 64×32). Without the art the panel draws nothing: copy the folder whole.
- **herdr API used:** `props`, `readTextFile`, `writeTextFile`, `checking`, `run("terminal.peek", …)`, `hc([...])`, `exec(...)`.
  `hc` lists terminals and reads screens (agents are named `<floor>-<role>` with labels `role`, `task`, `ask`, `state`).
- **Programs and files it reaches (live mode only):** `python3 -I <root>/factory/{desk,history}.py`, the scripts in
  `<root>/factory/`, `open`, and files under `<root>/factory/{my,state}/`. It does not use the network itself.

## Watch out
- Demo mode is the only mode that works with nothing but this folder. Live mode needs the whole factory repo
  (<https://github.com/SSmale/Herdr-Office>) and `factory/my/floors.json`; set `demo` to false and `root` to its path.
- Reading `factory/my/floors.json` is outside this mod's folder: say so before adding it in live mode.
- Seats beyond eight windows only get a lit window if they need you or are blocked (they take an idle one's window).
- The art is large (about 15 MB); GitHub's folder view is slow but fine.
- Do not draw the tower by hand: the pictures decide every coordinate in `main.js`.

## Done when
- `herdr-app check` passes for `mods/factory`, and `layout.switch {name: "factory"}` shows the tower.
- With `demo: true` the header says SAMPLE DATA, five floors are listed (Dairy Shop, Notes App, Garden Sensors,
  Budget Tool, Recipe Box), Notes App is red with CI FAILING, and the warning line shows under the tower.
- Clicking another floor's sign changes the middle room and the breadcrumb.
- Clicking "Pace" changes its text through the five paces; clicking "History" opens the history view and "Close" leaves it.
- Starting from nothing but this recipe gives the same three-column picture as `preview.png`.
