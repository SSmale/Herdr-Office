# Draft upstream request: mute "finished" notifications for one terminal

Draft only. Not sent. Ticket: [FA-119](tickets/FA-119.md).

## Problem
A terminal that only runs `hc attach <address>` mirrors a remote agent's Claude Code screen. The host's screen detection then reports that shell as `agent: claude-code`, and it raises "Claude Code finished, ~ / sh" when the mirrored agent goes done while unseen. The shell is a viewer, not an agent.

## Evidence
`hc get <terminal>` on such a shell shows `status: {app: "claude-code", state: "done"}`, `reported: true`, with `labels.attach` set. `hc ls --all` lists several of them. Labels and names do not feed the detection, and `hc run` has no switch for it.

## Request
A per-terminal setting that stops agent detection and its notifications, for example `hc run --no-detect`, `hc label <id> notify=off`, or a `hc set <id> mute`. Real agents keep their pop-ups.

## Until then
The pop-up is accepted. The alternative (peeking over the panel's `terminal.peek` instead of a live attach shell) loses the live tab.
