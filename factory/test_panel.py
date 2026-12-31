"""The panel's text box helpers (factory/mods/factory/text.js), run with node."""
import json
import re
import shutil
import sys
import subprocess
import tempfile
import unittest

import nodever
from pathlib import Path

SOURCE = Path(__file__).parent / "mods" / "factory" / "text.js"

# a text area as the panel sees it. enter() may add its own break at the cursor; set_value raises no change
BOX = """
const sent = [], h = {};
const box = { v: "", at: 0, on(e, f) { h[e] = f; }, value() { return this.v; }, set_value(s) { this.v = s; this.at = s.length; },
  selected_range() { return { start: this.at, end: this.at }; }, set_selected_range(r) { this.at = r.start; } };
const type = (s, at) => { box.v = s; box.at = at === undefined ? s.length : at; h.change({}, null); };
const enter = (at, indent, shift) => {
  if (indent !== null) { box.v = box.v.slice(0, at) + "\\n" + indent + box.v.slice(at); box.at = at + 1 + indent.length; h.change({}, null); }
  else box.at = at;
  h.submit({ shift: !!shift }, null);
};
const put = watch(box, () => {}, () => sent.push(box.v));
"""


def run(steps):
    """What was sent after the steps."""
    # run as a plain script, which any node can do
    script = SOURCE.read_text().replace("export ", "") + BOX + steps + "\nconsole.log(JSON.stringify(sent));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def js(value):
    return json.dumps(value)


class OneFloorPicker(unittest.TestCase):
    def test_tickets_history_and_notes_share_the_one_floor_picker(self):
        js = (Path(__file__).parent / "mods" / "factory" / "main.js").read_text()
        self.assertEqual(js.count("const floorPicker = "), 1)
        for prefix in ("tickets-floor-", "history-", "notes-floor-"):
            self.assertIn(f'floorPicker("{prefix}"', js)
            self.assertNotIn(f"button(`{prefix}${{", js)


class ShuffleDesks(unittest.TestCase):
    def test_desks_are_shuffled_only_when_the_setting_is_on(self):
        js = (Path(__file__).parent / "mods" / "factory" / "main.js").read_text()
        self.assertIn("this.shuffle && i > 0", js)
        self.assertIn("desks?.shuffle === true", js)
        self.assertIn('set("desks.shuffle"', js)
        script = "const places = [1, 2, 3, 4, 5]; const o = { shuffle: false };\n" \
            "for (let i = places.length - 1; o.shuffle && i > 0; i--) { const j = 0; [places[i], places[j]] = [places[j], places[i]]; }\n" \
            "console.log(places.join());"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, "1,2,3,4,5")


class StoreyPlan(unittest.TestCase):
    def plan(self, large):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(storeyPlan({large})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_without_the_large_pictures_the_original_floor_is_drawn(self):
        p = self.plan("false")
        self.assertEqual((p["names"], p["w"], p["h"], len(p["windows"])), (["storey", "storey-red"], 428, 342, 8))

    def test_with_them_the_large_floor_has_nine_windows_inside_its_picture(self):
        p = self.plan("true")
        self.assertEqual((p["names"], p["w"], p["h"], len(p["windows"])), (["storey-large", "storey-large-red"], 432, 324, 9))
        self.assertTrue(all(0 < x < 432 and 0 < y < 324 + p["dy"] for x, y in p["windows"]))
        self.assertEqual((p["dy"], p["step"]), (83, 71))

    def tower(self, n):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(towerPlan({n}, 190, 8)));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_without_the_building_storey_the_roof_sits_on_the_top_floor(self):
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(towerPlan(3, 190, 8, false)));"
        t = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(len(t["storeys"]), 3)
        self.assertAlmostEqual(t["pieces"]["roof"]["y"], 8 - 8 - 12)  # UX-147: the roof is the same piece with or without the ornate storey
        self.assertIn("const BOSS_STOREY = true;", SOURCE.with_name("main.js").read_text())

    def test_the_tower_pieces_share_one_width_and_meet(self):
        for n in (0, 1, 3, 7):
            t = self.tower(n)
            p = t["pieces"]
            rim = p["roof"]["w"] * 1181 / 1345 / 1.03  # UX-147: the roof is drawn 1.03 over the body
            self.assertAlmostEqual(rim, t["bodyW"], places=1)
            # each storey's body (art 208..948) sits on the one below: same x, and one wall's height lower
            xs = {s["x"] for s in t["storeys"]}
            self.assertLessEqual(len(xs), 1)
            for a, b in zip(t["storeys"][1:], t["storeys"][2:]):  # the first floor is tucked under the ornate storey (UX-146)
                self.assertAlmostEqual(b["y"] - a["y"], t["step"], places=2)
            # the roof's left rim tip (art 329, drawn at the roof's scale) meets the top storey's slab tip (art 298): no storey top shows beside the roof
            # the foundation continues the walls: same body width, front corner on the storey's (art 563 vs 583), its slab (393) on the lowest base (690)
            if n:
                lowest = t["storeys"][n - 1]
                self.assertAlmostEqual(p["foundation"]["x"] + 563 * 0.375, lowest["x"] + 583 * 0.375, places=2)
                self.assertAlmostEqual(p["foundation"]["y"] + 393 * 0.375, lowest["y"] + 690 * 0.375, places=2)
            self.assertAlmostEqual((918 - 196) * 0.375, (939 - 216) * 0.375, delta=0.5)  # the walls are 722 and 723 art wide

    def test_the_demo_tower_commands(self):
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify([parseCommand('tower-3-red'), parseCommand('tower-7-seats-10'), parseCommand('tower-off'), parseCommand('building'), parseCommand('roof-shot')]));"
        got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got[0]["tower"], {"floors": 3, "red": True, "seats": 9})
        self.assertEqual(got[1]["tower"], {"floors": 7, "red": False, "seats": 10})
        self.assertIsNone(got[2]["tower"])
        self.assertTrue(got[3]["building"])
        self.assertEqual(got[4]["tower"]["floors"], 3)

    def test_a_remote_floor_is_fine_when_its_node_has_terminals_and_broken_when_not(self):  # UX-132
        script = SOURCE.read_text().replace("export ", "") + """
console.log(JSON.stringify([remoteSlabName({machine: "m", terminals: [{name: "a-dev"}]}), remoteSlabName({machine: "m", terminals: []}),
  remoteSlabName(undefined), parseCommand("remote-fine"), parseCommand("remote-broken"), remoteSlabBox("remote-fine", 10, 20)]));"""
        got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got[:3], ["remote-fine", "remote-broken", "remote-broken"])
        self.assertEqual((got[3]["remoteDemo"], got[4]["remoteDemo"]), ("fine", "broken"))
        self.assertAlmostEqual(got[5]["w"], 277.5)  # the storey's body width
        self.assertAlmostEqual(got[5]["y"] + got[5]["h"], 20 + 690 * 0.375)  # stands on the storey's base
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("remoteSlabName(", panel)
        for name in ("remote-fine", "remote-broken"):  # the box sizes are the PNGs' sizes
            png = (SOURCE.parent / "assets" / "cut17" / f"{name}.png").read_bytes()
            w, h = int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")
            self.assertIn(f'"{name}": [{w}, {h}]', SOURCE.read_text())

    def test_the_large_tower_draws_state_on_the_painted_windows_only(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("rooftop", panel)
        self.assertIn("(no second picture over it)", panel)
        self.assertIn("paneOf(i, s.staffed ? s.status : null)", panel)  # a CI-red floor never changes its panes
        self.assertIn("plan.names[redOf(f) ? 1 : 0], tower.storeys", panel)  # CI red: the red wall only
        self.assertIn('img("storey-manager"', panel)  # the Building's own storey is the manager's floor sprite (UX-175)
        self.assertNotIn("storey-boss", panel + SOURCE.with_name("main.js").read_text())
        self.assertNotIn("LIT[s.status][1], Math.max(7, q(12))", panel)  # no tags on the windows
        self.assertIn('img("foundation"', panel)

    def test_the_building_has_its_own_storey_so_cards_and_storeys_line_up(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("towerPlan(n + (BOSS_STOREY ? 1 : 0), X, TOP, BOSS_STOREY)", panel)  # flag on: one storey more than the floors, the Building's
        self.assertIn("tower.storeys[si(j)]", panel)  # floor j sits on storey j+1 with the flag on (storey 0 is the Building's), else on j
        self.assertIn("y = j < 0 && !large ? FLOORS - 95 : oy(j)", panel)  # every sign sits on its own storey

    def test_a_window_shows_the_pane_of_its_state_on_its_wall_face(self):
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify([paneOf(0,'working'), paneOf(4,'idle'), paneOf(5,'needs'), paneOf(8,'blocked'), paneOf(2,null), paneOf(2,'working',true)]));"
        got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, ["pane-green-l", "pane-blue-l", "pane-yellow-r", "pane-red-r", None, "pane-green-l"])  # CI red never recolours a pane

    def test_every_pane_is_on_its_painted_hole_within_one_pixel(self):
        sys.path.insert(0, str(Path(__file__).parent))
        import windows_measure
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(Array.from({length: 9}, (_, i) => paneBox(i))));"
        boxes = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        for name in ("storey-large", "storey-large-red"):
            holes = windows_measure.holes(windows_measure.CUT / f"{name}.png")
            self.assertEqual(len(holes), 9, name)
            for i, ((cx, cy, w, h), b) in enumerate(zip(holes, boxes)):
                k = 0.375
                got = (b["x"] + b["w"] / 2, b["y"] + b["h"] / 2, b["w"], b["h"])
                for g, want in zip(got, (cx * k, cy * k, w * k, h * k)):
                    self.assertLessEqual(abs(g - want), 1, f"{name} window {i}: pane {got} hole {(cx * k, cy * k, w * k, h * k)}")
                self.assertGreater(b["w"], 0)

    def test_a_remote_slab_has_a_pane_on_each_of_its_painted_holes(self):  # UX-148
        sys.path.insert(0, str(Path(__file__).parent))
        import windows_measure
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(Array.from({length: SLAB_WINDOWS.length}, (_, i) => slabPaneBox(i))));"
        boxes = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(len(boxes), 8)  # five on the left face, three on the right
        dark = lambda p: p[3] > 200 and sum(p[:3]) < 200
        w, h, px = windows_measure.read_png(windows_measure.CUT / "remote-broken.png")
        k = 277.5 / 498
        for i, b in enumerate(boxes):  # the dark frame of the hole runs along each pane's edge, and wall lies just outside it
            x0, y0, x1, y1 = (int(v / k) for v in (b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]))
            cy = (y0 + y1) // 2
            self.assertTrue(any(dark(px[cy][x]) for x in range(x0, x0 + 4)), f"slab window {i} left edge")
            self.assertTrue(any(dark(px[cy][x]) for x in range(x1 - 4, x1)), f"slab window {i} right edge")
            self.assertFalse(dark(px[cy][x0 - 4]) or dark(px[cy][x1 + 4]), f"slab window {i} spills onto the wall")
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("slabPaneBox(i)", panel)
        self.assertIn('slab === "remote-broken" ? null', panel)  # a broken floor shows no live panes

    def test_the_remote_demo_commands_show_the_building_with_its_slab(self):  # UX-148
        panel = (SOURCE.parent / "main.js").read_text()
        line = [l for l in panel.splitlines() if "if (cmd.remoteDemo)" in l][0]
        for want in ("remote: cmd.remoteDemo", "this.leaveScreens()", "this.slim = false", "this.closed = false"):
            self.assertIn(want, line)  # no open screen or rail hides the building
        self.assertIn("demo.remote && f.tower === 0", panel)  # floor 1 of the demo is the remote slab, with panes

    def test_a_remote_floor_of_three_roles_gets_three_panes_with_their_states(self):  # UX-148
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(['working','idle','needs'].map((s, i) => paneOf(i, s))));"
        got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, ["pane-green-l", "pane-blue-l", "pane-yellow-l"])

    def test_the_boss_storey_fits_under_the_roof_with_the_same_body(self):  # UX-175: the manager's floor sprite, squashed 8% in width
        t = self.tower(3)
        b, st = t["boss"], t["storeys"][0]
        sx, sy = b["w"] / (1152 * 0.375), b["h"] / (864 * 0.375)
        self.assertAlmostEqual(sx / sy, 0.92, places=6)  # squashed 8%: its roof edges rise 24 degrees, a floor's 27
        self.assertAlmostEqual(b["x"] + 75 * sx * 0.375, st["x"] + 208 * 0.375, places=2)  # its slab starts where a storey's does
        self.assertAlmostEqual(1001 * sx, 740, places=6)  # and is as wide: the same body as a storey
        self.assertAlmostEqual(b["y"] + 298 * sy * 0.375, 298 * 0.375, places=1)  # its slab tip on the storey's tip under the roof

    def test_the_first_floor_touches_the_ornate_storey_at_any_floor_count(self):  # UX-146
        for n in (2, 4, 8, 14):  # storeys: the Building's own plus 1, 3, 7, 13 floors
            t = self.tower(n)
            b, f = t["boss"], t["storeys"][1]
            sy = b["h"] / (864 * 0.375)
            edge = t["storeys"][0]["y"] + b["y"] + 523 * sy * 0.375  # the manager storey's lower edge at its body edge
            self.assertAlmostEqual(f["y"] + 300 * 0.375, edge, places=2)  # the floor's slab tip is on it: no sky between
            self.assertLess(f["y"] - t["storeys"][0]["y"], t["step"])
            self.assertGreater(f["y"] - t["storeys"][0]["y"], t["step"] - 20)  # a nudge, not a different layout

    def test_the_roof_slab_is_no_wider_than_the_ornate_band_and_sits_up(self):  # UX-143
        t = self.tower(3)
        band = 740 * 0.375  # the manager storey's slab (UX-175), as wide as a floor's
        self.assertAlmostEqual(1181 * t["pieces"]["roof"]["w"] / 1345 / 1.03, band, places=6)  # UX-147: the human's fit: the rim is 1.03 of the band
        self.assertEqual(t["pieces"]["roof"]["y"], -12)  # top 8 minus ROOF_UP 8 minus the 12 the human moved it up

    def test_the_roof_is_the_humans_fit_at_any_floor_count_and_the_demo_matches_live(self):  # UX-147
        for n in (2, 12):  # the live Building of 11 floors is 12 storeys; the demo tower of 11 is the same call
            r = self.tower(n)["pieces"]["roof"]
            rf = 277.5 / 1181
            self.assertAlmostEqual(r["w"], 1345 * rf * 1.03, places=6)
            self.assertAlmostEqual(r["h"], 736 * rf * 1.03, places=6)
            self.assertAlmostEqual(r["x"] + r["w"] / 2, 190 + 277.5 / 2 - 655 * rf + 1345 * rf / 2, places=6)  # centred where the plan's roof was
            self.assertAlmostEqual(r["y"], -12, places=6)
        main = SOURCE.with_name("main.js").read_text()
        self.assertIn("towerPlan(n + (BOSS_STOREY ? 1 : 0), X, TOP, BOSS_STOREY)", main)  # live and demo (`tower-<n>`) share the one call

    def test_click_rows_cover_each_floors_panes_without_overlap_or_gap(self):  # UX-143
        for n in (1, 3, 9):
            script = SOURCE.read_text().replace("export ", "") + f"\nconst t = towerPlan({n} + 1, 190, 8); console.log(JSON.stringify({{t, rows: hitRows(t), panes: Array.from({{length: 9}}, (_, i) => paneBox(i))}}));"
            got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
            rows, t = got["rows"], got["t"]
            self.assertEqual(len(rows), n + 1)
            self.assertAlmostEqual(rows[0]["top"], t["pieces"]["roof"]["y"], places=6)  # the roof is the Building's
            for a, b in zip(rows, rows[1:]):
                self.assertAlmostEqual(a["bottom"], b["top"], places=6)  # no gap, no overlap
            for st, r in zip(t["storeys"], rows):
                self.assertLess(r["top"], r["bottom"])
                for p in got["panes"]:
                    self.assertTrue(r["top"] <= st["y"] + p["y"] + p["h"] / 2 <= r["bottom"], f"{n} floors: pane centre outside its own row")
            self.assertGreaterEqual(rows[-1]["bottom"], t["storeys"][-1]["y"] + 690 * 0.375 - 1e-6)  # the lobby is clickable

    def test_a_red_storey_is_the_same_size_as_the_healthy_one_and_is_loaded_before_it_is_needed(self):
        cut = SOURCE.parent / "assets" / "cut17"
        dims = [(cut / f"{n}.png").read_bytes()[16:24] for n in ("storey-large", "storey-large-red")]
        self.assertEqual(dims[0], dims[1])  # same box, so it tucks up under the floor above exactly like the blue one
        panel = (SOURCE.parent / "main.js").read_text()
        # the first sight of the red picture used to paint one frame late: the floor showed as bare foundation (UX-146)
        self.assertRegex(panel, r'img\("storey-large-red", [^)]*\b1, 1\)')

    def test_the_panel_picks_by_the_files_on_disk(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("storey-large-red", panel)
        self.assertIn("storeyPlan(large)", panel)


class Files(unittest.TestCase):
    def test_a_file_is_opened_by_a_link_never_a_button(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertNotIn("Open file", panel)
        # the link helper and the markdown reader are the only ways in
        self.assertEqual(panel.count("this.openFile("), 2)


class DraftLink(unittest.TestCase):
    def parse(self, url):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(draftLink({json.dumps(url)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_an_issue_or_pull_url_is_a_link_built_from_its_parts(self):
        got = self.parse("https://github.com/acme/widgets/issues/7")
        self.assertEqual((got["repo"], got["number"], got["kind"], got["label"]), ("acme/widgets", 7, "issue", "acme/widgets #7 (issue)"))
        self.assertEqual(self.parse("https://github.com/acme/widgets/pull/12/")["kind"], "pull request")

    def test_anything_else_is_not_a_link(self):
        for url in ("javascript:alert(1)", "https://evil.example/acme/widgets/issues/1", "https://github.com/acme/widgets/issues/7 x",
                    "https://github.com/acme/widgets/issues/7?a=b", "https://github.com/../widgets/issues/7", "", None):
            self.assertIsNone(self.parse(url), url)

    def test_the_drafts_screen_uses_it_and_a_command_presses_it(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("draftLink(d.link)", panel)
        self.assertEqual(self.parse_cmd("draft-link-2"), {"draftsLink": 2})

    def parse_cmd(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(parseCommand({json.dumps(text)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)


class DocsView(unittest.TestCase):
    def lines(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(plainLines({json.dumps(text)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_a_document_is_plain_lines_with_headings_kept_and_blank_runs_folded(self):
        got = self.lines("# Roadmap\n\n\nUpdated 2026-12-17\n\n## Now: a | b\n- [x](t.md) *bold* `c`\n\n")
        self.assertEqual(got, [{"level": 1, "text": "Roadmap"}, {"level": 0, "text": ""}, {"level": 0, "text": "Updated 2026-12-17"},
                               {"level": 0, "text": ""}, {"level": 2, "text": "Now: a | b"}, {"level": 0, "text": "- [x](t.md) *bold* `c`"}])
        self.assertEqual(self.lines(""), [])

    def test_the_docs_view_draws_plain_labels_not_the_markdown_view(self):
        panel = (SOURCE.parent / "main.js").read_text()
        view = panel[panel.index("  ticketsView() {"):panel.index("  follow(url, cx) {")]
        self.assertIn("plainLines(text)", view)
        self.assertNotIn("TextView", view)


class TicketLabels(unittest.TestCase):
    def test_a_ticket_row_shows_its_status_in_title_case(self):
        panel = (SOURCE.parent / "main.js").read_text()
        row = panel[panel.index("  ticketRow("):panel.index("  ticketGroup(")]
        self.assertNotIn("label(t.status,", row)
        self.assertIn("label(titleCase(t.status),", row)


class Buttons(unittest.TestCase):
    def test_every_button_is_made_by_the_shared_helper(self):
        panel = (SOURCE.parent / "main.js").read_text()
        helper = panel[panel.index("const pressed = (id"):panel.index("const TICKET_ROWS")]
        for part in (".active(", ".opacity(", "jobs.get(id)", "failed", "WORKING_AFTER"):
            self.assertIn(part, helper)
        # the slow actions hand their promise back to it
        for call in ("desk(", "runDemo(", "power(", "moveTicket(", "sendChat(", "addFloor(", "interview(", "productPage(", "showTickets(", "followFile(", "openFile(", "openHistory("):
            body = panel[panel.index(f"\n  {call}"):]
            self.assertIn("tracked(cx", body[:900], call)

    def test_the_floor_header_has_one_button_for_each_thing(self):
        panel = (SOURCE.parent / "main.js").read_text()
        for gone in ('button("board"', 'button("pace"', 'meeting ? "Meetings" : "History"'):
            self.assertNotIn(gone, panel)
        top = panel[panel.index('button("tickets-open"'):panel.index('button("reload-now"')]
        for moved in ("update-check", "update-undo", "changelog"):  # UX-137: they live in Settings now
            self.assertNotIn(f'button("{moved}"', top)
            self.assertIn(f'button("{moved}"', panel[panel.index("  settingsView() {"):])
        for top_id in ("tickets-open", "settings-open"):
            self.assertIn(f'button("{top_id}"', top)

    def test_the_rail_shows_both_doors_and_only_the_break_room_one_opens(self):  # UX-108
        panel = (SOURCE.parent / "main.js").read_text()
        rail = panel[panel.index("\n  rail() {"):panel.index("// ---- middle: the selected floor")]
        self.assertNotIn("rail-breakroom", rail)  # UX-154: the wooden door moved to the floor wall
        self.assertNotIn("door-break", rail)
        self.assertIn("if (cmd.railBreakroom) return this.pressRailDoor(cx)", panel)
        self.assertNotIn("rail-storeroom", rail)  # UX-152: the iron door moved to the floor wall
        self.assertNotIn("door-store", rail)
        floor = panel[panel.index("\n  floorView(f, w, h) {"):panel.index("// ---- right: inbox and alerts")]
        self.assertIn('img("door-store", STORE_DOOR.x, STORE_DOOR.y, STORE_DOOR.w, STORE_DOOR.h)', floor)
        self.assertIn('.id("floor-storeroom-door")', floor)
        self.assertIn('img("door-break", BREAK_DOOR.x', floor)
        self.assertIn('.id("floor-breakroom-door")', floor)
        self.assertIn("this.openStoreroom(cx)", floor)
        self.assertNotIn('button("breakroom-open"', panel)  # UX-154: the doors are the way in
        self.assertIn('"Store Room", "door-store"', floor)  # a label under each door, bigger on hover
        self.assertIn('"Break Room", "door-break"', floor)
        self.assertNotIn("none yet", rail)
        for name in ("door-break", "door-store"):
            self.assertTrue((SOURCE.parent / "assets" / "cut17" / f"{name}.png").exists(), name)

    def test_every_break_room_furniture_file_is_cut_and_named_in_files_md(self):  # UX-154
        import re
        panel = (SOURCE.parent / "main.js").read_text()
        placed = re.findall(r'\["([a-z-]+)"(?:, \d+){5}\]', panel[panel.index("const BREAK_FURNITURE"):panel.index("const BREAK_LABELS")])
        self.assertGreaterEqual(len(placed), 10)
        files = (SOURCE.parents[3] / "docs" / "files.md").read_text()
        for name in placed + ["sofa-back"]:
            f = f"furniture-{name}.png"
            self.assertTrue((SOURCE.parent / "assets" / "cut17" / f).exists(), f)
            self.assertIn(f, files)
        self.assertTrue((SOURCE.parent / "assets" / "cut17" / "room-break-empty.png").exists())

    def test_the_break_room_door_command_opens_it_and_the_doors_fit_the_rail(self):  # UX-108 fix
        text = (SOURCE.parent / "text.js").read_text()
        self.assertIn('text === "press-break-room-door"', text)
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.cm = this.settings = this.notesPage = this.storeroom = null;\n    this.breakroom = { open: -1", panel)
        self.assertIn(".w(25).h(44).flex_none()", panel)

    def test_a_panel_call_to_a_script_always_has_a_timeout_and_the_archive_read_has_a_limit(self):  # UX-151
        import re
        panel = (SOURCE.parent / "main.js").read_text()
        for m in re.finditer(r'exec\([^;\n]*factory/(?:[a-z_]+\.py|\$\{name\})[^;\n]*', panel):
            self.assertIn("timeout", m.group(0), m.group(0)[:80])
        self.assertIn("timeout }", panel)  # py() passes its own
        self.assertIn("const ARCHIVE_TIMEOUT = 5000", panel)
        read = panel[panel.index("  async readArchive() {"):panel.index("  storeCommand(cmd, cx) {")]
        self.assertNotIn("setTimeout", read)
        self.assertIn('"timeout"', read)
        self.assertIn('"cabinets.py", ["list"], ARCHIVE_TIMEOUT', read)
        self.assertIn("The cabinets could not be read:", panel)
        self.assertIn("`unreadable: ${this.archiveWhy}`", panel)

    def test_no_timer_global_the_shell_lacks_is_used_outside_the_one_default(self):  # UX-149
        text = (SOURCE.parent / "text.js").read_text()
        self.assertEqual(text.count("setTimeout"), 1)
        self.assertEqual(text.count("clearTimeout"), 1)
        self.assertIn("if (timer) timer.cancel()", text)
        self.assertIn("useTimer((ms, fn) => cx.timer.after", (SOURCE.parent / "main.js").read_text())

    def test_the_settings_label_opens_settings_at_once(self):  # UX-184
        panel = (SOURCE.parent / "main.js").read_text()
        view = panel[panel.index("  breakroomView() {"):panel.index("  // everything the managers reported")]
        self.assertIn('cmd.breakroom === "label" && cmd.name === "settings") return this.openSettings(cx, "breakroom")', panel)
        self.assertNotIn('room === "settings"', view)
        self.assertNotIn("Open Settings", view)
        self.assertIn('ok = ["starred", "settings", "reference", "resting", ""]', panel)  # the other labels still open their panel
        self.assertIn('if (back === "breakroom") this.openBreakroom(cx)', panel)

    def test_the_break_room_is_a_floor_of_furniture_with_labels_and_scrolling_lists(self):  # UX-159, UX-164
        import re
        panel = (SOURCE.parent / "main.js").read_text()
        view = panel[panel.index("  breakroomView() {"):panel.index("  // everything the managers reported")]
        for kept in ("breakroom-floor", "room-break-empty", "furniture-${n}", "meet-${meetingCharacter", "breakroom-label-", "breakroom-close", "pin-show-", "break-link-", "Nothing starred yet", "End of list", "breakroom-room-back"):
            self.assertIn(kept, view)
        self.assertNotIn("breakRoomPicture", panel)
        self.assertIn(".track_scroll(this.breakScroll).overflow_y_scrollbar()", view)
        self.assertIn("v_flex().id(\"breakroom-drawer\").flex_none().w(drawerW).h_full().min_h(0)", view)  # the drawer is as tall as the room, so its list scrolls instead of growing
        self.assertIn("pin-unstar", panel)
        files = (SOURCE.parents[3] / "docs" / "files.md").read_text()
        for path in re.findall(r"`(factory/mods/factory/assets/cut17/[\w.-]+\.(?:png|jpg))`", files):
            self.assertTrue((SOURCE.parents[3] / path).exists(), path)
        for name in ("room-break",):
            png = (SOURCE.parent / "assets" / "cut17" / f"{name}.png").read_bytes()
            self.assertEqual(png[25], 6, name)
        for n in re.findall(r'\["([a-z-]+)", \d+, \d+, \d+, \d+, \d+\]', panel[panel.index("const BREAK_FURNITURE"):panel.index("const BREAK_LABELS")]):
            self.assertTrue((SOURCE.parent / "assets" / "cut17" / f"furniture-{n}.png").exists(), n)

    def test_the_store_room_screen_is_read_only_and_exercisable(self):  # UX-149
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("if (cmd.storeroom) return this.storeCommand(cmd, cx)", panel)
        self.assertIn('this.py("cabinets.py", ["list"], ARCHIVE_TIMEOUT)', panel)
        for button in ("storeroom-back", "storeroom-close", "cabinet-show-", "cabinet-new", "cabinet-start", "cabinet-stop", "cabinet-terminal"):
            self.assertIn(button, panel)
        view = panel[panel.index("  storeroomView() {"):panel.index("  // the command's way to open a reference file")]
        self.assertNotIn("writeTextFile", view)
        self.assertIn("No cabinets", view)
        self.assertIn("cabinet-${", panel)  # UX-158: the human's filing cabinet sprite, not an emoji
        self.assertNotIn("🗄", view)
        self.assertIn('x.notes.length === 1 ? "note" : "notes"', view)
        self.assertIn("lit(button(", view)
        self.assertIn("if (cmd.close) { this.leaveScreens(); this.closePeek(); cx.notify(); return; }", panel)  # close repaints
        # the agent terminal popup is a host overlay: close shuts it with overlay.close, only if the panel opened it
        self.assertIn('run("overlay.close", {})', panel)
        self.assertIn('if (action[0] === "terminal.peek") this.peeking = true;', panel)
        self.assertIn("this.peeking = true; run(...terminalAction(", panel)
        self.assertIn('open: i, note: ""', view)  # a status line does not follow into another screen
        self.assertIn("cx.timer.after(ms", panel)  # light buttons on the dark floor
        for n in range(4):
            self.assertTrue((SOURCE.parent / "assets" / "cut17" / f"cabinet-{n}.png").exists())
        # UX-158: the room is a floor: the basement sprite with cabinets and racks standing on it, a label on each
        self.assertIn("basement-floor.png", view)
        self.assertIn("storeSpots(this.archive)", view)
        self.assertIn("cabinet-show-${p.i}", view)  # the label opens the text; the sprite alone does not
        self.assertIn("cabinet-add", view)
        self.assertIn("End of list", view)
        self.assertNotIn("room-storage", view)
        self.assertIn(".flex_1().min_h(0).min_w(0).gap(8).track_scroll(this.storeScroll).overflow_y_scrollbar()", view)  # long text scrolls inside its own view
        for n in ("basement-floor", "store-00", "store-01", "store-03", "store-04", "store-05", "store-06", "store-11", "store-12", "store-13"):
            png = (SOURCE.parent / "assets" / "cut17" / f"{n}.png").read_bytes()
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n", n)

    def test_the_meeting_room_has_four_characters_picked_by_role(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn('MEETING_CHARS = ["", "yellow-", "green-", "overalls-"]', panel)
        self.assertIn("meet-${meetingCharacter(who)}${side}${pose}", panel)
        for char in ("yellow", "green", "overalls"):
            for side in "fb":
                for pose in range(4):
                    png = SOURCE.parent / "assets" / "cut17" / f"meet-{char}-{side}{pose}.png"
                    self.assertTrue(png.exists(), png.name)
                    self.assertEqual(png.read_bytes()[16:24], (312).to_bytes(4, "big") + (416).to_bytes(4, "big"), png.name)

    def test_the_start_now_tick_goes_off_when_the_add_form_is_cancelled_or_added(self):
        panel = (SOURCE.parent / "main.js").read_text()
        add = panel[panel.index("\n  addFloor("):panel.index("\n  askForFloor(")]
        self.assertIn("this.startNow = false", add)
        cancel = panel[panel.index('button("add-cancel"'):panel.index('button("add-start-now"')]
        self.assertIn("this.startNow = false", cancel)

    def test_a_button_still_working_after_30_seconds_shows_no_reply_and_unlocks(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("const NO_REPLY_AFTER = 30000", panel)
        self.assertIn('job.failed = "no reply"', panel)
        helper = panel[panel.index("const pressed = (id"):panel.index("const TICKET_ROWS")]
        # both the drawing and the press go through expire(), and a repaint is scheduled at 30 s
        self.assertGreaterEqual(helper.count("expire(jobs.get(id))"), 2)
        self.assertIn("NO_REPLY_AFTER + 20", helper)

    def test_expire_marks_only_a_job_working_for_30_seconds(self):
        import shutil
        import subprocess
        if not nodever.usable():
            self.skipTest("no node")
        panel = (SOURCE.parent / "main.js").read_text()
        code = panel[panel.index("const NO_REPLY_AFTER"):panel.index("// What pressing a button does")].replace("const jobs", "var jobs")
        out = subprocess.run(["node", "-e", code + """
const a = expire({ since: 0, failed: null }, 29999), b = expire({ since: 0, failed: null }, 30000), c = expire({ since: 0, failed: "x" }, 99999);
console.log(JSON.stringify([a.failed, b.failed, c.failed]));"""], capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '[null,"no reply","x"]', out.stderr)

    def test_a_buttons_look_can_be_asked_for_by_command(self):
        import shutil
        import subprocess
        if not nodever.usable():
            self.skipTest("no node")
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("lookOf(jobs.get(cmd.buttonState))", panel)
        self.assertIn("pressed(id, () => new Promise(", panel)  # the test buttons go through the shared helper
        code = panel[panel.index("const WORKING_AFTER"):panel.index("// What pressing a button does")].replace("const jobs", "var jobs")
        out = subprocess.run(["node", "-e", code + """
const j = (since, failed = null) => ({ since, failed });
console.log(JSON.stringify([lookOf(undefined, 5), lookOf(j(0), 299), lookOf(j(0), 300), lookOf(j(0), 30000), lookOf(j(0, "boom"), 1)]));"""], capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '["idle","pressed","working","failed: no reply","failed: boom"]', out.stderr)

    def test_a_press_on_a_button_does_not_reach_the_row_around_it(self):
        # UX-092: Send now, Cancel and Follow up sit inside a clickable row; they must not open its dialog
        panel = (SOURCE.parent / "main.js").read_text()
        helper = panel[panel.index("const button = (id"):panel.index("const tracked = ")]
        self.assertIn("cx?.stop_propagation?.()", helper)
        rows = panel[panel.index("  messages() {"):panel.index("  hasSupport()")]
        for call in ("send-now-", "cancel-held-", "follow-held-"):
            self.assertIn(f"button(`{call}", rows)  # all three are made by the shared button()

    def test_the_do_commands_press_through_the_same_handler_as_a_click(self):
        panel = (SOURCE.parent / "main.js").read_text()
        for call in ('pressed("send", ', 'pressed("dialog-send", ', 'pressed("chat-send", '):
            self.assertIn(call, panel)
        self.assertIn("pressed(id, onClick, e, cx);", panel)


class SendButtons(unittest.TestCase):
    def test_the_send_buttons_use_the_helper_and_hand_back_their_promise(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn('button("send",', panel)
        self.assertNotIn('div().id("send")', panel)
        for call in ("releaseHeld(m, cx) {", "cancelHeld(m, cx) {", "send(cx) {", "sendAnswer(cx) {"):
            body = panel[panel.index(f"\n  {call}"):]
            self.assertIn("return this.desk(", body[:1500], call)


class ReaderButtons(unittest.TestCase):
    """UX-174: Back, End Message, then the message actions, then the one solid Send Reply"""
    def row(self, **state):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(readerButtons({json.dumps(state)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_an_ordinary_message_row_in_visual_order(self):
        got = self.row(reply=True, typed="")
        self.assertEqual([b["label"] for b in got], ["Back", "Mark As Read", "☆ Star", "Escalate to managers", "Send Reply"])
        self.assertEqual([b["kind"] for b in got], ["leave", "message", "message", "alert", "primary"])

    def test_only_send_reply_is_solid_and_it_needs_text(self):
        self.assertEqual([b["kind"] for b in self.row(reply=True, typed="hi") if b["kind"] == "primary"], ["primary"])
        send = lambda typed: [b for b in self.row(reply=True, typed=typed) if b["id"] == "reader-send"][0]
        self.assertTrue(send("")["disabled"])
        self.assertTrue(send("  \n ")["disabled"])
        self.assertFalse(send("hi")["disabled"])

    def test_a_waiting_message_adds_end_message_apart_from_the_rest(self):
        got = self.row(reply=False, waiting=True)
        self.assertEqual([b["label"] for b in got], ["Back", "End Message", "☆ Star", "Escalate to managers"])
        self.assertTrue([b for b in got if b["id"] == "reader-stop"][0]["apart"])

    def test_end_message_and_escalate_confirm_steps(self):
        end = [b for b in self.row(waiting=True, endAsk=True) if b["id"] == "reader-stop"][0]
        self.assertEqual((end["label"], end["red"]), ("End It?", True))
        esc = [b for b in self.row(waiting=True, escalateAsk=True) if b["id"] == "reader-escalate"][0]
        self.assertEqual(esc["label"], "Send Again?")
        done = [b for b in self.row(waiting=True, escalated=True) if b["id"] == "reader-escalate"][0]
        self.assertEqual(done["label"], "Escalated")

    def test_starred_label_and_no_word_close(self):
        got = self.row(reply=True, starred=True, waiting=True, typed="x")
        self.assertIn("★ Starred", [b["label"] for b in got])
        self.assertFalse([b for b in got if "Close" in b["label"]])
        panel = (SOURCE.parent / "main.js").read_text()
        reader = panel[panel.index("  reader() {"):][:5000]
        self.assertNotIn('"Close"', reader)


class TodoReading(unittest.TestCase):
    def test_a_todo_row_opens_the_dialog_and_has_no_read_button(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel[panel.index("  todo() {"):][:3000]
        self.assertNotIn("todo-read-", body)
        self.assertNotIn("this.reading", body)
        self.assertIn("this.readTodo(t, cx)", body[:body.index("todo-done-")])
        for b in ("todo-done-", "todo-say-", "todo-copy-", "todo-link-"):
            self.assertIn(f"button(`{b}", body)
        self.assertIn('${todo ? "todo" : "message"}-${m.id}', panel)


class TerminalLast(unittest.TestCase):
    def test_only_the_terminal_buttons_a_prompt_and_the_interview_open_a_terminal(self):
        panel = (SOURCE.parent / "main.js").read_text()
        calls = [l.strip() for l in panel.splitlines() if "this.peek(" in l]
        allowed = ['button("chat-terminal"', 'button(`peek-${i}`', "this.peek({ address:", "// peek-allowed: permission prompt", "// peek-allowed: do command"]
        for l in calls:
            self.assertTrue(any(a in l for a in allowed), f"a new path to the terminal: {l}")
        self.assertEqual(len(calls), 7)  # UX-185: the open cabinet's Open Terminal
        self.assertNotIn('"now-terminal"', panel)


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class Enter(unittest.TestCase):
    """Enter sends what the box held, without the break the text area may answer it with."""

    def test_at_the_end(self):
        self.assertEqual(run('type("abc"); enter(3, "");'), ["abc"])

    def test_in_the_middle_with_its_indent(self):
        self.assertEqual(run(f'type({js("  one two")}); enter(5, "  ");'), ["  one two"])

    def test_at_the_end_of_a_line_before_an_unindented_one(self):
        self.assertEqual(run(f'type({js("  a" + chr(10) + "b")}); enter(3, "  ");'), ["  a\nb"])
        listed = "x\n  - one\n  - two"
        self.assertEqual(run(f'type({js(listed)}); enter({len("x" + chr(10) + "  - one")}, "  ");'), [listed])

    def test_in_a_draft_put_back_before_anything_is_typed(self):
        self.assertEqual(run('put("first second"); enter(5, "");'), ["first second"])
        self.assertEqual(run('type("else"); put("first second"); enter(5, "");'), ["first second"])

    def test_a_selection_replaced_by_the_break_comes_back(self):
        self.assertEqual(run('type("one two three"); box.v = "one three"; enter(4, "");'), ["one two three"])

    def test_enter_that_added_nothing_keeps_the_typed_breaks(self):
        self.assertEqual(run(f'type({js("a" + chr(10))}); type({js("a" + chr(10) + "b")}); enter(3, null);'), ["a\nb"])
        self.assertEqual(run(f'type({js("a" + chr(10))}); type({js("a" + chr(10) + " ")}); enter(3, null);'), ["a\n "])
        self.assertEqual(run('put("ab"); enter(2, null);'), ["ab"])

    def test_shift_enter_sends_nothing_and_keeps_its_break(self):
        self.assertEqual(run('type("ab"); enter(2, "", true);'), [])
        self.assertEqual(run('type("ab"); enter(2, "", true); enter(3, null);'), ["ab\n"])


class WeekBanner(unittest.TestCase):
    def banner(self, *args):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(weekBanner({', '.join(js(a) for a in args)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_banner_only_when_full_and_says_held_count_and_stop(self):
        self.assertIsNone(self.banner(False, None, 3))
        said = self.banner(True, 2_000_000_000, 3)
        self.assertTrue(said.startswith("Week Full: messages wait until "))
        self.assertIn("3 held", said)
        self.assertIn("stop after this step", said)
        self.assertIn("the reset", self.banner(True, None, 0))

    def test_main_uses_the_banner_and_the_demo_flag(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("weekBanner(true", main)
        self.assertIn("cmd.weekFullDemo", main)


class NarrowPanel(unittest.TestCase):
    def test_narrow_width_rule(self):
        script = SOURCE.read_text().replace("export ", "") + "console.log(JSON.stringify([NARROW_W, [0, 705, 899, 900, 1200, 1280].map(isNarrow)]));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [900, [False, True, True, False, False, False]])

    def test_building_scale_readable_when_narrow(self):
        script = SOURCE.read_text().replace("export ", "") + "console.log(JSON.stringify([buildingScale(669, 308, 650, 1500, false), buildingScale(669, 308, 650, 1500, true), buildingScale(300, 308, 650, 1500, true)]));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        wide, narrow, tiny = json.loads(out.stdout)
        self.assertLess(wide, 0.25)  # fitted to the height: unreadable cards
        self.assertGreater(narrow, 0.95)  # fitted to the width: the pane scrolls
        self.assertEqual(tiny, 0.6)
        self.assertGreater(narrow * 1500, 308)  # the drawing is taller than the pane, so the pane has something to scroll to
        main = (SOURCE.parent / "main.js").read_text()
        # the scrolling drawing must not shrink to the pane (QA: content measured as the view, offset stuck at 0)
        self.assertIn('id("building-scroll")', main)
        self.assertRegex(main, r'id\("building-scroll"\)[^\n]*child\(scene\.flex_none\(\)\)\.child\(div\(\)\.id\("building-end"\)')
        # scroll_to_item(kids - 1) is the bottom only when the pane has a last child other than the first
        self.assertRegex(main, r"building: 2, page: 3")

    def test_panel_width_command(self):
        script = SOURCE.read_text().replace("export ", "") + 'console.log(JSON.stringify([parseCommand("panel-width 705"), parseCommand("panel-width off"), parseCommand("panel-width")]));'
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [{"panelWidth": "705"}, {"panelWidth": "off"}, {"usage": "panel-width"}])

    def test_scroll_pane_command(self):
        script = SOURCE.read_text().replace("export ", "") + 'console.log(JSON.stringify(["scroll-inbox bottom", "scroll-building top", "scroll-page bottom", "scroll-inbox", "scroll-floor top"].map(parseCommand)));'
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        got = json.loads(out.stdout)
        self.assertEqual(got[:3], [{"scrollPane": "inbox", "scrollTo": "bottom"}, {"scrollPane": "building", "scrollTo": "top"}, {"scrollPane": "page", "scrollTo": "bottom"}])
        self.assertEqual(got[3], {"usage": "scroll"})
        self.assertIsNone(got[4])


class Commands(unittest.TestCase):
    def parse(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(parseCommand({js(text)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_update_commands_and_offer(self):
        self.assertEqual(self.parse("update-now"), {"update": "apply"})
        self.assertEqual(self.parse("update-later"), {"update": "later"})
        self.assertEqual(self.parse("update-check"), {"update": "check"})
        self.assertEqual(self.parse("update-undo"), {"update": "undo"})
        expr = ('[updateOffer({}), updateOffer({available: {version: "0.2.0"}}).version, updateOffer({available: {version: "0.2.0"}, skipped: "0.2.0"}), '
                'updateOffer({available: {version: "0.3.0"}, skipped: "0.2.0"}).version]')
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify({expr}));"
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [None, "0.2.0", None, "0.3.0"])

    def test_changelog_command(self):
        self.assertEqual(self.parse("changelog"), {"changelog": True})

    def test_draft_count_command(self):
        self.assertEqual(self.parse("draft-count"), {"draftCount": True})
        self.assertEqual(self.parse("label-count"), {"labelCount": True})
        self.assertEqual(self.parse("finding-count"), {"findingCount": True})  # FA-174
        self.assertEqual(self.parse("no-human-gate"), {"noGate": True})

    def test_drafts_commands(self):
        self.assertEqual(self.parse("drafts"), {"drafts": "open"})
        self.assertEqual(self.parse("drafts-send-2"), {"draftsSend": 2})

    def test_a_screen(self):
        self.assertEqual(self.parse("history-lamp"), {"screen": "history", "id": "lamp"})

    def test_an_agents_chat(self):
        self.assertEqual(self.parse("chat-lamp-dev"), {"screen": "chat", "id": "lamp-dev"})

    def test_send_keeps_the_text_whole(self):
        self.assertEqual(self.parse("chat-send hello  there: ok"), {"send": "hello  there: ok"})

    def test_undo_dismiss_and_done(self):
        self.assertEqual(self.parse("undo"), {"undo": True})
        self.assertEqual(self.parse("dismiss-2"), {"act": "dismiss", "n": 2})
        self.assertEqual(self.parse("done-1"), {"act": "done", "n": 1})
        self.assertEqual(self.parse("outdated-3"), {"act": "outdated", "n": 3})
        self.assertEqual(self.parse("answer-copy"), {"answerCopy": "text"})
        self.assertEqual(self.parse("answer-link"), {"answerCopy": "link"})
        self.assertIsNone(self.parse("done-x"))

    def test_plan_commands(self):
        self.assertEqual(self.parse("plan-fa-050"), {"planOpen": "FA-050"})
        self.assertEqual(self.parse("plan-comment cut step 2"), {"planComment": "cut step 2"})
        self.assertEqual(self.parse("plan-approve"), {"planPress": "approve"})
        self.assertEqual(self.parse("plan-changes"), {"planPress": "changes"})
        self.assertIsNone(self.parse("plan-x"))

    def test_read_a_todo_in_the_reading_window(self):
        self.assertEqual(self.parse("read-todo-2"), {"readTodo": 2})
        self.assertIsNone(self.parse("read-todo-x"))

    def test_send_button_command(self):
        self.assertEqual(self.parse("send-button-my-floor"), {"sendButton": {"id": "my-floor", "analyst": False}})
        self.assertEqual(self.parse("send-button-herdr-analyst"), {"sendButton": {"id": "herdr", "analyst": True}})

    def test_send_buttons_have_commands(self):
        self.assertEqual(self.parse("answer-send"), {"answerSend": True})
        self.assertEqual(self.parse("answer-outdated"), {"answerOutdated": True})
        self.assertEqual(self.parse("inbox-send"), {"inboxSend": ""})
        self.assertEqual(self.parse("inbox-send hi  there"), {"inboxSend": "hi  there"})
        self.assertEqual(self.parse("send-now-1"), {"release": 1})
        self.assertEqual(self.parse("week-full-demo"), {"weekFullDemo": True})
        self.assertEqual(self.parse("cancel-held-1"), {"cancelHeld": 1})
        self.assertEqual(self.parse("follow-held-2"), {"followHeld": 2})
        self.assertEqual(self.parse("undo-cancel"), {"undoCancel": True})
        self.assertEqual(self.parse("answer-open-2"), {"answerOpen": 2})
        self.assertEqual(self.parse("add-floor"), {"addFloor": "open"})
        self.assertEqual(self.parse("add-name My floor"), {"addField": "name", "text": "My floor"})
        self.assertEqual(self.parse("add-path /x/y"), {"addField": "path", "text": "/x/y"})
        self.assertEqual(self.parse("add-tick"), {"addFloor": "tick"})
        self.assertEqual(self.parse("add-press"), {"addFloor": "add"})
        self.assertEqual(self.parse("later-floor"), {"later": "floor"})
        self.assertEqual(self.parse("later-answer"), {"later": "answer"})
        self.assertEqual(self.parse("reader-seen"), {"readerSeen": True})
        self.assertEqual(self.parse("reply-send"), {"followSend": ""})
        self.assertEqual(self.parse("reply-send Blue please"), {"followSend": "Blue please"})

    def test_open_a_message(self):
        self.assertEqual(self.parse("open-message-2"), {"openMessage": 2})
        self.assertEqual(self.parse("escalate-ask-1"), {"escalate": {"kind": "ask", "n": 1}})
        self.assertEqual(self.parse("escalate-message-3"), {"escalate": {"kind": "message", "n": 3}})
        self.assertEqual(self.parse("close-message-2"), {"closeMessage": 2})
        self.assertEqual(self.parse("reader-end"), {"readerEnd": True})
        self.assertEqual(self.parse("reader-back"), {"readerBack": True})
        self.assertEqual(self.parse("reader-escalate"), {"readerEscalate": True})

    def test_marking_reads_a_replied_message_and_keeps_an_unanswered_one(self):
        script = SOURCE.read_text().replace("export ", "") + """
const sent = [{ id: "a", reply: "ok" }, { id: "b", reply: "" }];
console.log(JSON.stringify([afterOpening(sent, sent[0]), afterOpening(sent, sent[1])]));"""
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [[{"id": "b", "reply": ""}], [{"id": "a", "reply": "ok"}, {"id": "b", "reply": ""}]])

    def test_the_reply_badge_counts_only_listed_messages(self):
        panel = (SOURCE.parent / "main.js").read_text()
        method = panel[panel.index("  unread(id) {"):]
        method = method[:method.index("\n  }\n") + 4]
        method = method.replace("this.order?.sent ?? []", "this.order.sent")  # the node here may be too old for ?. and ??
        sent = [{"floor": "a", "reply": "x: long news", "listed": True}, {"floor": "a", "reply": "x: done", "listed": False},
                {"floor": "a", "reply": "x: old"}, {"floor": "a", "reply": ""}, {"floor": "b", "reply": "x: y", "listed": True}]
        script = f"const f = {{ order: {{ sent: {json.dumps(sent)} }}, {method} }};\nconsole.log(f.unread('a'));"
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), "2")

    def test_a_failed_reply_leaves_the_message_listed_until_a_send_succeeds(self):
        panel = (SOURCE.parent / "main.js").read_text()
        read = panel[panel.index("  read(m, cx) {"):panel.index("  markSeen(m)")]
        self.assertNotIn("afterOpening", read)
        send = panel[panel.index("  sendFollow(cx) {"):]
        send = send[:send.index("\n  }\n")]
        self.assertLess(send.index("throw new Error"), send.index("this.markSeen(m)"))

    def test_a_bubble(self):
        self.assertEqual(self.parse("bubble-lamp-dev"), {"screen": "bubble", "id": "lamp-dev"})

    def test_follow_commands(self):
        self.assertEqual(self.parse("follow-type hi there"), {"followType": "hi there"})
        self.assertEqual(self.parse("follow-type"), {"usage": "follow-type"})
        self.assertEqual(self.parse("follow-state"), {"followState": True})

    def test_chat_scroll_commands(self):
        self.assertEqual(self.parse("chat-fit"), {"chatFit": True})
        self.assertEqual(self.parse("chat-type a\nlong  line"), {"chatType": "a\nlong  line"})
        self.assertEqual(self.parse("chat-below"), {"chatBelow": True})
        self.assertEqual(self.parse("chat-add"), {"chatAdd": True})
        # the literal lines in docs/using.md: the command and its value are ONE quoted word
        self.assertEqual(self.parse("chat-type hello world"), {"chatType": "hello world"})
        self.assertEqual(self.parse("chat-type"), {"usage": "chat-type"})
        self.assertEqual(self.parse("note-fail Send failed"), {"note": "fail", "text": "Send failed"})
        self.assertEqual(self.parse("note-close"), {"note": "close"})
        self.assertEqual(self.parse("chat-height"), {"usage": "chat-height"})
        self.assertEqual(self.parse("chat-height min"), {"chatHeight": "min"})
        self.assertEqual(self.parse("chat-height 420"), {"chatHeight": "420"})
        self.assertEqual(self.parse("chat-height off"), {"chatHeight": "off"})
        self.assertEqual(self.parse("chat-up"), {"chatScroll": "up"})
        self.assertEqual(self.parse("messages-fold"), {"messagesFold": True})
        self.assertEqual(self.parse("ages-sample"), {"agesSample": True})
        self.assertEqual(self.parse("messages-read-2"), {"messagesRead": 2})
        self.assertEqual(self.parse("usage"), {"usage": "open"})
        self.assertEqual(self.parse("usage-back"), {"usage": "back"})
        self.assertIsNone(self.parse("floor-fold"))
        self.assertEqual(self.parse("chat-new"), {"chatScroll": "new"})
        self.assertEqual(self.parse("chat-earlier"), {"chatEarlier": True})
        self.assertEqual(self.parse("button-state-send"), {"buttonState": "send"})
        self.assertEqual(self.parse("button-state-todo-done-2"), {"buttonState": "todo-done-2"})
        self.assertEqual(self.parse("test-slow-35000"), {"testButton": {"id": "test-slow", "ms": 35000}})
        self.assertEqual(self.parse("test-fail"), {"testButton": {"id": "test-fail", "fail": True}})
        self.assertEqual(self.parse("chat-all"), {"chatScroll": "all"})
        self.assertEqual(self.parse("chat-tools"), {"chatTools": "all"})
        self.assertEqual(self.parse("chat-run-2"), {"chatTools": 2})
        self.assertEqual(self.parse("chat-call-0"), {"chatCall": 0})
        self.assertEqual(self.parse("chat-more-1"), {"chatMore": 1})
        self.assertEqual(self.parse("chat-runs-more"), {"chatRunsMore": True})
        self.assertEqual(self.parse("chat-link-2"), {"chatLink": 2})
        self.assertEqual(self.parse("chat-copy-3"), {"chatCopy": 3})
        self.assertEqual(self.parse("notes"), {"notes": "open"})
        self.assertEqual(self.parse("notes-floor-lamp"), {"notes": "floor", "floor": "lamp"})
        self.assertEqual(self.parse("notes-back"), {"notes": "back"})
        self.assertEqual(self.parse("copy-command-2"), {"copyCommand": 2})
        self.assertEqual(self.parse("tickets-more-Backlog"), {"tickets": "more", "id": "Backlog"})
        self.assertEqual(self.parse("backlog"), {"tickets": "backlog"})
        self.assertEqual(self.parse("backlog-herdr"), {"tickets": "backlog"})
        self.assertEqual(self.parse("tickets-down-FA-3"), {"tickets": "down", "id": "FA-3"})
        self.assertEqual(self.parse("tickets-up-FA-3"), {"tickets": "up", "id": "FA-3"})
        self.assertEqual(self.parse("tickets-park-FA-3"), {"tickets": "park", "id": "FA-3"})
        self.assertEqual(self.parse("tickets-comment-FA-3"), {"tickets": "comment", "id": "FA-3"})
        self.assertEqual(self.parse("tickets-floor-all"), {"tickets": "floor", "id": "all"})
        self.assertEqual(self.parse("tickets-view-docs"), {"tickets": "view", "id": "docs"})
        self.assertEqual(self.parse("tickets-doc-2"), {"tickets": "doc", "id": "2"})

    def test_top(self):
        self.assertEqual(self.parse("top"), {"top": True})

    def test_stack_buttons(self):
        self.assertEqual(self.parse("stack-prev"), {"stack": -1})
        self.assertEqual(self.parse("stack-next"), {"stack": 1})

    def test_close_and_nonsense(self):
        self.assertEqual(self.parse("close"), {"close": True})
        self.assertIsNone(self.parse("chat-send"))
        self.assertIsNone(self.parse("rm -rf"))


class Stack(unittest.TestCase):
    def js(self, body):
        pre, _, expr = body.rpartition(";")
        script = SOURCE.read_text().replace("export ", "") + f"\n{pre};console.log(JSON.stringify({expr or body}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    MAKE = 'const s = stackOf(["a","b","c"]); '

    def test_opens_on_the_first_in_order_with_its_position(self):
        out = self.js(self.MAKE + 'const v = stackView(s, ["a","b","c"]); [v.items.map((i) => i.key), v.n, v.items.length]')
        self.assertEqual(out, [["a", "b", "c"], 0, 3])

    def test_next_and_previous_stop_at_the_ends(self):
        out = self.js(self.MAKE + 'const l = ["a","b","c"]; [stackMove(s, l, -1), stackMove(s, l, 1), stackMove(s, l, 1), stackMove(s, l, 1), stackMove(s, l, -1)]')
        self.assertEqual(out, [None, "b", "c", None, "b"])

    def test_answering_opens_the_next_and_the_last_closes(self):
        out = self.js(self.MAKE + 'const l = ["a","b","c"]; [stackAnswered(s, l, "a"), stackAnswered(s, l, "b"), stackAnswered(s, l, "c")]')
        self.assertEqual(out, ["b", "c", None])

    def test_dismissing_one_that_is_no_longer_live_still_opens_the_next(self):
        # Dismiss hides the card at once, so the key is already out of the live list when the stack steps on
        out = self.js(self.MAKE + 'const l = ["b","c"]; [stackAnswered(s, l, "a"), stackView(s, l).items.map((i) => i.key)]')
        self.assertEqual(out, ["b", ["a", "b", "c"]])

    def test_answered_stays_for_previous_and_counts(self):
        out = self.js(self.MAKE + 'const l = ["b","c"]; stackAnswered(s, ["a","b","c"], "a"); const v = stackView(s, l); [v.items.map((i) => [i.key, !!i.done]), v.n, stackMove(s, l, -1)]')
        self.assertEqual(out, [[["a", True], ["b", False], ["c", False]], 1, "a"])

    def test_a_question_answered_elsewhere_drops_out_and_the_position_holds(self):
        out = self.js(self.MAKE + 'stackMove(s, ["a","b","c"], 1); const v = stackView(s, ["a","c"]); [v.items.map((i) => i.key), v.n, v.items.length]')
        self.assertEqual(out, [["a", "c"], 1, 2])

    def test_dropping_out_before_the_one_on_show_keeps_it_on_show(self):
        out = self.js(self.MAKE + 'stackMove(s, ["a","b","c"], 1); stackMove(s, ["a","b","c"], 1); const v = stackView(s, ["b","c"]); [v.items[v.n].key, v.n]')
        self.assertEqual(out, ["c", 1])


class Newspaper(unittest.TestCase):
    def js(self, body):
        pre, _, expr = body.rpartition(";")
        script = SOURCE.read_text().replace("export ", "") + f"\n{pre};console.log(JSON.stringify({expr or body}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_an_edition_marked_read_stays_read_when_a_slower_refresh_lands(self):
        # a refresh that read the file before the press carries read:false; the press must win until the file agrees
        out = self.js('const ed = [{id: "a", read: false}, {id: "b", read: false}, {id: "c", read: true}]; const ids = new Set(["a"]); const r = withRead(ed, ids); [r.map((e) => e.read), [...ids], withRead([{id: "a", read: true}], ids).length, [...ids]]')
        self.assertEqual(out[0], [True, False, True])
        self.assertEqual(out[1], ["a"])
        self.assertEqual(out[3], [])  # the file now says read: the press is no longer remembered

    def test_no_two_methods_of_the_panel_share_a_name(self):
        # a second markRead silently replaced the gazette one, so Mark as read did nothing
        import collections, re
        names = re.findall(r"^  (?:async )?([A-Za-z_]\w*)\(.*\) \{$", (SOURCE.parent / "main.js").read_text(), re.M)
        self.assertEqual([n for n, c in collections.Counter(names).items() if c > 1], [])

    def test_the_read_button_keeps_the_press_and_checks_the_result(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.readIds.add(e.id)", main)
        self.assertIn("withRead(editions, this.readIds)", main)
        self.assertIn("out.code !== 0", (SOURCE.parent / "status.js").read_text())

    def test_its_commands(self):
        self.assertEqual(self.js('parseCommand("gazette")'), {"gazette": "open"})
        self.assertEqual(self.js('parseCommand("breakroom")'), {"breakroom": "open"})
        self.assertEqual(self.js('parseCommand("rail-breakroom")'), {"railBreakroom": True})
        self.assertEqual(self.js('parseCommand("hover-store-room-door")'), {"hoverDoor": "door-store"})
        self.assertEqual(self.js('parseCommand("hover-break-room-door")'), {"hoverDoor": "door-break"})
        self.assertEqual(self.js('parseCommand("rail")'), {"rail": True})
        self.assertIn("if (cmd.rail) { this.slim = !this.slim;", (SOURCE.parent / "main.js").read_text())
        self.assertEqual(self.js('parseCommand("breakroom-unstar-2")'), {"breakroom": "unstar", "n": 2})
        self.assertEqual(self.js('parseCommand("breakroom-show-2")'), {"breakroom": "show", "n": 2})
        self.assertEqual(self.js('parseCommand("breakroom-back")'), {"breakroom": "back"})
        self.assertEqual(self.js('parseCommand("breakroom-fit")'), {"breakroom": "fit"})
        self.assertEqual(self.js('parseCommand("breakroom-demo-pins")'), {"breakroom": "demo-pins", "n": 55})
        self.assertEqual(self.js('parseCommand("breakroom-demo-pins-60")'), {"breakroom": "demo-pins", "n": 60})
        self.assertEqual(self.js('parseCommand("storeroom-demo-long")'), {"storeroom": "demo-long", "n": 300})
        self.assertEqual(self.js('parseCommand("small-window")'), {"smallWindow": "on"})
        self.assertEqual(self.js('parseCommand("small-window-off")'), {"smallWindow": "off"})
        self.assertEqual(self.js('parseCommand("breakroom-label-resting")'), {"breakroom": "label", "name": "resting"})  # UX-159
        self.assertEqual(self.js('parseCommand("breakroom-scroll-end")'), {"breakroom": "scroll-end"})  # UX-164
        self.assertEqual(self.js('parseCommand("breakroom-scroll-to-10")'), {"breakroom": "scroll-end", "item": 10})
        self.assertEqual(self.js('parseCommand("storeroom-scroll-end")'), {"storeroom": "scroll-end"})
        self.assertEqual(self.js('parseCommand("breakroom-resting")'), {"breakroom": "resting"})
        self.assertIn("Resting (", (SOURCE.parent / "main.js").read_text())
        self.assertEqual(self.js('parseCommand("rail-storeroom")'), {"storeroom": "open"})
        self.assertEqual(self.js('parseCommand("press-store-room-door")'), {"storeroom": "open"})
        self.assertEqual(self.js('parseCommand("storeroom-show-1")'), {"storeroom": "show", "n": 1})
        self.assertEqual(self.js('parseCommand("storeroom-back")'), {"storeroom": "back"})
        self.assertEqual(self.js('parseCommand("storeroom-start")'), {"storeroom": "start"})  # UX-158
        for c in ("stop", "terminal", "state"):  # UX-185
            self.assertEqual(self.js(f'parseCommand("storeroom-{c}")'), {"storeroom": c})
        self.assertEqual(self.js('parseCommand("storeroom-new-home-lights")'), {"storeroom": "new", "name": "home lights"})
        self.assertEqual(self.js('parseCommand("storeroom-new")'), {"storeroom": "new", "name": ""})
        self.assertEqual(self.js('parseCommand("storeroom-count")'), {"storeroom": "count"})
        self.assertEqual(self.js('parseCommand("star-report-3")'), {"breakroom": "pin", "kind": "report", "n": 3})
        self.assertEqual(self.js('parseCommand("settings")'), {"settings": "open"})
        self.assertEqual(self.js('parseCommand("settings-set floor.lamp.pace fast")'), {"settings": "set", "key": "floor.lamp.pace", "value": "fast"})
        self.assertIsNone(self.js('parseCommand("settings-set x")'))
        self.assertEqual(self.js('parseCommand("press-gazette")'), {"gazette": "open"})  # UX-083
        self.assertEqual(self.js('parseCommand("gazette-unread")'), {"gazetteUnread": True})
        self.assertEqual(self.js('parseCommand("gazette-minimise")'), {"gazette": "minimise"})
        self.assertEqual(self.js('parseCommand("gazette-read")'), {"gazette": "read"})
        self.assertEqual(self.js('parseCommand("gazette-earlier")'), {"gazette": "earlier"})
        self.assertEqual(self.js('parseCommand("gazette-later")'), {"gazette": "later"})
        self.assertIsNone(self.js('parseCommand("gazette-x")'))

    def test_a_long_pin_opened_is_shown_whole(self):
        long = "x" * 3000
        out = self.js(f'breakFit(1, {json.dumps(long)}, shownOf({json.dumps(long)}))')
        self.assertEqual(out, "open: 1 length: 3000 shown: 3000 whole: yes reply: no")
        self.assertIn("whole: no", self.js('breakFit(1, "abcd", 2)'))

    def test_a_starred_answer_keeps_and_shows_its_reply(self):
        pin = json.dumps({"text": "Ship it?", "reply": "manager: Yes, Friday."})
        self.assertIn("reply: yes", self.js(f'breakFit(1, "Ship it?", "Ship it?", pinReply({pin}))'))
        body = self.js(f'pinBody({pin})')
        self.assertIn("Ship it?", body)
        self.assertIn("**Reply**\n\nYes, Friday.", body)
        self.assertEqual(self.js('pinBody({"text": "old pin"})'), "old pin")
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("m.text, m.reply)", main)

    def test_the_break_room_links_are_given_full_paths_and_a_null_path_is_guarded(self):
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.linkTo(`break-link-${i + 2}`, `${this.root}/${l.path}`)", main)
        self.assertIn("return path ? fileLink(", main)
        self.assertIsNone(self.js('resolveFile("docs/using.md", "/r")'))  # why a relative path must not reach fileLink

    def test_the_newest_unread_edition_opens_once(self):
        eds = 'const e = [{ id: "b", read: false }, { id: "a", read: false }];'
        self.assertEqual(self.js(eds + 'nextEdition(e, new Set())')["id"], "b")
        self.assertEqual(self.js(eds + 'nextEdition(e, new Set(["b"]))')["id"], "a")  # b was minimised: the older one opens
        self.assertIsNone(self.js('nextEdition([{ id: "a", read: true }], new Set())'))

    def test_the_fold_counts_older_unread_editions(self):
        eds = 'const e = [{ id: "c", read: false }, { id: "b", read: true }, { id: "a", read: false }];'
        self.assertEqual(self.js(eds + "foldOf(e)"), {"edition": {"id": "c", "read": False}, "older": 1})
        self.assertIsNone(self.js('foldOf([{ id: "a", read: true }])'))

    def test_the_page_columns_and_the_small_paper(self):
        pg = '{"needs": [{"floor": "a", "text": "Q?"}], "floors": [{"floor": "a", "shipped": ["A-1 x"], "doing": ["A-2 y"], "blocked": ""}, {"floor": "b", "shipped": [], "doing": [], "blocked": "CI red"}], "coming": {"a": ["A-3 z", "A-4 w", "A-5 v", "A-6 u"]}}'
        cols = self.js(f"pageColumns({pg})")
        self.assertEqual(cols["waiting"], [{"floor": "a", "text": "Q?"}])
        self.assertEqual([c["text"] for c in cols["coming"]], ["A-3 z", "A-4 w", "A-5 v"])  # 3 at most
        self.assertEqual(cols["doing"][1], {"floor": "b", "text": "Blocked: CI red"})
        one = '{"needs": [], "floors": [{"floor": "a", "shipped": ["A-1 x"], "doing": [], "blocked": ""}], "coming": {}}'
        self.assertEqual(self.js(f"pageColumns({one})")["shipped"], [{"floor": "", "text": "A-1 x"}])  # one floor: not named
        self.assertEqual(self.js(f"paperSummary({{page: {pg}}})"), {"waiting": 1, "lines": ["a: shipped 1", "b: blocked 1"]})
        self.assertEqual(self.js('paperSummary({waiting: 2})'), {"waiting": 2, "lines": []})

    def test_the_edition_line(self):
        e = '{ number: 2, day: "2026-12-10", at: "16:00", since: "2026-12-10 06:00" }'
        self.assertEqual(self.js(f'editionLine({e}, "2026-12-10")'), "Edition 2 of today · covers 06:00 to 16:00")
        self.assertEqual(self.js('dayName("2026-12-10")'), "Thursday 10 December")
        self.assertEqual(self.js(f'editionLine({e}, "2026-12-11")'), "Edition 2 of Thursday 10 December · covers 06:00 to 16:00")


class ChatPlace(unittest.TestCase):
    def test_the_panel_uses_only_what_its_runtime_has(self):
        # UX-113 froze the chat pane: the mod runtime has no setTimeout, and a ScrollHandle has only scroll_to_item, offset,
        # content_size, viewport_size and release (no top_item, no set_offset: a call is a silent no-op or a throw)
        main = (SOURCE.parent / "main.js").read_text()
        for name in ("setTimeout", "top_item", "set_offset"):
            self.assertNotIn(name, main)

    def test_chat_shows_sender_and_time(self):
        # UX-019: an entry's `from` replaces "You", and its `at` is shown as a time
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("function chatTime(at", main)
        self.assertIn("e.from ?", main)
        self.assertIn("chatTime(e.at)", main)

    def test_chat_add_draws_with_a_kind_the_chat_view_knows(self):
        # `said[e.kind][1]` crashed the render when chat-add added a kind the chat view has no look for
        import re
        main = (SOURCE.parent / "main.js").read_text()
        looks = set(re.findall(r"(\w+): \[(?:\"You\"|roleName\(c\.role\)|\"\"), C\.", main))
        self.assertTrue({"said", "wrote", "tool"} <= looks, looks)
        added = re.search(r"entries: \[\.\.\.c0\.entries, \{ kind: \"(\w+)\"", main).group(1)
        self.assertIn(added, looks)

    def place(self, **kw):
        a = {"atEnd": False, "top": 0, "offset": 0, "rows": 5, "added": 0} | kw
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(chatPlace({json.dumps(a)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_at_the_end_stays_at_the_end(self):
        self.assertEqual(self.place(atEnd=True, top=3, rows=8), {"at": "end"})

    def test_scrolled_up_keeps_top_row_and_offset(self):
        self.assertEqual(self.place(top=2, offset=14, rows=9), {"at": "hold", "row": 2, "offset": 14})

    def test_rows_put_in_front_move_the_top_row_with_them(self):
        self.assertEqual(self.place(top=2, offset=14, rows=205, added=200), {"at": "hold", "row": 202, "offset": 14})

    def test_an_empty_list_has_nowhere_to_be(self):
        self.assertEqual(self.place(rows=0, atEnd=True), {"at": "none"})
        self.assertEqual(self.place(rows=0), {"at": "none"})

    def test_a_top_row_past_the_list_is_clamped(self):
        self.assertEqual(self.place(top=9, offset=3, rows=4), {"at": "hold", "row": 3, "offset": 3})


class ChatFollow(unittest.TestCase):
    def follow(self, **kw):
        a = {"first": False, "atBottom": False, "grew": False, "newBelow": False} | kw
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(chatFollow({json.dumps(a)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_opening_goes_to_the_newest(self):
        self.assertEqual(self.follow(first=True), {"jump": True, "newBelow": False})

    def test_first_open_jumps_whatever_the_view_and_clears_the_button(self):
        self.assertEqual(self.follow(first=True, grew=True, newBelow=True), {"jump": True, "newBelow": False})
        self.assertEqual(self.follow(first=True, atBottom=False), {"jump": True, "newBelow": False})

    def test_every_panel_script_parses(self):
        ver = subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip().lstrip("v").split(".")
        if int(ver[0] or 0) < 14:
            self.skipTest("node before 14 cannot read the panel's `?.`")
        for js_file in sorted(SOURCE.parent.glob("*.js")):
            copy = Path(tempfile.mkdtemp()) / js_file.name
            text = re.sub(r"^import [^\n]*\n", "", js_file.read_text(), flags=re.M).replace("export default ", "").replace("export ", "")
            copy.write_text(text)
            r = subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{js_file.name}: {r.stderr}")

    def test_the_jump_is_retried_until_the_view_is_at_the_end(self):
        src = (SOURCE.parent / "main.js").read_text()
        self.assertIn("JUMP_TRIES", src)
        self.assertIn("this.chatTries > 0 && this.chatAtBottom()", src)

    def test_at_the_bottom_a_new_message_stays_in_view(self):
        self.assertEqual(self.follow(atBottom=True, grew=True), {"jump": True, "newBelow": False})

    def test_scrolled_up_the_view_stays_and_the_button_shows(self):
        self.assertEqual(self.follow(grew=True), {"jump": False, "newBelow": True})
        self.assertEqual(self.follow(), {"jump": False, "newBelow": False})
        self.assertEqual(self.follow(newBelow=True), {"jump": False, "newBelow": True})


class ChatText(unittest.TestCase):
    def md(self, text, paths=()):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(chatMarkdown({js(text)}, {json.dumps(list(paths))})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_marks_show_as_written_and_a_line_break_stays_one(self):
        self.assertEqual(self.md("a *b* `c`\n- d\n1. e"), "a \\*b\\* \\`c\\`  \n\\- d  \n1\\. e")

    def test_an_existing_file_is_a_link_to_its_full_path(self):
        out = self.md("see docs/a_b.md, and docs/a_b.md.old", [{"text": "docs/a_b.md", "path": "/w/docs/a_b.md"}])
        self.assertEqual(out, "see [docs/a\\_b.md](/w/docs/a_b.md), and docs/a\\_b.md.old")

    def test_newspaper_lines_lose_list_markers_and_are_cut(self):
        script = SOURCE.read_text().replace("export ", "") + """
const raw = "- milkvend: 0 working, 6 idle. Idle: manual pace - budget-tracker: 0 working";
console.log(JSON.stringify([tidy(raw, 200), tidy(raw, 20), tidy("a\\n- b\\n* c", 50), tidy(undefined, 5)]));"""
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out[0], "milkvend: 0 working, 6 idle. Idle: manual pace - budget-tracker: 0 working")
        self.assertEqual(len(out[1]), 20)
        self.assertTrue(out[1].endswith("…"))
        self.assertEqual(out[2:], ["a b c", ""])

    def test_newspaper_columns_are_equal_width(self):
        main = (SOURCE.parent / "main.js").read_text()
        cols = main[main.index('id("gazette-columns")'):]
        self.assertIn(".child(col(lead, 0))", cols)
        self.assertNotIn("this.size.width * 0.3", cols)

    def test_long_results_fold(self):
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(foldLines('a\\nb\\nc\\nd', 2)));"
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, {"shown": "a\nb", "more": 2})

    def test_fold_and_cap_do_not_split_long_results(self):
        script = SOURCE.read_text().replace("export ", "") + """
const big = Array.from({length: 100000}, (_, i) => "l" + i).join("\\n");
const t = Date.now();
const f = foldLines(big, 3), c = capLines(big, 200);
console.log(JSON.stringify({f, lines: c.split("\\n").length, tail: c.split("\\n").pop(), same: capLines("a\\nb", 5), ms: Date.now() - t}));"""
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["f"], {"shown": "l0\nl1\nl2", "more": 99997})
        self.assertEqual(out["lines"], 201)
        self.assertEqual(out["tail"], "… 99800 more lines: see the terminal")
        self.assertEqual(out["same"], "a\nb")

    def test_chat_row_work_stays_small_for_huge_calls(self):
        # a few hundred calls with megabyte texts, as the longest chat has: every row the chat would draw, measured
        script = SOURCE.read_text().replace("export ", "") + """
const big = "x ".repeat(1500000);
const entries = [];
for (let r = 0; r < 40; r++) { entries.push({kind: "said", text: "hi"}); for (let k = 0; k < 10; k++) entries.push({kind: "tool", text: "Bash " + big, output: big}); }
const t = Date.now();
const items = toolRuns(entries);
const out = {};
for (const opened of [5, 10]) {
  const { plan, hidden } = planRuns(items, { all: true, pressed: new Set(), start: 0, opened, perRun: 30, unlimited: new Set(), maxRows: 150 });
  let rows = 0, chars = 0;
  plan.forEach((p, n) => { if (p && p.open) for (const i of p.idx) { rows++; chars += callLine(entries[i].text, 160).length; } });
  out[opened] = { rows, hidden, openRuns: plan.filter((p) => p && p.open).length, chars };
}
out.one = callLine("a\\n\\n  b " + big, 10);
out.ms = Date.now() - t;
console.log(JSON.stringify(out));"""
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["5"], {"rows": 50, "hidden": 35, "openRuns": 5, "chars": out["5"]["chars"]})
        self.assertLessEqual(out["5"]["chars"], 50 * 161)
        self.assertEqual(out["10"]["rows"], 100)
        self.assertEqual(out["one"], "a b x x x …")
        self.assertLess(out["ms"], 1000)

    def test_row_cap_and_pressed_runs(self):
        script = SOURCE.read_text().replace("export ", "") + """
const e = []; for (let r = 0; r < 20; r++) { e.push({kind: "said"}); for (let k = 0; k < 30; k++) e.push({kind: "tool", text: "Read f"}); }
const items = toolRuns(e);
const a = planRuns(items, { all: true, pressed: new Set(), start: 0, opened: 20, perRun: 30, unlimited: new Set(), maxRows: 150 });
const b = planRuns(items, { all: false, pressed: new Set([1]), start: 0, opened: 5, perRun: 30, unlimited: new Set(), maxRows: 150 });
console.log(JSON.stringify({ rows: a.plan.reduce((n, p) => n + (p ? p.idx.length : 0), 0), pressed: b.plan.map((p) => p && p.open).filter(Boolean).length, hidden: b.hidden }));"""
        out = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, {"rows": 150, "pressed": 1, "hidden": 0})

    def runs(self, entries):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(toolRuns({json.dumps(entries)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_consecutive_tools_make_one_run(self):
        t = lambda n, failed=False: {"kind": "tool", "text": f"{n} x", "failed": failed}
        out = self.runs([{"kind": "said", "text": "a"}, t("Bash"), t("Read", True), t("Edit"), t("Grep"), {"kind": "wrote", "text": "b"}, t("Bash")])
        self.assertEqual([x["run"] for x in out], [False, True, False, True])
        self.assertEqual(out[1]["idx"], [1, 2, 3, 4])
        self.assertEqual(out[1]["failed"], 1)
        self.assertEqual(out[1]["names"], "Bash, Read, Edit, +1")
        self.assertEqual(out[1]["title"], "ran 4 commands, 1 failed")
        self.assertEqual(out[3]["title"], "ran 1 command")

    def test_a_session_divider_ends_a_run(self):
        t = {"kind": "tool", "text": "Bash x"}
        out = self.runs([t, {"kind": "session"}, t])
        self.assertEqual([x["run"] for x in out], [True, False, True])


class CardNumbers(unittest.TestCase):
    def test_number_counts_held_cards_but_cannot_press_them(self):
        script = SOURCE.read_text().replace("export ", "") + """
const cards = [{id: "a"}, {id: "b"}, {id: "c"}], isA = (r) => r.id === "a";
console.log(JSON.stringify([nth(cards, 1, isA), (nth(cards, 2, isA) || {}).id, (nth(cards, 3, isA) || {}).id, nth(cards, 4, isA)]));"""
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [None, "b", "c", None])


class UndoWindow(unittest.TestCase):
    def run_js(self, body):
        script = SOURCE.read_text().replace("export ", "") + f"\nconst p = new Pending(10000), applied = [];\n{body}\nconsole.log(JSON.stringify(applied));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_applied_once_after_the_window(self):
        body = 'p.hold("dismiss q1", {id: "q1"}, 1000); for (const t of [5000, 10999, 11000, 11001, 30000]) applied.push(...p.expired(t).map((x) => x.id));'
        self.assertEqual(self.run_js(body), ["q1"])

    def test_nothing_before_the_window_ends(self):
        self.assertEqual(self.run_js('p.hold("done t1", {id: "t1"}, 0); applied.push(...p.expired(9999).map((x) => x.id));'), [])

    def test_undo_before_it_applies_nothing(self):
        body = 'p.hold("done t1", {id: "t1"}, 0); applied.push(p.undo("done t1")); applied.push(...p.expired(60000).map((x) => x.id));'
        self.assertEqual(self.run_js(body), [True])

    def test_each_has_its_own_window(self):
        body = 'p.hold("done a", {id: "a"}, 0); p.hold("done b", {id: "b"}, 5000); applied.push(...p.expired(10000).map((x) => x.id)); applied.push(...p.expired(15000).map((x) => x.id));'
        self.assertEqual(self.run_js(body), ["a", "b"])


class Sign(unittest.TestCase):
    def sign(self, counts):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(signText({json.dumps(counts)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_for_you_comes_first(self):
        self.assertEqual(self.sign({"asks": 2, "blocked": 1}), "2 for you · 1 blocked")

    def test_only_blocked(self):
        self.assertEqual(self.sign({"blocked": 1}), "1 blocked")

    def test_a_machine_floor_that_is_not_ready_says_why_instead_of_empty(self):
        self.assertEqual(self.sign({"why": "alpha: glab not installed on node1"}), "alpha: glab not installed on node1")
        self.assertEqual(self.sign({"why": "x", "working": 1}), "1 working")

    def test_order_and_zero_counts_hidden(self):
        self.assertEqual(self.sign({"asks": 1, "blocked": 2, "ci": True, "working": 3}), "1 for you · 2 blocked · CI failing · 3 working")
        self.assertEqual(self.sign({"working": 2}), "2 working")

    def test_idle_and_empty(self):
        self.assertEqual(self.sign({"staffed": True}), "idle")
    def test_a_parked_floor_says_parked_and_the_panel_reads_the_mark(self):  # FA-175
        self.assertEqual(self.sign({"staffed": True, "parked": True}), "parked")
        self.assertEqual(self.sign({"staffed": True, "parked": True, "working": 1}), "1 working")
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("parked: !!this.parkedOf(f)", main)  # the building view's pane label
        self.assertIn("Wakes when ${this.parkedOf(f).wakes}", main)  # the card says why and what wakes it
        self.assertEqual(json.loads(subprocess.run(["node", "-"], input=SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify(parseCommand('park-demo')));",
                                                   capture_output=True, text=True, check=True).stdout), {"parkDemo": True})
        self.assertIn("parked.json", (SOURCE.parent / "status.js").read_text())
        self.assertEqual(self.sign({}), "empty")


class DraftBadge(unittest.TestCase):
    def run_js(self, expr):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify({expr}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_button_reads_the_count_only_when_drafts_wait(self):
        self.assertEqual(self.run_js("[draftsButton(0), draftsButton(3)]"), ["Drafts", "Drafts (3)"])

    def test_labels_line_and_clipboard(self):
        self.assertEqual(self.run_js("[labelsLine(0), labelsLine(3), labelsLine(undefined), draftCounts({lamp: 2})]"), ["labels today: 0", "labels today: 3", "labels today: 0", "lamp: 2"])

    def test_findings_line(self):  # FA-174
        self.assertEqual(self.run_js("[findingsLine(0), findingsLine(2), findingsLine(undefined)]"), ["Convention Findings: 0", "Convention Findings: 2", "Convention Findings: 0"])

    def test_clipboard_lists_each_floor(self):
        self.assertEqual(self.run_js("draftCounts({lamp: 2, shop: 0, bakery: 1})"), "lamp: 2\nbakery: 1")
        self.assertEqual(self.run_js("draftCounts({})"), "none")


class ResolveFile(unittest.TestCase):
    def resolve(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(resolveFile({js(text)}, '/r')));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_a_full_path_in_the_repository_is_a_link(self):
        self.assertEqual(self.resolve("see /r/docs/a.md now"), "/r/docs/a.md")
        self.assertEqual(self.resolve("/r/factory/x/y.png"), "/r/factory/x/y.png")

    def test_a_relative_path_is_plain_text_never_a_link(self):
        self.assertIsNone(self.resolve("see docs/operations.md"))

    def test_a_path_outside_the_repository_or_with_dots_is_plain_text(self):
        self.assertIsNone(self.resolve("/other/docs/a.md"))
        self.assertIsNone(self.resolve("/r/docs/../x.md"))


if __name__ == "__main__":
    unittest.main()


class ReloadPopup(unittest.TestCase):
    def run_js(self, body):
        script = SOURCE.read_text().replace("export ", "") + f"\nconst out = [];\n{body}\nconsole.log(JSON.stringify(out));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_age_labels_and_amber_after_a_day(self):
        body = 'for (const s of [300, 3 * 3600, 2 * 86400, 86400, 86401]) out.push([ageOf(1000000 - s, 1000000), stale(1000000 - s, 1000000)]); out.push(ageOf(0), stale(0));'
        self.assertEqual(self.run_js(body), [["5m", False], ["3h", False], ["2d", True], ["1d", False], ["1d", True], "", False])

    def test_empty_boxes_still_count_down_never_reload_at_once(self):
        body = 'const r = new ReloadAsk(); out.push(r.request(0, false), r.tick(29999), r.tick(30000));'
        self.assertEqual(self.run_js(body), ["counting", None, "go"])

    def test_typed_text_starts_a_30_second_countdown(self):
        body = 'const r = new ReloadAsk(); out.push(r.request(1000, true), r.left(1000), r.left(20500), r.tick(30999), r.tick(31000));'
        self.assertEqual(self.run_js(body), ["counting", 30, 11, None, "go"])

    def test_not_now_cancels_and_the_ask_waits_ten_minutes_at_most_three_times(self):
        body = '''const r = new ReloadAsk();
        for (let i = 0; i < 3; i++) { const t = i * 700000; out.push(r.request(t, true)); r.notNow(t + 1); out.push(r.request(t + 2, true)); }
        out.push(r.request(5000000, true));'''
        self.assertEqual(self.run_js(body), ["counting", "later", "counting", "later", "counting", "never", "never"])

    def test_the_reload_button_forgets_refusals(self):
        body = 'const r = new ReloadAsk(); r.request(0, true); r.notNow(1); r.pressed(); out.push(r.request(2, true));'
        self.assertEqual(self.run_js(body), ["counting"])

    def test_only_text_not_yet_sent_counts_as_typed(self):
        body = '''const d = draftsOf({ message: "  ", answers: [["a", { reply: "", picked: [] }], ["b", { reply: "yes", picked: [] }]], chats: [["x", ""], ["y", "hi"]] });
        out.push(d, hasDrafts(d), hasDrafts(draftsOf({})));'''
        self.assertEqual(self.run_js(body), [{"message": "", "answers": [["b", {"reply": "yes", "picked": []}]], "chats": [["y", "hi"]], "replies": []}, True, False])

    def test_a_typed_reply_is_kept_and_blank_ones_and_old_files_are_fine(self):
        body = '''const d = draftsOf({ replies: [["m1", "  "], ["m2", "Blue"]] });
        out.push(d.replies, hasDrafts(d));
        const back = restoredDrafts(draftsText(d));
        out.push([...back.replies]);
        out.push([...restoredDrafts('{"message":"x","answers":[],"chats":[]}').replies]);
        out.push(restoredDrafts(draftsText(d), { replies: new Map([["m2", "newer"]]) }).replies.get("m2"));'''
        self.assertEqual(self.run_js(body), [[["m2", "Blue"]], True, [["m2", "Blue"]], [], "newer"])

    def test_commands(self):
        body = 'out.push(parseCommand("reload"), parseCommand("reload-not-now"));'
        self.assertEqual(self.run_js(body), [{"reload": True}, {"reloadNotNow": True}])

    def test_reload_state_says_the_banner_is_never_covered(self):
        body = 'out.push(parseCommand("reload-state"), reloadState(null), reloadState(123));'
        self.assertEqual(self.run_js(body), [{"reloadState": True}, "banner: hidden, covered: no", "banner: visible, covered: no"])

    def test_drafts_file_round_trip_brings_typed_text_back_and_not_sent_text(self):
        body = '''const typed = draftsOf({ message: "hello", answers: [["q1", { reply: "yes", picked: ["A"] }], ["q2", { reply: "sent", picked: [] }]], chats: [["a", "hi"]] });
        const text = draftsText(typed);
        // q2 was sent: the next save no longer holds it
        const later = draftsText(draftsOf({ message: "", answers: [["q1", { reply: "yes", picked: ["A"] }]], chats: [["a", "hi"]] }));
        const back = restoredDrafts(later);
        out.push(back.message, [...back.answers], [...back.chats]);
        const over = restoredDrafts(text, { message: "new", answers: new Map([["q1", { reply: "newer", picked: [] }]]) });
        out.push(over.message, over.answers.get("q1").reply);'''
        self.assertEqual(self.run_js(body), ["", [["q1", {"reply": "yes", "picked": ["A"]}]], [["a", "hi"]], "new", "newer"])

    def test_reload_now_command_and_button_leave_never(self):
        self.assertEqual(self.run_js('out.push(parseCommand("reload-now")); const r = new ReloadAsk(); for (let i = 0; i < 3; i++) { r.request(i * 1e6, true); r.notNow(i * 1e6); } out.push(r.request(9e6, true)); r.pressed(); out.push(r.request(9e6, true));'),
                         [{"reloadNow": True}, "never", "counting"])
        self.assertIn('button("reload-now"', (SOURCE.parent / "main.js").read_text())


PRESELECT = """
const c = (label, recommended) => ({ label, recommended: !!recommended });
console.log(JSON.stringify([
  preselected([c("A"), c("B", true), c("C")], false),
  preselected([c("A"), c("B")], false),
  preselected([c("A", true), c("B", true), c("C")], false),
  preselected([c("A", true), c("B"), c("C", true)], true),
  preselected([], true),
]));
"""


class Preselected(unittest.TestCase):
    def test_the_recommended_choice_is_ticked_when_a_question_opens(self):
        script = (SOURCE.read_text().replace("export ", "")) + PRESELECT
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [["B"], [], ["A"], ["A", "C"], []])

    def test_the_dialog_uses_it_on_open_and_a_draft_still_wins(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel[panel.index("  show(f, q, todo)"):][:600]
        self.assertIn("preselected(asked.choices", body)
        self.assertIn("this.drafts.get(", body)


START_TARGET = """
console.log(JSON.stringify([startTarget(null, ["a", "b"]), startTarget("b", ["a", "b"]), startTarget("gone", ["a"])]));
"""


class StartTarget(unittest.TestCase):
    def test_the_inbox_goes_to_the_building_unless_a_floor_was_picked(self):
        script = (SOURCE.read_text().replace("export ", "")) + START_TARGET
        out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), ["building", "b", "building"])

    def test_a_reload_uses_it_and_does_not_copy_the_view(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.target = startTarget(this.target, this.floors.map((f) => f.id));", panel)
        self.assertNotIn("this.target = this.view;", panel)


class ChatFitsPane(unittest.TestCase):
    def test_only_the_entries_list_gives_way(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel[panel.index('return v_flex().id("chat")'):][:2800]
        self.assertIn(".overflow_hidden()", body.split(".child(h_flex()")[0])
        self.assertIn("flex_none().max_h(96)", body)
        self.assertIn("max_h(this.chatBoxMax())", body)
        self.assertIn('h_flex().flex_none().gap(6).items_center()', body)
        self.assertIn('v_flex().id("chat-entries").flex_1().min_h(0)', body)


class ChatCommands(unittest.TestCase):
    def test_type_fills_the_box_without_sending_and_below_sets_the_bar(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel[panel.index("if (cmd.chatType !== undefined)"):][:1300]
        self.assertIn("this.putChat(cmd.chatType)", body.split("if (cmd.send")[0])
        self.assertNotIn("sendChat", body.split("if (cmd.send")[0])
        self.assertIn("this.chat.newBelow = true", body)
        self.assertIn("this.chatInput.value().length", body)
        self.assertIn("e.h(this.heightCap)", panel)
        self.assertIn("max_h(this.chatBoxMax())", panel)
        docs = (SOURCE.parents[3] / "docs" / "using.md").read_text()
        for line in ('herdr-app do "factory.chat-type some long text"', 'herdr-app do "factory.chat-height min"', 'herdr-app do factory.chat-fit', 'herdr-app do "factory.chat-height off"', 'herdr-app do factory.chat-below'):
            self.assertIn(line, docs)


class SideColumn(unittest.TestCase):
    def test_questions_and_todos_show_their_age_amber_after_a_day(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("stale(t.at)", panel)
        self.assertIn("this.agesSample(cx)", panel)
        self.assertIn("ageOf(this.askedAt(q))", panel)
        self.assertIn("ageOf(t.at)", panel)
        self.assertIn("stale(t.at)", panel)

    def test_messages_fold_and_a_message_is_one_line(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel[panel.index("  messages() {"):panel.index("  cancelRow(")]
        self.assertIn("this.msgShut", body)
        self.assertIn('id("messages-head")', body)
        self.assertIn("ageOf(m.at)", body)

    def test_order_and_needs_support_only_when_it_has_something(self):
        panel = (SOURCE.parent / "main.js").read_text()
        side = panel[panel.index('const rest = v_flex().id("side")'):][:600]
        self.assertLess(side.index("NEEDS SUPPORT"), side.index("this.todo()"))
        self.assertLess(side.index("this.todo()"), side.index("this.messages()"))
        self.assertNotIn("floorSection", side)  # UX-122: no Floor dropdown
        self.assertIn("this.hasSupport()", side)

    def test_the_floor_dropdown_is_gone_and_the_usage_pane_opens_tokens_today(self):
        panel = (SOURCE.parent / "main.js").read_text()
        for gone in ("floorSection", "floorOpen", 'id("floor-head")', "  tickets() {", "  notes() {"):
            self.assertNotIn(gone, panel)
        body = panel[panel.index("  meters(link = true) {"):panel.index("  // the building collapsed")]
        self.assertIn('id("usage-pane")', body)
        self.assertIn("this.openUsage(cx)", body)
        view = panel[panel.index("  usageView() {"):]
        self.assertIn("this.spend()", view[:1500])  # tokens today per floor on that screen
        self.assertIn('button("usage-back"', view[:1500])

    def test_usage_shows_the_worst_agents_and_do_returns_the_same_rows(self):  # FA-176
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.agentTable()", panel[panel.index("  spend() {"):][:1800])
        self.assertIn("tokenAgents(this.root)", panel)
        self.assertIn('cmd.usage === "agents"', panel)
        self.assertIn("this.agentLines().join", panel)
        self.assertIn('"usage-agents"', (SOURCE.parent / "text.js").read_text())

    def test_usage_rows_show_what_each_role_starts_with(self):  # FA-178
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("startupWeights(this.root)", panel)
        self.assertIn("starts with ~", panel)
        self.assertIn("startup.json", (SOURCE.parent / "status.js").read_text())


class SelfReloadTest(unittest.TestCase):
    def body(self, name):
        text = (SOURCE.parent / "main.js").read_text()
        start = text.index(f"\n  {name}(")
        return text[start:text.index("\n  }\n", start)]

    def test_human_started_reloads_run_the_command_after_saving(self):
        for name in ("reloadNow", "countdown"):
            body = self.body(name)
            self.assertLess(body.index("saveDrafts"), body.index("selfReload"), name)
        self.assertIn("layout.switch --name factory", self.body("selfReload"))
        self.assertIn('"button"', self.body("reloadNow"))

    def test_immediate_reload_does_not(self):
        self.assertNotIn("selfReload", self.body("askReload"))
        self.assertIn("by ? { by }", (SOURCE.parent / "main.js").read_text())


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class NoteLine(unittest.TestCase):
    def run_js(self, body):
        script = SOURCE.read_text().replace("export ", "") + body
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_failure_persists_and_success_clears(self):
        out = self.run_js("""
const shown = (n, t) => { const s = noteShown(n, t); return s && s.text; };
const f = noteFail("boom"), d = noteDone("Saved", 1000);
console.log(JSON.stringify([shown(f, 1e9), shown(d, 1000 + NOTE_LIFE - 1), shown(d, 1000 + NOTE_LIFE), noteFail(""), noteDone("", 0)]));""")
        self.assertEqual(out, ["boom", "Saved", None, None, None])

    def test_no_call_site_sets_the_note_directly(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertEqual(re.findall(r"this\.note\s*=[^=]", panel), [])
        for helper in ("fail(", "done(", "clearNote("):
            self.assertIn(f"\n  {helper}", panel)

    def test_the_tick_expires_notes_and_failures_have_a_close_button(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertIn("this.noteTick(cx)", panel)
        self.assertIn('"note-close"', panel)


class LinksIn(unittest.TestCase):
    def of(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(linksIn({json.dumps(text)}, '/r')));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_every_path_and_address_in_order_without_repeats(self):
        got = self.of("See /r/docs/a.md, /r/factory/b.txt and https://x.io/p?q=1. Again /r/docs/a.md | /r/design/c.png")
        self.assertEqual([g["target"] for g in got], ["/r/docs/a.md", "/r/factory/b.txt", "https://x.io/p?q=1", "/r/design/c.png"])
        self.assertEqual([g["kind"] for g in got], ["file", "file", "url", "file"])

    def test_a_path_outside_the_allowed_folders_is_not_a_link(self):
        self.assertEqual(self.of("/etc/docs/a.md /other/docs/b.md /r/docs/../x.md"), [])

    def test_none_gives_nothing_and_a_path_in_an_address_is_part_of_it(self):
        self.assertEqual(self.of("nothing here"), [])
        self.assertEqual([g["target"] for g in self.of("https://x.io/r/docs/a.md")], ["https://x.io/r/docs/a.md"])

    def test_dialog_and_reader_link_commands(self):
        script = SOURCE.read_text().replace("export ", "") + "\nconsole.log(JSON.stringify([parseCommand('dialog-link-3'), parseCommand('reader-link-1')]));"
        got = json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [{"textLink": 3, "in": "dialog"}, {"textLink": 1, "in": "reader"}])


class Commands(unittest.TestCase):
    def of(self, text):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(commandsOf({json.dumps(text)})));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_a_code_span_command_is_found(self):
        self.assertEqual(self.of("Run `git push origin main` then wait."), ["git push origin main"])

    def test_a_command_line_and_a_fenced_block_are_found_in_order(self):
        text = "command: `make check`\n\n```sh\nbrew install node\n```\nand `python3 -I x.py`"
        self.assertEqual(self.of(text), ["make check", "brew install node", "python3 -I x.py"])

    def test_plain_prose_and_other_code_give_nothing(self):
        for text in ("Run it in a terminal please", "Press `Send` now", "the `make` target", "use `foo bar`", "```\nhello world\n```", "", None):
            self.assertEqual(self.of(text), [], text)

    def test_a_repeat_is_listed_once(self):
        self.assertEqual(self.of("`ls -l` and `ls -l`"), ["ls -l"])


class UpdateCx(unittest.TestCase):
    def test_run_update_uses_the_spawned_cx_after_its_await(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel.split("async runUpdate(word, cx) {")[1].split("\n  }\n")[0]
        before, after = body.split("return tracked(cx, async (cx) => {")
        self.assertNotIn("await", before)  # the click's cx is used only before any await
        self.assertIn("await exec(", after)  # the work after it runs on the spawned task's own cx


class NoteWraps(unittest.TestCase):
    def test_a_long_note_wraps_in_full(self):  # UX-141
        panel = (SOURCE.parent / "main.js").read_text()
        line = panel.split("  noteLine(size, color) {", 1)[1].split("\n  }\n", 1)[0]
        self.assertIn(".whitespace_normal()", line)
        self.assertIn('"note-close"', line)


class DemoBar(unittest.TestCase):  # UX-144
    def lines(self, expr):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify({expr}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_each_note_is_a_line_of_its_own(self):
        got = self.lines('demoBarLines("f", {status: "up", url: "http://x", note: "user a\\npass b_*"})')
        self.assertEqual(got, ["Demo up at http://x", "user a", "pass b_*"])

    def test_no_bar_without_a_demo_and_failed_names_the_log(self):
        self.assertEqual(self.lines('[demoBarLines("f", undefined), demoBarLines("f", {status: "stopped"})]'), [None, None])
        self.assertIn("factory/state/demo/f.log", self.lines('demoBarLines("f", {status: "failed"})')[0])

    def test_text_is_shown_as_written_and_the_same_text_gives_the_same_view(self):
        got = self.lines('[barHtml(["a<b>&_c"]), barHtml(demoBarLines("f", {status: "up", url: "u", note: "n"})) === barHtml(demoBarLines("f", {status: "up", url: "u", note: "n"}))]')
        self.assertEqual(got, ["<p>a&lt;b&gt;&amp;_c</p>", True])

    def test_the_lines_are_one_paragraph_so_no_gap_between_them(self):
        self.assertEqual(self.lines('barHtml(["a", "b"])'), "<p>a<br>b</p>")

    def test_the_bar_keeps_the_small_text_size(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel.split("  barView(floor, lines) {", 1)[1].split("\n  }\n", 1)[0]
        self.assertIn(".text_size(11)", body)

    def test_the_ticking_age_is_outside_the_selectable_text(self):
        panel = (SOURCE.parent / "main.js").read_text()
        self.assertNotIn("liveLine", panel.split("  remoteLine(floor, rem) {", 1)[1].split("\n  }\n", 1)[0])

    def test_commands(self):
        self.assertEqual(self.lines('[parseCommand("demo-bar f"), parseCommand("demo-bar-select f")]'), [{"demoBar": "f", "select": False}, {"demoBar": "f", "select": True}])

    def test_the_bar_is_a_selectable_text_view_not_a_label(self):
        panel = (SOURCE.parent / "main.js").read_text()
        body = panel.split("  demoLine(floor) {", 1)[1].split("\n  }\n", 1)[0]
        self.assertEqual(body.count("this.barView("), 2)  # the remote floor's bar and the demo's
        view = panel.split("  barView(floor, lines) {", 1)[1].split("\n  }\n", 1)[0]
        self.assertIn(".selectable()", view)


class TypingDev(unittest.TestCase):
    """UX-097: which desks show the typing developer, and which frame."""

    def call(self, expr):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify({expr}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_only_a_working_developer_types(self):
        seats = [
            {"role": "DEV", "staffed": True, "status": "working"},
            {"role": "DEV", "staffed": True, "status": "idle"},
            {"role": "DEV", "staffed": True, "status": "blocked"},
            {"role": "DEV", "staffed": True, "status": "needs"},
            {"role": "DEV", "staffed": False, "status": "working"},
            {"role": "BA", "staffed": True, "status": "working"},
        ]
        self.assertEqual(self.call(f"typingSeats({js(seats)})"), [True, False, False, False, False, False])

    def test_the_frame_follows_the_clock_and_wraps(self):
        self.assertEqual(self.call("[0, 99, 100, 1499, 1500, 1600].map((t) => typingFrame(t, 15, 100))"), [0, 0, 1, 14, 0, 1])

    def test_desks_are_out_of_step_by_their_place(self):
        self.assertNotEqual(self.call("typingFrame(0, 15, 100, 0)"), self.call("typingFrame(0, 15, 100, 1)"))


class OfficeLayout(unittest.TestCase):
    """UX-157: the temporary layout mode of the building manager's office."""

    def js(self, body):
        pre, _, expr = body.rpartition(";")
        script = SOURCE.read_text().replace("export ", "") + f"\n{pre};console.log(JSON.stringify({expr or body}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_commands(self):
        self.assertEqual(self.js('parseCommand("office-layout")'), {"officeLayout": {}})
        self.assertEqual(self.js('parseCommand("office-layout care x +10")'), {"officeLayout": {"key": "care", "field": "x", "value": "+10"}})
        self.assertEqual(self.js('parseCommand("office-layout copy")'), {"officeLayout": {"copy": True}})

    def test_edit_moves_scales_and_flips(self):
        out = self.js('let l = {boss: {x: 10, y: 20, scale: 1, flip: false}}; l = layoutEdit(l, "boss", "x", "+5"); l = layoutEdit(l, "boss", "y", "-1"); l = layoutEdit(l, "boss", "scale", "+0.25"); l = layoutEdit(l, "boss", "flip", "toggle"); l.boss')
        self.assertEqual(out, {"x": 15, "y": 19, "scale": 1.25, "flip": True})
        out = self.js('layoutEdit({a: {x: 1, y: 1, scale: 1, flip: false}}, "a", "x", "40").a.x')
        self.assertEqual(out, 40)

    def test_scale_never_reaches_zero_and_unknown_keys_change_nothing(self):
        self.assertEqual(self.js('layoutEdit({a: {x: 1, y: 1, scale: 0.1, flip: false}}, "a", "scale", "-5").a.scale'), 0.1)
        self.assertEqual(self.js('layoutEdit({a: {x: 1, y: 1, scale: 1, flip: false}}, "b", "x", "5")'), {"a": {"x": 1, "y": 1, "scale": 1, "flip": False}})

    def test_copy_text_is_a_plain_js_object_with_every_sprite(self):
        out = self.js('layoutText({boss: {x: 1, y: 2, scale: 1, flip: false}, care: {x: 3, y: 4, scale: 0.5, flip: true}})')
        self.assertEqual(out, "{\n  boss: { x: 1, y: 2, scale: 1, flip: false },\n  care: { x: 3, y: 4, scale: 0.5, flip: true },\n}")

    def test_mode_is_wired_into_the_office(self):
        main = (SOURCE.parent / "main.js").read_text()
        body = main.split("officeLayoutCmd(a, cx) {")[1].split("officeLayoutPanel")[0]
        self.assertIn("this.view = BUILDING.id", body)  # the command selects the Building floor itself
        self.assertLess(body.index("this.view = BUILDING.id"), body.index("this.layoutMode = true"))
        for needle in ("cmd.officeLayout", "layoutText(", "OFFICE_SPRITES", "office-layout-copy"):
            self.assertIn(needle, main)


    def test_fixed_layout_is_the_humans_and_the_boxes_follow_it(self):  # UX-157 step 2
        out = self.js('OFFICE_LAYOUT')
        self.assertEqual(out["boss"], {"x": 253, "y": 282, "scale": 1.05, "flip": True})
        self.assertEqual(out["room"], {"x": 0, "y": 24, "scale": 1, "flip": False})
        self.assertEqual(list(out), ["room", "boss", "care", "desk", "bank"])
        box = self.js('layoutBox({left: 0, top: 0, w: 200, h: 100}, {x: 10, y: 20, scale: 1.5, flip: false})')
        self.assertEqual(box, {"left": 10, "top": 20, "w": 300, "h": 150})

    def test_flipped_art_is_a_real_mirror_file(self):
        cut = SOURCE.parent / "assets" / "cut17"
        for st in ("idle", "working", "needs", "blocked"):
            a, b = (cut / f"BOSS-{st}.png").read_bytes(), (cut / f"BOSS-{st}-flip.png").read_bytes()
            self.assertEqual(a[16:24], b[16:24])
        main = (SOURCE.parent / "main.js").read_text()
        self.assertIn("OFFICE_LAYOUT", main)


class NewAndUpdatedMarks(unittest.TestCase):  # UX-094
    def js(self, expr):
        script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify({expr}));"
        return json.loads(subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True).stdout)

    def test_new_updated_seen(self):
        out = self.js('''(() => {
          const items = [{ id: "a", text: "one" }, { id: "b", text: "two" }, { id: "c", text: "three" }];
          let seen = seenAfter(seenAfter({}, "b", "two"), "c", "three old");
          const m = [...marksOf(items, seen)];
          seen = seenAfter(seen, "a", "one"); seen = seenAfter(seen, "c", "three");
          return [m, [...marksOf(items, seen)], [...marksOf(items, null)]];
        })()''')
        self.assertEqual(out[0], [["a", "new"], ["c", "updated"]])
        self.assertEqual(out[1], [])  # opening clears both
        self.assertEqual(out[2], [])  # state not read yet: nothing marked

    def test_seen_survives_a_restart(self):
        out = self.js('''(() => { const s = seenAfter({}, "a", "one"); const back = seenParse(seenText(s));
          return [[...marksOf([{ id: "a", text: "one" }], back)], [...marksOf([{ id: "a", text: "two" }], back)], seenParse("not json")]; })()''')
        self.assertEqual(out, [[], [["a", "updated"]], {}])
