#!/bin/sh
# NAME = this person (key /keys/NAME); NODES = "node1 node2" they may reach.
set -eu
rm -rf /h/.config /h/.local /h/.ssh /tmp/xdg
export DISPLAY=:1 XDG_RUNTIME_DIR=/tmp/xdg; mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
 mkdir -p /h/.ssh && chmod 700 /h/.ssh
cp "/keys/$NAME" /h/.ssh/id && chmod 600 /h/.ssh/id
SSH="ssh -i /h/.ssh/id -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5"
# Nodes may start sshd after we do: wait until each accepts a login, then add it (retry until hc accepts).
for n in $NODES; do
  until $SSH "herdr@$n" 'echo ok' >/dev/null 2>/tmp/add.err; do
    echo "waiting for sshd on $n: $(tail -1 /tmp/add.err)"; sleep 2
  done
  until hc machine add --name "$n" --install --via "$SSH herdr@$n" >/dev/null 2>/tmp/add.err; do
    echo "hc machine add $n failed, retrying: $(cat /tmp/add.err)"; sleep 2
  done
  echo "machine $n added"
done
# ND-018: reconcile in the background every ~10 s over CANDIDATES (default: every node): a node whose ssh now works and is
# missing from `hc machine ls` is added; one in the list whose ssh answers "Permission denied" (key revoked) is removed; one that
# is listed but not connected while ssh works (node restarted) is logged in again. An unreachable node is left alone. Quiet if nothing changed.
reconcile() {
  for n in ${CANDIDATES:-$NODES}; do
    st=$(hc machine ls --json 2>/dev/null | jq -r --arg n "$n" '.machines[]|select(.name==$n)|.state' 2>/dev/null || true)
    if $SSH "herdr@$n" 'echo ok' >/dev/null 2>/tmp/rc.err; then
      if [ -z "$st" ]; then
        hc machine add --name "$n" --install --via "$SSH herdr@$n" >/dev/null 2>/tmp/rc.err && echo "reconcile: machine $n added" || echo "reconcile: add $n failed: $(cat /tmp/rc.err)"
      elif [ "$st" != connected ]; then
        if hc machine login "$n" >/dev/null 2>/tmp/rc.err; then echo "reconcile: machine $n was $st, logged in again"
        else # login needs a person (e.g. the node was recreated, a different core answers): forget it, the next round adds it again
          hc machine rm "$n" >/dev/null 2>&1 && echo "reconcile: machine $n was $st and login failed, removed to add it again"
        fi
      fi
    elif [ -n "$st" ] && grep -q "Permission denied" /tmp/rc.err; then
      hc machine rm "$n" >/dev/null 2>&1 && echo "reconcile: machine $n removed (key no longer accepted)"
    fi
  done
}
Xvfb :1 -screen 0 1280x800x24 -nolisten tcp &
sleep 1
# FA-187: nodes share this container's default network, so nothing listens there; the published ports arrive on the desk network.
DESK=$(getent ahostsv4 desk | awk 'NR==1{print $1}')
[ -n "$DESK" ] || { echo "no desk network address" >&2; exit 1; }
x11vnc -display :1 -forever -shared -passwdfile /keys/vnc -quiet -localhost -rfbport 5900 &
websockify --web /usr/share/novnc "$DESK:6080" localhost:5900 &
dbus-run-session -- herdr-app &
app=$!
(while sleep 10; do reconcile; done) &
# Go must be 1.20: 1.21+ crashes in netpoll under qemu amd64 on arm64 and sometimes dies. This shell supervises it:
# restart whenever it is gone. The container ends (and restarts) if herdr-app ends.
web=""
while kill -0 "$app" 2>/dev/null; do
  if [ -e /tmp/web-stopped ]; then # scripts/web-stop.sh: stay down until scripts/web-start.sh (or demo.sh) removes the flag
    if kill -0 "$web" 2>/dev/null; then echo "stopping nodesweb"; kill "$web"; wait "$web" 2>/dev/null; fi
  elif ! kill -0 "$web" 2>/dev/null; then
    echo "starting nodesweb"; nodesweb "$DESK:8080" & web=$!
  fi
  sleep 1
done
