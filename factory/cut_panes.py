#!/usr/bin/env python3
"""Cuts the building's pictures and the window panes (UX-119) out of the sheet painted on magenta: 4 colours x 2 wall faces, saved as pane-<colour>-<l|r>.png.

Usage: python3 factory/cut_panes.py <design/sprites folder> [out folder]   (macOS: uses sips)
Reads window-panes-colours.jpeg, storey-large-blue.jpg, storey-large-red.jpg, roof.png (already transparent), building-foundation.jpg.
The sheet has the right wall face in the top row and the left face in the bottom row; colours run red, blue, yellow, green.
The PNGs are committed in assets/cut15 so every checkout draws them.
"""
import struct, subprocess, sys, tempfile, zlib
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
    """UX-131: roof.png is already transparent; keep the roof slab and wipe the stray dots around it (anything over 3 px from it)."""
    img = png_rows(folder / "roof.png")
    h, w = len(img), len(img[0])
    seen, best = set(), []
    for y0 in range(h):
        for x0 in range(w):
            if img[y0][x0][3] > 128 and (x0, y0) not in seen:
                seen.add((x0, y0))
                stack, part = [(x0, y0)], []
                while stack:
                    x, y = stack.pop()
                    part.append((x, y))
                    for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= q[0] < w and 0 <= q[1] < h and q not in seen and img[q[1]][q[0]][3] > 128:
                            seen.add(q)
                            stack.append(q)
                best = max(best, part, key=len)
    near = {(x + dx, y + dy) for x, y in best for dx in range(-3, 4) for dy in range(-3, 4)}
    png(out / "rooftop.png", [[px if (x, y) in near else (0, 0, 0, 0) for x, px in enumerate(row)] for y, row in enumerate(img)])
    print("rooftop", w, h)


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


# UX-133 (throwaway mockup, see docs/using.md): the new art sheets, cut quickly into assets/cut16 for `herdr-app do factory.art-demo`.
def keep_part(img, x0, x1, y0, y1, grow=16):
    """The biggest solid part inside the cell and what lies within `grow` px of its box (its glow); the stray dots outside are dropped."""
    seen, best = set(), []
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            if img[yy][xx][3] > 200 and (xx, yy) not in seen:
                seen.add((xx, yy))
                stack, part = [(xx, yy)], []
                while stack:
                    x, y = stack.pop()
                    part.append((x, y))
                    for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if x0 <= q[0] < x1 and y0 <= q[1] < y1 and q not in seen and img[q[1]][q[0]][3] > 200:
                            seen.add(q)
                            stack.append(q)
                best = max(best, part, key=len)
    bx0, bx1, by0, by1 = min(x for x, _ in best), max(x for x, _ in best), min(y for _, y in best), max(y for _, y in best)
    bx0, by0, bx1, by1 = max(x0, bx0 - grow), max(y0, by0 - grow), min(x1 - 1, bx1 + grow), min(y1 - 1, by1 + grow)
    return [[img[y][x] if img[y][x][3] > 8 else (0, 0, 0, 0) for x in range(bx0, bx1 + 1)] for y in range(by0, by1 + 1)]


def cut_sheet_grid(path, out, cols, rows_n, names):
    img = png_rows(path)
    h, w = len(img), len(img[0])
    for r in range(rows_n):
        for c in range(cols):
            piece = keep_part(img, c * w // cols, (c + 1) * w // cols, r * h // rows_n, (r + 1) * h // rows_n)
            png(out / f"{names[r]}-{'lr'[c]}.png", piece)
            print(names[r], 'lr'[c], len(piece[0]), len(piece))


def cut_remote(folder, out):
    """remote-floors.jpg: two slabs on magenta (the captions are cropped off), scaled to the storey's body and set where the storey picture has it."""
    img = pixels(folder / "remote-floors.jpg")
    for name, x0, x1 in (("remote-fine", 0, 576), ("remote-broken", 576, 1152)):
        keep = {(x, y) for y in range(0, 640) for x in range(x0, x1) if not pink(img[y][x], 130)}
        for _ in range(2):
            keep -= {(x, y) for x, y in keep if pink(img[y][x], 50) and any(p not in keep for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
        bx0, bx1, by0, by1 = min(x for x, _ in keep), max(x for x, _ in keep), min(y for _, y in keep), max(y for _, y in keep)
        sw, sh = bx1 - bx0 + 1, by1 - by0 + 1
        tw = 740  # the storey picture's body is 740 wide at art 208..947, from art 115 down
        th = round(sh * tw / sw)
        canvas = [[(0, 0, 0, 0)] * 1152 for _ in range(864)]
        for y in range(th):
            for x in range(tw):
                sx, sy = bx0 + x * sw // tw, by0 + y * sh // th
                if (sx, sy) in keep and 115 + y < 864:
                    canvas[115 + y][208 + x] = (*img[sy][sx], 255)
        png(out / f"{name}.png", canvas)
        print(name, sw, sh, "->", tw, th)


def cut_art(folder, out):
    out.mkdir(parents=True, exist_ok=True)
    cut_sheet_grid(folder / "windows.png", out, 2, 5, ["win-off", "win-blue", "win-green", "win-yellow", "win-red"])
    cut_sheet_grid(folder / "balcony-lights.png", out, 2, 3, ["lantern-green", "lantern-amber", "lantern-red"])
    cut_remote(folder, out)


if __name__ == "__main__":
    here = Path(__file__).parent
    if len(sys.argv) > 2 and sys.argv[1] == "art":  # python3 factory/cut_panes.py art <sheets folder>
        cut_art(Path(sys.argv[2]), here / "mods" / "factory" / "assets" / "cut16")
        sys.exit()
    folder, out = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else here / "mods" / "factory" / "assets" / "cut15"
    out.mkdir(parents=True, exist_ok=True)
    cut(folder / "window-panes-colours.jpeg", out)
    cut_boxes(folder, out)
    cut_roof(folder, out)
