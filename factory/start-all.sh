#!/bin/sh
# Starts the whole building: every floor in my/floors.json, the front desk, the caretaker, the timer and the building manager.
# After a reboot: open Herdr, then run this. Anything already running is left alone.
# --restart removes every agent first (the building manager last), for a fresh start.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
hc=$HOME/.local/bin/hc
python3 -I "$factory/toolcheck.py" || true # missing tools warn, never stop
floors=$(python3 -I -c '
import json, sys
d = json.load(open(sys.argv[1]))
print(" ".join(f["id"] for f in (d.get("floors", d) if isinstance(d, dict) else d)))' "$factory/my/floors.json")
if [ "${1:-}" = --restart ]; then
  for f in $floors; do
    for n in $("$hc" ls --json | python3 -I -c '
import json, sys
print(" ".join(t["name"] for t in json.load(sys.stdin)["terminals"] if (t.get("name") or "").startswith(sys.argv[1] + "-")))' "$f"); do
      "$hc" kill "$n" >/dev/null 2>&1 || true; "$hc" rm "$n" >/dev/null 2>&1 || true
    done
  done
  for n in front-desk building-care factory-timer; do "$hc" kill "$n" >/dev/null 2>&1 || true; "$hc" rm "$n" >/dev/null 2>&1 || true; done
fi
# one floor that cannot start (e.g. no path yet) must not stop the rest
for f in $floors; do
  if "$factory/start-floor.sh" "$f" >/dev/null 2>"${TMPDIR:-/tmp}/start-floor-$f.err"; then echo "floor $f"
  else echo "floor $f: not started: $(tail -1 "${TMPDIR:-/tmp}/start-floor-$f.err")"; fi
done
[ -e "$factory/my/no-remote-control" ] || "$hc" get front-desk --json 2>/dev/null | grep -q '"state":"live"' || "$factory/start-front-desk.sh" >/dev/null # the front desk needs a claude.ai login
"$factory/start-caretaker.sh" >/dev/null
if [ "${1:-}" = --restart ]; then "$hc" kill building-manager >/dev/null 2>&1 || true; "$hc" rm building-manager >/dev/null 2>&1 || true; fi
"$hc" get building-manager --json 2>/dev/null | grep -q '"state":"live"' || "$factory/start-building-manager.sh" >/dev/null
echo "building started"
