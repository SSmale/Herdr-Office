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
    print(name, x1 - x0 + 1, y1 - y0 + 1, "at", x0, y0)
    return x0, y0


def cut_furniture(folder, out):
    """UX-154: each piece of break room furniture is its own picture, cut out of the transparent prop sheets (1152x864) as
    the pieces joined to a seed point (inside a box where two pieces touch), cropped to the piece, saved as furniture-<name>.png.
    Placing a piece in the room is a number in main.js (BREAK_FURNITURE), so a piece moves without a re-cut."""
    sheets = {}
    for name, (sheet, seed, box) in FURNITURE.items():
        if sheet not in sheets:
            sheets[sheet] = png_rows(next(w for w in (folder, folder / "breakroom") if (w / sheet).exists()) / sheet)
        rows = sheets[sheet]
        bx0, by0, bx1, by1 = box
        todo, keep = [seed], {seed}
        while todo:
            a, b = todo.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (a + dx, b + dy)
                    if q not in keep and bx0 <= q[0] <= bx1 and by0 <= q[1] <= by1 and rows[q[1]][q[0]][3] > 40:
                        keep.add(q)
                        todo.append(q)
        x0, x1, y0, y1 = min(x for x, _ in keep), max(x for x, _ in keep), min(y for _, y in keep), max(y for _, y in keep)
        png(out / f"furniture-{name}.png", [[rows[y][x] if (x, y) in keep else (0, 0, 0, 0) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
        print(f"furniture-{name}", x1 - x0 + 1, y1 - y0 + 1, "from", x0, y0)


# name: (sheet, seed point inside the piece, box the piece must stay in), all in the sheet's own 1152x864 pixels
LOUNGE, KITCHEN = "props-lounge-furniture-transparent.png", "props-kitchen-transparent.png"
FURNITURE = {
    "sofa-back": (LOUNGE, (288, 505), (238, 440, 395, 556)), "sofa-front": (LOUNGE, (317, 605), (238, 556, 395, 670)),
    "coffee-table": (LOUNGE, (396, 570), (339, 520, 456, 620)), "armchair": (LOUNGE, (461, 519), (410, 465, 510, 566)),
    "table-large": (LOUNGE, (555, 415), (493, 378, 622, 495)), "table-pair": (LOUNGE, (677, 470), (620, 430, 745, 550)),
    "table-small": (LOUNGE, (543, 550), (493, 528, 595, 615)),
    "beanbag-orange": (LOUNGE, (627, 627), (582, 583, 672, 667)), "beanbag-teal": (LOUNGE, (709, 663), (661, 621, 755, 708)),
    "kitchen-units": (KITCHEN, (470, 320), (366, 195, 818, 442)), "kitchen-shelves": (KITCHEN, (660, 190), (610, 139, 717, 246)),
    "corkboard": (KITCHEN, (230, 340), (159, 249, 310, 441)), "bin": (KITCHEN, (205, 480), (181, 436, 228, 506)),
}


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
        if (where / "room-small-one-window-empty.jpeg").exists():
            cut_room(where, out, "room-small-one-window-empty.jpeg", "room-break-empty")  # UX-154: the empty break room
    if all(any((w / f).exists() for w in (folder, folder / "breakroom")) for f in (LOUNGE, KITCHEN)):
        cut_furniture(folder, out)
