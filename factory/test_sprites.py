import re
import struct
import unittest
from pathlib import Path

import tempfile

ROOT = Path(__file__).resolve().parent.parent


def mod_dir(root=ROOT):
    """The panel mod folder: the package keeps it in herdr-layout/mods, an instance in factory/mods."""
    for rel in ("herdr-layout/mods/factory", "factory/mods/factory"):
        if (root / rel / "main.js").is_file():
            return root / rel
    raise FileNotFoundError("no panel mod folder")


def mod_source(folder):
    """main.js plus hit.js, where an instance keeps DESK."""
    return "".join((folder / n).read_text() for n in ("main.js", "hit.js") if (folder / n).is_file())


MOD = mod_dir()
ASSETS = MOD / "assets" / re.search(r"assets/(cut\d+)", (MOD / "main.js").read_text()).group(1)  # the folder the panel names


def size(path):
    w, h = struct.unpack(">II", path.read_bytes()[16:24])
    return w, h


def desk_sets():
    sets = {}
    for p in sorted(ASSETS.glob("*-*.png")):
        role, state = p.stem.split("-", 1)
        if role.isupper() and state in ("idle", "working", "needs", "blocked", "empty"):
            sets.setdefault(role, {})[state] = size(p)
    return sets


class FindsTheMod(unittest.TestCase):
    def test_either_layout_and_hit_js(self):
        for rel, extra in (("herdr-layout/mods/factory", False), ("factory/mods/factory", True)):
            with tempfile.TemporaryDirectory() as t:
                d = Path(t) / rel
                d.mkdir(parents=True)
                (d / "main.js").write_text("// main\n")
                if extra:
                    (d / "hit.js").write_text("export const DESK = [1, 2];\n")
                self.assertEqual(mod_dir(Path(t)), d)
                self.assertEqual("DESK" in mod_source(d), extra)


class SpriteSizes(unittest.TestCase):
    def test_the_rooftop_is_the_painted_roof_exactly(self):  # UX-131: no cleaning, no cut: same pixels as roof.png when the private source is at hand
        import cut_panes
        src = Path(__file__).parent.parent / "design" / "sprites" / "roof.png"
        if not src.exists() or not (ASSETS / "rooftop.png").exists():
            self.skipTest("design/sprites/roof.png is private and not here")
        self.assertEqual(cut_panes.png_rows(src), cut_panes.png_rows(ASSETS / "rooftop.png"))

    def test_the_remote_slabs_keep_no_magenta(self):  # UX-132
        import cut_panes
        for name in ("remote-fine", "remote-broken"):
            rows = cut_panes.png_rows(Path(__file__).parent / "mods" / "factory" / "assets" / "cut17" / f"{name}.png")
            self.assertEqual(sum(1 for row in rows for p in row if p[3] and cut_panes.pink(p, 50)), 0, name)
            self.assertEqual(rows[0][0][3], 0, name)  # the corner is transparent

    def test_every_state_of_one_desk_has_the_same_source_size(self):
        for role, states in desk_sets().items():
            self.assertEqual(len(set(states.values())), 1, f"{role}: {states}")

    def test_lit_window_sprites_share_one_source_size(self):
        self.assertEqual(len({size(p) for p in ASSETS.glob("lit-*.png")}), 1)

    def test_every_desk_set_has_the_same_shape(self):
        """Sets may be painted at different resolutions, but all are drawn in the same frame."""
        ratios = {role: w / h for role, s in desk_sets().items() for w, h in s.values()}
        low, high = min(ratios.values()), max(ratios.values())
        self.assertLess(high / low, 1.02, ratios)

    def test_desks_are_drawn_without_stretching(self):
        """The drawn width and height of a desk keep the painted shape (no squashed sprite)."""
        text = mod_source(MOD)
        drawn = [(int(a), int(b)) for a, b in re.findall(r"img\(`(?:BOSS|CARE|DESK|BANK)-[^`]*`, \d+, \d+, (\d+), (\d+)\)", text)]
        desk = tuple(int(v) for v in re.search(r"const DESK = \[(\d+), (\d+)\]", text).groups())
        drawn.append(desk)
        # UX-035: the office desks are drawn in an OFFICE box (box.w, box.h) whose size is DESK; the older package copy draws literal sizes
        office = bool(re.search(r"img\(`\$\{\[\"BOSS\", \"CARE\", \"DESK\"\]\[i\]\}-[^`]*`, box\.left, box\.top, box\.w, box\.h\)", text)
                      or re.search(r"img\(artOf\(`\$\{\[\"BOSS\", \"CARE\", \"DESK\"\]\[i\]\}-[^`]*`, [^)]*\)\), box\.left, box\.top, box\.w, box\.h\)", text))
        if office:
            # UX-155: OFFICE is built by deskBox(), the floor's own desk box, whose size is DESK
            self.assertRegex(text, r"OFFICE = .*deskBox\(")
            self.assertRegex(text, r"deskBox = .*w: DESK\[0\], h: DESK\[1\]")
            drawn += [desk] * 3
        # the DESK size itself, the three office desks, and the literal floor draws when the copy has them
        self.assertGreaterEqual(len(drawn), 4 if office else 5)
        for w, h in drawn:
            self.assertAlmostEqual(w / h, 358 / 341, delta=0.03, msg=f"{w}x{h}")


if __name__ == "__main__":
    unittest.main()
