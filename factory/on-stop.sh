#!/bin/sh
# Stop hook. Agents report with report.py, which costs the manager nothing. Only an agent that stopped
# without reporting is passed to the manager to read.
[ -n "${HC_TERMINAL_ID:-}" ] || exit 0
hc=$HOME/.local/bin/hc
name=$("$hc" get "$HC_TERMINAL_ID" --json 2>/dev/null | python3 -I -c '
import json, sys
d = json.load(sys.stdin)
if d["labels"].get("reported") != "1":
    print(d.get("name") or "")
' 2>/dev/null)
case $name in
  "" | *-manager) exit 0 ;;
esac
python3 -I "$(dirname "$0")/say.py" "${name%-*}-manager" "TRIAGE $name" >/dev/null 2>&1 || true
