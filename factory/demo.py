#!/usr/bin/env python3
"""Starts a floor's app on this machine with made-up data so you can try it, and opens it.

A floor with `"demo": {"url": ..., "script": ...}` has the button. The script is yours (factory/my/demo/), runs in
the floor's checkout and stays in the foreground; a line it prints as `NOTE: ...` is shown in the panel.
State and log: factory/state/demo/<floor>.json and .log.

    demo.py start|stop <floor>
"""
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def listening(url):
    parts = urlsplit(url)
    try:
        with socket.create_connection((parts.hostname, parts.port or 80), timeout=1):
            return True
    except OSError:
        return False


def answering(url):
    """True once something replies over HTTP, whatever the status."""
    try:
        urllib.request.urlopen(url, timeout=3).close()
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False
    return True


class Demo:
    def __init__(self, root, floor, opener=("open",), wait=900):
        self.root, self.floor, self.wait = Path(root), floor, wait
        self.url = floor["demo"]["url"]
        folder = self.root / "factory/state/demo"
        folder.mkdir(parents=True, exist_ok=True)
        self.state, self.log = folder / f"{floor['id']}.json", folder / f"{floor['id']}.log"
        self.opener = list(opener)  # the command that is given the address
        self.child = None

    def open(self):
        subprocess.run([*self.opener, self.url])

    def read(self):
        try:
            return json.loads(self.state.read_text())
        except (OSError, ValueError):
            return {}

    def write(self, status, **more):
        new = self.state.with_suffix(".tmp")
        new.write_text(json.dumps({**self.read(), "status": status, "url": self.url, **more}))
        new.replace(self.state)

    def running(self):
        """The process group of a demo that is still alive, else None."""
        pid = self.read().get("pid")
        if not pid:
            return None
        if self.child and self.child.pid == pid:
            self.child.poll()  # reap our own, or it still looks alive
        command = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
        return pid if "demo.py" in command else None  # the number may be someone else's after a restart

    def start(self):
        if self.running():
            if self.read().get("status") != "up":
                return f"Still starting. The log: {self.log}"
            self.open()
            return f"Opened {self.url}"
        if listening(self.url):
            return f"Not started: {self.url} is already in use by something else"
        self.state.unlink(missing_ok=True)
        with self.log.open("w") as log:
            self.child = subprocess.Popen(
                [sys.executable, "-I", str(Path(__file__).resolve()), "run", str(self.root), json.dumps(self.floor), str(self.wait), *self.opener],
                stdin=subprocess.PIPE, stdout=log, stderr=log, start_new_session=True,
            )
        self.write("starting", pid=self.child.pid, note="")
        self.child.stdin.close()  # it waits for this, so its own writes come after ours
        return f"Starting the demo; it opens when ready (the first time can take minutes). Log: {self.log}"

    def run(self):
        """The detached half: runs the script, says when it answers, and stays while it runs."""
        script = self.root / self.floor["demo"]["script"]
        app = subprocess.Popen(["/bin/bash", str(script)], cwd=self.floor["path"], stdin=subprocess.DEVNULL)
        ends = time.time() + self.wait
        while app.poll() is None and not answering(self.url):
            if time.time() > ends:
                self.write("failed")
                print(f"nothing answered at {self.url} after {self.wait}s", flush=True)
                os.killpg(os.getpgrp(), signal.SIGTERM)
            time.sleep(1)
        if app.poll() is None:
            self.write("up", note=self.note())
            self.open()
            while app.poll() is None:
                time.sleep(2)
                if self.note() != self.read().get("note"):
                    self.write("up", note=self.note())
        self.write("failed" if app.returncode else "stopped")

    def note(self):
        lines = self.log.read_text(errors="replace").splitlines()
        return "\n".join(line[len("NOTE: "):] for line in lines if line.startswith("NOTE: "))

    def stop(self):
        pid = self.running()
        if pid:
            try:
                os.killpg(pid, signal.SIGTERM)
                for _ in range(50):
                    if self.running() is None and not listening(self.url):
                        break
                    time.sleep(0.1)
                else:
                    os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if self.state.exists():
            self.write("stopped")
        return "Demo stopped"


def main(args):
    if args[0] == "run":
        root, floor, wait, *opener = args[1:]
        sys.stdin.read()
        return Demo(root, json.loads(floor), opener=opener, wait=int(wait)).run()
    command, floor_id = args
    floors = json.loads((ROOT / "factory/my/floors.json").read_text())["floors"]
    floor = next((f for f in floors if f["id"] == floor_id), None)
    if not floor or not floor.get("demo"):
        sys.exit(f"{floor_id} has no demo set up (factory/my/floors.json)")
    demo = Demo(ROOT, floor)
    print(demo.start() if command == "start" else demo.stop())


if __name__ == "__main__":
    main(sys.argv[1:])
