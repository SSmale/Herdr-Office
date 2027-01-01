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
  "") exit 0 ;;
  *-manager) # a manager that stops with one of the human's messages still unanswered would sit idle unseen: the building manager is told
    # Only the human's messages from the last day: agents' messages (-agent-) and old ones left open are not news.
    floor=${name%-manager}
    dir=$(dirname "$0")/inbox/$floor
    [ -n "$(find "$dir" -name '*.md' ! -name '*-agent-*' -mtime -1 -exec grep -l '^status: new' {} + 2>/dev/null | head -1)" ] || exit 0
    python3 -I "$(dirname "$0")/say.py" building-manager "TRIAGE $name: stopped without reporting, and a message of the human's in factory/inbox/$floor is still unanswered" >/dev/null 2>&1 || true
    exit 0 ;;
esac
python3 -I "$(dirname "$0")/say.py" "${name%-*}-manager" "TRIAGE $name" >/dev/null 2>&1 || true
