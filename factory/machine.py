#!/usr/bin/env python3
"""Watches this Mac for the factory: disk, load and Docker's disk use. Writes factory/state/machine.json for the panel
and tells the caretaker (building-care) when something is wrong. It only measures: it never deletes or stops anything.
"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
OUT = FACTORY / "state" / "machine.json"
HC = os.path.expanduser("~/.local/bin/hc")


GO_CACHE_LIMIT = 15  # GB
HISTORY = FACTORY / "state" / "machine-history.jsonl"  # one line per measurement, to see what grows


def go_cache_gb():
    path = Path.home() / "Library" / "Caches" / "go-build"
    try:
        out = subprocess.run(["du", "-sk", str(path)], capture_output=True, text=True, timeout=600)
        return int(out.stdout.split()[0]) / 1e6
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0


# what macOS says it can make room for, which counts what it would purge (snapshots, iCloud copies); as Storage shows
AVAILABLE = ('ObjC.import("Foundation"); const v = Ref(); $.NSURL.fileURLWithPath("/System/Volumes/Data")'
             '.getResourceValueForKeyError(v, $.NSURLVolumeAvailableCapacityForImportantUsageKey, null); String(ObjC.unwrap(v[0]))')


def available_bytes():
    try:
        out = subprocess.run(["osascript", "-l", "JavaScript", "-e", AVAILABLE], capture_output=True, text=True, timeout=60)
        return int(out.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def space(total, empty, available):
    """Percent used and GB free, by the macOS figure when there is one."""
    free = available or empty
    return round(100 * (total - free) / total), round(free / 1e9)


def problems(disk_used, load, cores, go_cache_gb=0):
    found = []
    if disk_used >= 90:
        found.append(f"disk {disk_used:.0f}% full")
    if load > 2 * cores:
        found.append(f"load {load:.0f} on {cores} cores")
    if go_cache_gb > GO_CACHE_LIMIT:
        found.append(f"go-cache {go_cache_gb:.0f} GB")
    return found


def due(found, told, now, every=6 * 3600):
    """The problems not already reported in the last few hours. told: kind to when."""
    return [p for p in found if p.split()[0] not in told or now - told[p.split()[0]] >= every]


def ready():
    """Up for over a minute: a message to an agent still starting is lost."""
    got = subprocess.run([HC, "get", "building-care", "--json"], capture_output=True, text=True)
    if got.returncode or (json.loads(got.stdout).get("status") or {}).get("state") == "blocked":
        return False  # Enter would answer the prompt it is showing
    return time.time() - json.loads(got.stdout).get("created_ms", 0) / 1000 >= 60


def main():
    try:
        told = json.loads(OUT.read_text()).get("told", {})
    except (OSError, ValueError):
        told = {}
    disk = shutil.disk_usage("/System/Volumes/Data")
    used, free_gb = space(disk.total, disk.free, available_bytes())
    load, cores = os.getloadavg()[1], os.cpu_count()
    try:
        docker = subprocess.run(["docker", "system", "df", "--format", "{{.Type}}: {{.Size}}, {{.Reclaimable}} reclaimable"],
                                capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
    except (OSError, subprocess.TimeoutExpired):
        docker = []
    cache = go_cache_gb()
    found, now = problems(used, load, cores, cache), time.time()
    new = due(found, told, now)
    if new and ready() and subprocess.run([HC, "send", "building-care", f"MACHINE {'; '.join(new)}"], capture_output=True).returncode == 0:
        told.update({p.split()[0]: now for p in new})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"disk_used": used, "disk_free_gb": free_gb, "load": round(load),
                               "cores": cores, "go_cache_gb": round(cache), "problems": found, "docker": docker, "told": told}) + "\n")
    with HISTORY.open("a") as log:
        log.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "disk_free_gb": free_gb, "disk_empty_gb": round(disk.free / 1e9),
                              "go_cache_gb": round(cache, 1), "docker": docker}) + "\n")


if __name__ == "__main__":
    main()
