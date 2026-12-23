#!/usr/bin/env python3
"""Measures the painted window holes in the building's storey pictures (UX-119), so no pane is placed by eye.

Usage: python3 factory/windows_measure.py [storey picture ...]   prints each hole as: centre x, centre y, width, height (picture pixels).
A hole is the dark ring round a window (outline and frame), found as a connected run of dark bluish pixels on the wall;
the panel's WINDOW_BOXES (text.js) are these numbers and test_panel.py checks each drawn pane against them."""
import struct, sys, zlib
from pathlib import Path

CUT = Path(__file__).resolve().parent / "mods/factory/assets/cut14"


def read_png(path):
    """(w, h, rows of (r, g, b, a)) for an 8-bit RGB or RGBA PNG."""
    d = Path(path).read_bytes()
    pos, idat = 8, b""
    while pos < len(d):
        n, kind = struct.unpack(">I4s", d[pos:pos + 8])
        body = d[pos + 8:pos + 8 + n]
        pos += 12 + n
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"IDAT":
            idat += body
    assert depth == 8 and ctype in (2, 6), "8-bit RGB or RGBA only"
    ch = 4 if ctype == 6 else 3
    raw, stride, prev, rows, p = zlib.decompress(idat), w * ch, bytearray(w * ch), [], 0
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b = prev[i]
            c = prev[i - ch] if i >= ch else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return w, h, [[(r[x * ch], r[x * ch + 1], r[x * ch + 2], r[x * ch + 3] if ch == 4 else 255) for x in range(w)] for r in rows]


def holes(path, below=340):
    """The window holes in a storey picture, left to right: (centre x, centre y, width, height). Below: the wall starts under this row."""
    w, h, px = read_png(path)
    # the wall of a CI-red storey is darker, so the dark ring is told apart from the wall by the picture's own wall colour
    left, right = sum(px[400][296][:3]), sum(px[600][598][:3])  # a bit of wall on each face
    dark = lambda x, p: p[3] > 200 and sum(p[:3]) < (left if x < 583 else right) * 0.8
    seen, found = set(), []
    for y in range(below, h):
        for x in range(w):
            if (x, y) in seen or not dark(x, px[y][x]):
                continue
            stack, pts = [(x, y)], []
            seen.add((x, y))
            while stack:
                a, b = stack.pop()
                pts.append((a, b))
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= c < w and below <= d < h and (c, d) not in seen and dark(c, px[d][c]):
                        seen.add((c, d))
                        stack.append((c, d))
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if len(pts) > 1500 and max(xs) - min(xs) < 90:  # a window; the long dark roof edge and the base are not
                found.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    return sorted(found)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["storey-large", "storey-large-red"]:
        print(name)
        for hole in holes(CUT / f"{name}.png"):
            print("  %.1f %.1f %d %d" % hole)
