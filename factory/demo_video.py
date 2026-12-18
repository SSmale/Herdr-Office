#!/usr/bin/env python3
"""FA-017 demo: a timelapse of the office built from real building history, slowing at health checks.

    python3 factory/demo_video.py [--days 5] [--out PATH] [--shots]

Reads state/<floor>/history/*.md (what each manager reported), picks the health-check entries, works out a clock that
runs fast between events and slowly around them, and hands the frames to demo_video.swift, which draws them and writes
an mp4 (or, when ffmpeg is on the path, only the frames are drawn and ffmpeg joins them). The file goes outside git.
`--shots` also saves a real panel screenshot with `herdr-app shot` as the opening frame, when the panel is running.
Standard library only.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 12
FAST = 3 * 3600      # simulated seconds per video second between events
SLOW = 90            # simulated seconds per video second at a health check
WINDOW = 25 * 60     # slow this long before and after a health check
HEAD = re.compile(r"^## (\d\d):(\d\d) (\S+) (\S+)")


def entries(state, days):
    out = []
    cutoff = time.time() - days * 86400
    for hist in sorted(state.glob("*/history/*.md")):
        floor, day = hist.parent.parent.name, hist.stem
        try:
            midnight = time.mktime(time.strptime(day, "%Y-%m-%d"))
        except ValueError:
            continue
        if midnight < cutoff:
            continue
        cur = None
        for line in hist.read_text().splitlines() + ["## 99:99 x x"]:
            m = HEAD.match(line)
            if m:
                if cur:
                    out.append(cur)
                h, mi = int(m.group(1)), int(m.group(2))
                cur = None if h > 23 else {"at": midnight + h * 3600 + mi * 60, "floor": floor,
                                           "role": m.group(3), "kind": m.group(4), "text": ""}
            elif cur and line.strip():
                cur["text"] += (" " if cur["text"] else "") + line.strip()
        cur = None
    for e in out:
        e["health"] = bool(re.search(r"health", e["text"], re.I)) and e["kind"] in ("done", "fix", "idle")
        e["text"] = e["text"][:110]
    return sorted(out, key=lambda e: e["at"])


def pick_health(events, want=3):
    """A few health-check events, kept at least half a day apart."""
    chosen = []
    for e in events:
        if e["health"] and all(abs(e["at"] - c["at"]) > 12 * 3600 for c in chosen):
            chosen.append(e)
    return chosen[-want:]


def clock(events, marks):
    """Simulated time for each frame: fast, slowing to SLOW near a mark."""
    t, end, times = events[0]["at"], events[-1]["at"], []
    while t < end:
        times.append(t)
        near = min((abs(t - m["at"]) for m in marks), default=1e9)
        t += SLOW if near < WINDOW else FAST / FPS * (1 if near > 3 * WINDOW else 0.25 + 0.75 * (near - WINDOW) / (2 * WINDOW))
    return times


def render(spec, out, tmp):
    swift = HERE / "demo_video.swift"
    exe = tmp / "demo_video"
    subprocess.run(["swiftc", "-O", "-o", str(exe), str(swift)], check=True, capture_output=True)
    subprocess.run([str(exe), str(spec), str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--out", default=str(Path.home() / "Movies" / "factory-office-timelapse.mp4"))
    ap.add_argument("--state", default=str(HERE / "state"), help="the factory state folder")
    ap.add_argument("--shots", action="store_true", help="open on a real panel screenshot (herdr-app shot)")
    args = ap.parse_args()
    events = entries(Path(args.state), args.days)
    if len(events) < 2:
        sys.exit("no building history found under state/")
    marks = pick_health(events)
    times = clock(events, marks)
    floors = sorted({e["floor"] for e in events})
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        title = None
        if args.shots and shutil.which("herdr-app"):
            title = tmp / "panel.png"
            subprocess.run(["herdr-app", "shot", str(title)], capture_output=True)
            title = title if title.is_file() else None
        spec = tmp / "spec.json"
        spec.write_text(json.dumps({"fps": FPS, "floors": floors, "events": events, "marks": [m["at"] for m in marks],
                                    "times": times, "title": str(title) if title else None, "ffmpeg": shutil.which("ffmpeg")}))
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        render(spec, out, tmp)
    print(f"{out}  ({len(times) / FPS:.0f}s, {len(events)} events, {len(marks)} health checks, {len(floors)} floors)")


if __name__ == "__main__":
    main()
