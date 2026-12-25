#!/usr/bin/env python3
"""Cuts the building's pictures and the window panes (UX-119) out of the sheet painted on magenta: 4 colours x 2 wall faces, saved as pane-<colour>-<l|r>.png.

Usage: python3 factory/cut_panes.py <design/sprites folder> [out folder]   (macOS: uses sips)
Reads window-panes-colours.jpeg, storey-large-blue.jpg, storey-large-red.jpg, roof.png (already transparent), building-foundation.jpg.
The sheet has the right wall face in the top row and the left face in the bottom row; colours run red, blue, yellow, green.
The PNGs are committed in assets/cut17 so every checkout draws them.
"""
import shutil, struct, subprocess, sys, tempfile, zlib
from pathlib import Path

COLOURS = ("red", "blue", "yellow", "green")
FACES = ("r", "l")  # top row, bottom row


def pixels(path):
    with tempfile.TemporaryDirectory() as tmp:
        bmp = Path(tmp) / "a.bmp"
        subprocess.run(["sips", "-s", "format", "bmp", str(path), "--out", str(bmp)], check=True, capture_output=True)
        d = bmp.read_bytes()
    start, (w, h), bpp = struct.unpack_from("<I", d, 10)[0], struct.unpack_from("<ii", d, 18), struct.unpack_from("<H", d, 28)[0]
    n, stride = bpp // 8, (w * bpp + 31) // 32 * 4
    rows = [d[start + y * stride: start + y * stride + w * n] for y in range(abs(h))]
    if h > 0:
        rows.reverse()
    return [[(r[x + 2], r[x + 1], r[x]) for x in range(0, w * n, n)] for r in rows]


def pink(p, by):
    return p[0] - p[1] > by and p[2] - p[1] > by


def png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\0" + b"".join(bytes(px) for px in row) for row in rows)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# file: name, left, top, width, height (as the old cut.py cut them)
BOXES = {"storey-large-blue.jpg": ("storey-large", 0, 0, 1152, 864), "storey-large-red.jpg": ("storey-large-red", 0, 0, 1152, 864),
         "building-foundation.jpg": ("foundation", 20, 108, 1104, 680)}


def cut_boxes(folder, out):
    for file, (name, left, top, w, h) in BOXES.items():
        img = pixels(folder / file)
        keep = {(x, y) for y in range(len(img)) for x in range(len(img[0])) if not pink(img[y][x], 130)}
        for _ in range(2):
            keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                     and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
        png(out / f"{name}.png", [[(*img[y][x], 255) if (x, y) in keep else (0, 0, 0, 0) for x in range(left, left + w)] for y in range(top, top + h)])
        print(name, w, h)


def png_rows(path):
    """A PNG with alpha (8 bits, RGBA) as rows of (r, g, b, a)."""
    d, i, idat = path.read_bytes(), 8, b""
    while i < len(d):
        n, t = struct.unpack(">I4s", d[i:i + 8])
        if t == b"IHDR":
            w, h = struct.unpack(">II", d[i + 8:i + 16])
        if t == b"IDAT":
            idat += d[i + 8:i + 8 + n]
        i += 12 + n
    raw, st, prev, rows, o = zlib.decompress(idat), w * 4, bytearray(w * 4), [], 0
    for _ in range(h):
        f, line, o = raw[o], bytearray(raw[o + 1:o + 1 + st]), o + 1 + st
        for x in range(st):
            a, b, c = line[x - 4] if x >= 4 else 0, prev[x], prev[x - 4] if x >= 4 else 0
            p = a + b - c
            line[x] = (line[x] + (0, a, b, (a + b) // 2, (a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c))[f]) & 255
        rows.append(line)
        prev = line
    return [[tuple(r[x * 4:x * 4 + 4]) for x in range(w)] for r in rows]


def cut_roof(folder, out):
    """UX-131: roof.png is already transparent and is used exactly: the cut is a byte for byte copy (test_sprites compares the pixels)."""
    shutil.copyfile(folder / "roof.png", out / "rooftop.png")
    print("rooftop copied")


def cut(sheet, out):
    img = pixels(sheet)
    h, w = len(img), len(img[0])
    keep = {(x, y) for y in range(h) for x in range(w) if not pink(img[y][x], 130)}
    for _ in range(2):  # the tinted fringe
        keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                 and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    out.mkdir(parents=True, exist_ok=True)
    for row, face in enumerate(FACES):
        for col, colour in enumerate(COLOURS):
            mine = [(x, y) for x, y in keep if x * 4 // w == col and y * 2 // h == row]
            x0, x1, y0, y1 = min(x for x, _ in mine), max(x for x, _ in mine), min(y for _, y in mine), max(y for _, y in mine)
            rows = [[(*img[y][x], 255) if (x, y) in keep else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)]
            png(out / f"pane-{colour}-{face}.png", rows)
            print(f"pane-{colour}-{face}", x1 - x0 + 1, y1 - y0 + 1)


def cut_doors(folder, out):
    """UX-108: doors-storeroom-breakroom.jpg has the iron storeroom door (left) and the wooden break room door (right), each on a wall slab, on magenta."""
    img = pixels(folder / "doors-storeroom-breakroom.jpg")
    h, w = len(img), len(img[0])
    keep = {(x, y) for y in range(h) for x in range(w) if not pink(img[y][x], 130)}
    for _ in range(2):
        keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                 and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    for col, name in enumerate(("door-store", "door-break")):
        mine = [(x, y) for x, y in keep if x * 2 // w == col]
        x0, x1, y0, y1 = min(x for x, _ in mine), max(x for x, _ in mine), min(y for _, y in mine), max(y for _, y in mine)
        png(out / f"{name}.png", [[(*img[y][x], 255) if (x, y) in keep else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
        print(name, x1 - x0 + 1, y1 - y0 + 1)


def cut_remote(folder, out):
    """UX-132: remote-floors.jpg has the FINE slab (left) and the BROKEN slab (right) on magenta, each with a caption below that is left out."""
    img = pixels(folder / "remote-floors.jpg")
    h, w = len(img), len(img[0])
    keep = {(x, y) for y in range(CAPTION_TOP) for x in range(w) if not pink(img[y][x], 130)}
    for _ in range(5):  # the roof edge has a wider tinted fringe
        keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                 and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    for col, name in enumerate(("remote-fine", "remote-broken")):
        mine = [(x, y) for x, y in keep if x * 2 // w == col]
        x0, x1, y0, y1 = min(x for x, _ in mine), max(x for x, _ in mine), min(y for _, y in mine), max(y for _, y in mine)
        png(out / f"{name}.png", [[(*img[y][x], 255) if (x, y) in keep else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
        print(name, x1 - x0 + 1, y1 - y0 + 1)


def cut_room(folder, out, source, name):
    """UX-149/150: a room picture painted on magenta: the magenta is keyed out and the picture cropped to its room, saved as <name>.png."""
    img = pixels(folder / source)
    h, w = len(img), len(img[0])
    keep = {(x, y) for y in range(h) for x in range(w) if not pink(img[y][x], 130)}
    for _ in range(2):
        keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                 and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    x0, x1, y0, y1 = min(x for x, _ in keep), max(x for x, _ in keep), min(y for _, y in keep), max(y for _, y in keep)
    png(out / f"{name}.png", [[(*img[y][x], 255) if (x, y) in keep else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
    print(name, x1 - x0 + 1, y1 - y0 + 1)


def cut_cabinets(folder, out):
    """UX-158: props-filing-cabinets.jpeg is 4 x 4 cabinets on magenta (wood, grey, green, cream rows); the first of each row is saved as cabinet-0..3.png."""
    img = pixels(folder / "props-filing-cabinets.jpeg")
    h, w = len(img), len(img[0])
    keep = {(x, y) for y in range(h) for x in range(w) if not pink(img[y][x], 130)}
    for _ in range(2):
        keep -= {(x, y) for x, y in keep if pink(img[y][x], 50)
                 and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    for row in range(4):
        mine = [(x, y) for x, y in keep if y * 4 // h == row and x < w // 4 + w // 8]  # the row's first cabinet (the left of its four)
        x0, x1, y0, y1 = min(x for x, _ in mine), max(x for x, _ in mine), min(y for _, y in mine), max(y for _, y in mine)
        png(out / f"cabinet-{row}.png", [[(*img[y][x], 255) if (x, y) in keep and (x, y) in set(mine) else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
        print(f"cabinet-{row}", x1 - x0 + 1, y1 - y0 + 1)


CAPTION_TOP = 650  # rows from here down hold the captions


if __name__ == "__main__":
    here = Path(__file__).parent
    folder, out = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else here / "mods" / "factory" / "assets" / "cut17"
    out.mkdir(parents=True, exist_ok=True)
    cut(folder / "window-panes-colours.jpeg", out)
    cut_boxes(folder, out)
    cut_roof(folder, out)
    cut_doors(folder, out)
    if (folder / "remote-floors.jpg").exists():
        cut_remote(folder, out)
    if (folder / "room-storage-large.jpeg").exists():
        cut_room(folder, out, "room-storage-large.jpeg", "room-storage")
    if (folder / "props-filing-cabinets.jpeg").exists():
        cut_cabinets(folder, out)
    for where in (folder, folder / "breakroom"):  # UX-150: the break room mockup sits in the break room folder
        if (where / "breakroom-mockup.jpeg").exists():
            cut_room(where, out, "breakroom-mockup.jpeg", "room-break")
