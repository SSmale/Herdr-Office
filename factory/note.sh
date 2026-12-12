#!/bin/sh
# UserPromptSubmit hook of the managers: what the human types into the Claude app or a terminal is put through the
# same inbox flow as the panel's (saved, listed under Your messages, answered with report.py --re).
[ -n "${HC_TERMINAL_ID:-}" ] || exit 0
name=$("$HOME/.local/bin/hc" get "$HC_TERMINAL_ID" --json 2>/dev/null | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("name") or "")' 2>/dev/null)
case $name in *-manager) ;; *) exit 0 ;; esac
python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("prompt",""))' 2>/dev/null |
  python3 -I "$(dirname "$0")/desk.py" note "${name%-manager}" 2>/dev/null || true
