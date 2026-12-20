import re
import struct
import unittest
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "herdr-layout" / "mods" / "factory" / "assets" / "cut14"
MAIN = ASSETS.parent.parent / "main.js"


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


class SpriteSizes(unittest.TestCase):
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
        text = MAIN.read_text()
        drawn = [(int(a), int(b)) for a, b in re.findall(r"img\(`(?:BOSS|CARE|DESK|BANK)-[^`]*`, \d+, \d+, (\d+), (\d+)\)", text)]
        drawn.append(tuple(int(v) for v in re.search(r"const DESK = \[(\d+), (\d+)\]", text).groups()))
        self.assertGreaterEqual(len(drawn), 5)
        for w, h in drawn:
            self.assertAlmostEqual(w / h, 358 / 341, delta=0.03, msg=f"{w}x{h}")


if __name__ == "__main__":
    unittest.main()
