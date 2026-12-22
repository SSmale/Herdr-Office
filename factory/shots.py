#!/usr/bin/env python3
"""Take the README screenshots from sample data: python3 factory/shots.py [name ...]
Each shot is a temporary layout whose props show one view; the layout in use is put back afterwards."""
import json, pathlib, subprocess, sys, time

REPO = pathlib.Path(__file__).resolve().parent.parent
LAYOUTS = pathlib.Path.home() / ".config/herdr-app/layouts"
ASK = "Which colour for the sign? | Gold | Navy"
SHOTS = {  # name: panel props
    "office": {"demo": True},
    "building-manager": {"demo": True, "start": "building"},
    "question": {"demo": True, "ask": ASK},
    "history": {"demo": True, "history": "building"},
    "meeting-room": {"demo": True, "start": "meeting-room"},
    "meetings": {"demo": True, "history": "building", "tab": "meetings"},
    "add-floor": {"demo": True, "adding": True},
    "gazette": {"demo": True, "gazette": True, "paper": True},
}


def app(*args):
    return subprocess.run(["herdr-app", *args], capture_output=True, text=True)


def main(names):
    base = json.loads((REPO / "factory/layouts/factory.json").read_text())
    for name in names:
        layout = json.loads(json.dumps(base))
        layout["children"][0]["content"]["props"] = {"root": str(REPO), **SHOTS[name]}
        (LAYOUTS / "shot.json").write_text(json.dumps(layout))
        app("do", "layout.switch", "--name", "main")
        app("do", "layout.switch", "--name", "shot")
        for _ in range(2):  # the first shot after a reload can be empty
            time.sleep(3)
            png = REPO / f"screenshots/{name}.png"
            app("shot", str(png))
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80", str(png), "--out", str(png.with_suffix(".jpg"))], capture_output=True)
        png.unlink()
    (LAYOUTS / "shot.json").unlink()
    app("do", "layout.switch", "--name", "main")
    app("do", "layout.switch", "--name", "factory")


if __name__ == "__main__":
    main(sys.argv[1:] or list(SHOTS))
