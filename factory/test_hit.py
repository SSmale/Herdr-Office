"""Desk click areas (factory/mods/factory/hit.js), run with node (UX-058)."""
import json
import subprocess
import unittest
from pathlib import Path

SOURCE = Path(__file__).parent / "mods" / "factory" / "hit.js"

# the building manager's office: the manager, the caretaker and the front desk, as drawn in main.js


def run(body):
    script = SOURCE.read_text().replace("export ", "") + "\n" + body
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


LAYOUTS = """
const layouts = [];
for (let n = 1; n <= 12; n++) layouts.push(slotPlaces(n).map((p) => seatAt(p)));
const boxes = (seats) => seats.map((s) => deskBox(s.x, s.y));
const overlap = (a, b) => Math.min(a.left + a.w, b.left + b.w) > Math.max(a.left, b.left) && Math.min(a.top + a.h, b.top + b.h) > Math.max(a.top, b.top);
"""


class Hits(unittest.TestCase):
    def test_no_two_areas_overlap_in_any_layout(self):
        bad = run(LAYOUTS + """
const all = layouts.map(boxes).concat([OFFICE]);
const bad = [];
all.forEach((bs, li) => { const a = hitAreas(bs);
  for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) if (overlap(a[i], a[j])) bad.push([li, i, j]); });
console.log(JSON.stringify(bad));""")
        self.assertEqual(bad, [])

    def test_a_click_on_each_sprite_goes_to_that_desk(self):
        bad = run(LAYOUTS + """
const all = layouts.map(boxes).concat([OFFICE]);
const bad = [];
all.forEach((bs, li) => { const a = hitAreas(bs);
  bs.forEach((b, i) => { const got = hitAt(a, b.left + b.w / 2, b.top + b.h / 2, bs); if (got !== i) bad.push([li, i, got]); }); });
console.log(JSON.stringify(bad));""")
        self.assertEqual(bad, [])

    def test_an_area_is_never_bigger_than_its_sprite(self):
        bad = run(LAYOUTS + """
const bad = [];
layouts.forEach((s, li) => { const bs = boxes(s), a = hitAreas(bs);
  a.forEach((r, i) => { const b = bs[i]; if (r.left < b.left || r.top < b.top || r.left + r.w > b.left + b.w || r.top + r.h > b.top + b.h) bad.push([li, i]); }); });
console.log(JSON.stringify(bad));""")
        self.assertEqual(bad, [])

    def test_a_lone_desk_keeps_its_whole_sprite(self):
        got = run("const b = deskBox(100, 100); console.log(JSON.stringify([b, hitAreas([b])[0]]));")
        self.assertEqual(got[0], got[1])

    def test_close_desks_split_at_the_midpoint(self):
        got = run("""
const a = { left: 0, top: 0, w: 100, h: 100 }, b = { left: 60, top: 0, w: 100, h: 100 };
const r = hitAreas([a, b]);
console.log(JSON.stringify([r, hitAt(r, 70, 50, [a, b]), hitAt(r, 90, 50, [a, b])]));""")
        self.assertEqual(got[0], [dict(left=0, top=0, w=80, h=100), dict(left=80, top=0, w=80, h=100)])
        self.assertEqual(got[1:], [0, 1])

    def test_a_click_outside_every_area_hits_nothing(self):
        self.assertEqual(run("console.log(JSON.stringify(hitAt(hitAreas([deskBox(300, 300)]), 5, 5)));"), -1)

    def test_a_bubble_stays_clear_of_its_desk_and_of_desks_in_front(self):
        bad = run(LAYOUTS + """
const bad = [];
layouts.forEach((seats, li) => seats.forEach((s, i) => { const bub = bubbleBox(s.x, s.y);
  seats.forEach((o, j) => { if ((j === i || o.y > s.y) && overlap(bub, deskBox(o.x, o.y))) bad.push([li, i, j]); }); }));
console.log(JSON.stringify(bad));""")
        self.assertEqual(bad, [])

    def test_the_office_desks_are_floor_sized_and_the_managers_is_up_and_right(self):
        o = run("console.log(JSON.stringify({ office: OFFICE, desk: DESK }));")
        self.assertTrue(all([b["w"], b["h"]] == o["desk"] for b in o["office"]))
        boss, others = o["office"][0], o["office"][1:]
        self.assertTrue(all(boss["top"] < b["top"] for b in others))
        self.assertTrue(all(boss["left"] > b["left"] for b in others[:2]))  # the caretaker and the front desk; the treasurer (UX-155) stands lower right

    def test_the_office_has_four_desks_all_on_the_floor_none_clipped(self):  # UX-155
        o = run("console.log(JSON.stringify({ office: OFFICE, desk: DESK }));")["office"]
        self.assertEqual(len(o), 4)  # boss, caretaker, front desk, treasurer
        for b in o:  # the seat the desk's picture is drawn for, back in steps along the walls: inside the floor's 0.2-4.7 / 0.85-4.75
            x, y = b["left"] + 82, b["top"] + 77
            u, v = ((x - 396) / 64 + (y - 175) / 32) / 2, ((y - 175) / 32 - (x - 396) / 64) / 2
            self.assertTrue(0.2 <= u <= 4.7 and 0.85 <= v <= 4.75, (b, u, v))
            self.assertTrue(0 <= b["left"] and b["left"] + b["w"] <= 802 and b["top"] + b["h"] <= 609, b)

    def test_no_office_desk_hides_another_s_centre(self):  # UX-155
        bad = run("""
const c = (b) => [b.left + b.w / 2, b.top + b.h / 2];
const bad = [];
OFFICE.forEach((a, i) => OFFICE.forEach((b, j) => { if (i !== j) { const [x, y] = c(b); if (x > a.left && x < a.left + a.w && y > a.top && y < a.top + a.h) bad.push([i, j]); } }));
console.log(JSON.stringify(bad));""")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
