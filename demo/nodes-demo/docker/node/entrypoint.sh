#!/bin/sh
# REPLIES (on|off) is only here so that changing it recreates the node and it re-reads its tokens.
# ALLOW = space separated user names whose public keys (in /keys/<name>.pub) may log in with full control.
# OBSERVE = same, but watch only (ND-002): their key is tied to the forced command herdr-observe-only.
# FLOOR = name of the dummy floor this node hosts; ROLES = its terminals (default "manager dev qa").
set -eu
install -d -m 700 -o herdr -g herdr /home/herdr/.ssh
: > /home/herdr/.ssh/authorized_keys
for u in ${ALLOW:-}; do cat "/keys/$u.pub" >> /home/herdr/.ssh/authorized_keys; done
for u in ${OBSERVE:-}; do
  printf 'command="/usr/local/bin/herdr-observe-only",restrict,pty %s\n' "$(cat "/keys/$u.pub")" >> /home/herdr/.ssh/authorized_keys
done
# ND-020: the human's own key (DEMO_HUMAN_KEY, key text; empty = none): full control, reachable only through the host's 127.0.0.1 ssh port.
# FA-116: a given key is kept in the humankey volume (root only) and read back when a rebuild gives none; `down -v` forgets it.
if [ -n "${HUMAN_KEY:-}" ]; then
  [ -d /humankey ] && { umask 077; printf '%s\n' "$HUMAN_KEY" > /humankey/key; }
elif [ -s /humankey/key ]; then HUMAN_KEY=$(cat /humankey/key); fi
[ -n "${HUMAN_KEY:-}" ] && printf '%s\n' "$HUMAN_KEY" >> /home/herdr/.ssh/authorized_keys
chown herdr:herdr /home/herdr/.ssh/authorized_keys; chmod 600 /home/herdr/.ssh/authorized_keys
ssh-keygen -A >/dev/null
# FA-196: a new named volume is root's; the agents' user owns these folders
for d in /home/herdr/work /home/herdr/factory-src; do [ ! -d $d ] || chown herdr:herdr $d; done
# Repo: the floor's repo (same name as the floor) from Gitea into /home/herdr/work/<floor>, which is also the cwd of the
# floor's terminals. Done in the background (retry until Gitea has the repo); a restart pulls instead of cloning.
# Tokens (ND-014, ND-017): /tokens is this node's own volume (root only), written by gitea-tokens: "read" always, "write" only if the
# floor has REPLIES=on. They are copied to /etc/herdr-tokens (root only): the agent user and its tools cannot read them; only
# agent-git (root, via sudo) and the poller (root) use them.
install -d -m 700 /etc/herdr-tokens
for k in read write $(ls /tokens 2>/dev/null | grep -E '^[a-z0-9][a-z0-9_]*-[a-z]+$'); do  # FA-144: also one file per <floor>-<role> account
  : > /etc/herdr-tokens/$k; chmod 600 /etc/herdr-tokens/$k
  if [ -s /tokens/$k ]; then cat /tokens/$k > /etc/herdr-tokens/$k; fi
done
printf '%s' "${FLOOR:-}" > /etc/herdr-tokens/floor
# ND-021: the floor's Gitea repo path <owner>/<name> (compose DEMO_REPO_<FLOOR>, default factory/<floor>): root-only node config, validated here
# and again by agent-git; nothing the agent controls (argument, environment, checkout config) can change it.
REPO_PATH=${REPO_PATH:-factory/${FLOOR:-}}
printf '%s' "$REPO_PATH" | grep -Eq '^[a-z0-9_-]+/[a-z0-9_-]+$' || { echo "bad repo path '$REPO_PATH' (want owner/name)" >&2; [ -z "${FLOOR:-}" ] || exit 1; }
printf '%s' "$REPO_PATH" > /etc/herdr-tokens/repo; chmod 600 /etc/herdr-tokens/repo
# Repo: the floor's repo (same name as the floor) from Gitea into /home/herdr/work/<floor>, which is also the cwd of the
# floor's terminals. Done in the background (retry until Gitea has the repo); a restart refreshes instead of cloning.
if [ -n "${FLOOR:-}" ]; then
  W=/home/herdr/work/$FLOOR
  install -d -o herdr -g herdr "$W"
  (
    # ready = cloned/refreshed AND the seed branch "change" (made by gitea-init after the repo) is fetched, so the clone never predates it
    # ND-021: a checkout that already exists (old volume) gets its origin pointed at the configured repo (plain config, as the agent user)
    [ -d "$W/.git" ] && su herdr -c "git -C $W remote set-url origin http://gitea:3000/$REPO_PATH.git" >/dev/null 2>&1
    until agent-git clone >/dev/null 2>&1 && su herdr -c "git -C $W rev-parse -q --verify refs/remotes/origin/change >/dev/null"; do
      echo "waiting for gitea repo $FLOOR (and its change branch)"; sleep 3
    done
    who=$(agent-git reply-info | cut -f2); [ "$(agent-git reply-info | cut -f1)" = on ] || who=agent-$FLOOR
    su herdr -c "git -C $W config user.name '$who' && git -C $W config user.email '$who@example.com' && git -C $W merge -q --ff-only @{u}" >/dev/null 2>&1 || true
    echo "repo $FLOOR ready in $W"
  ) &
fi
# Floor: one terminal per role, named <floor>-<role>, started through hc (skipped if it already lives).
if [ -n "${FLOOR:-}" ]; then
  # ANTHROPIC_API_KEY (optional) goes into a private file for the manager only and leaves the environment, so the
  # terminals' own processes never inherit it. Without it the file is empty and the manager is the dummy agent.
  (umask 077; printf '%s' "${ANTHROPIC_API_KEY:-}" > /home/herdr/.anthropic-key); chown herdr:herdr /home/herdr/.anthropic-key
  printf '%s' "${ANTHROPIC_BASE_URL:-}" > /home/herdr/.anthropic-base-url; chown herdr:herdr /home/herdr/.anthropic-base-url
  printf '%s' "${DEMO_AGENT_MODEL:-}" > /home/herdr/.agent-model; chown herdr:herdr /home/herdr/.agent-model
  # FA-113: the Claude OAuth token goes the same way: a private file that factory/gateway-env.sh reads for hc run agents
  (umask 077; printf '%s' "${CLAUDE_CODE_OAUTH_TOKEN:-}" > /home/herdr/.claude-oauth-token); chown herdr:herdr /home/herdr/.claude-oauth-token; chmod 600 /home/herdr/.claude-oauth-token
  unset ANTHROPIC_API_KEY ANTHROPIC_BASE_URL CLAUDE_CODE_OAUTH_TOKEN
  for r in ${ROLES:-manager dev qa}; do
    # the floor's real agents are provisioned (/home/herdr/factory-src exists): no dummy dev/qa here (the manager role is unchanged)
    # FA-158: with a login (CLAUDE_CODE_OAUTH_TOKEN or the Claude volume's credentials) dev and qa are the real agents of the node's copy of the
    # factory, started again here after every restart, once per node start and only when the terminal is missing; without a login the dummy
    # stays (its first line says DUMMY). A node with factory-src and no login has no dev/qa until you log in and restart it.
    if [ "$r" != manager ] && [ -d /home/herdr/factory-src/factory ]; then
      if [ -s /home/herdr/.claude-oauth-token ] || [ -s /home/herdr/.claude/.credentials.json ]; then
        if [ -z "${real_started:-}" ]; then
          real_started=1
          su herdr -c "for t in $FLOOR-dev $FLOOR-qa; do [ \"\$(hc get \$t 2>/dev/null | jq -r .state)\" = finished ] && hc rm \$t >/dev/null 2>&1; done; hc get $FLOOR-dev >/dev/null 2>&1 || (cd /home/herdr/factory-src && nohup sh factory/start-floor.sh $FLOOR >/home/herdr/start-floor.log 2>&1 &)"
        fi
      else echo "no Claude login: no real $FLOOR-$r (log in, then restart the node)"; fi
      continue
    fi
    prog="dummy-agent $FLOOR $r"; [ "$r" = manager ] && prog="manager-agent $FLOOR"
    prog="env AGENT_ROLE=$r $prog"  # FA-144: agent-git acts as <floor>-<role> when that account's token is there
    # ND-018: after a container restart the old terminals are still listed, finished (stopped_by_restart): remove them and start again
    su herdr -c "[ \"\$(hc get $FLOOR-$r 2>/dev/null | jq -r .state)\" = finished ] && hc rm $FLOOR-$r >/dev/null 2>&1; hc get $FLOOR-$r >/dev/null 2>&1 || hc run --bg --no-parent --cwd /home/herdr/work/$FLOOR --name $FLOOR-$r --label floor=$FLOOR --label herdr.space=$FLOOR --label herdr.tab=$r $prog >/dev/null"
    # ND-020: app labels (the human's Herdr app shows a remote terminal only with herdr.space/herdr.tab); also for terminals of an old volume
    su herdr -c "hc label $FLOOR-$r floor=$FLOOR herdr.space=$FLOOR herdr.tab=$r >/dev/null 2>&1 || true"
  done
  # ND-019: publish the floor's facts as labels on <floor>-manager (read by the web view with one `hc get`).
  su herdr -c "nohup publish-facts $FLOOR >/home/herdr/publish-facts.log 2>&1 &"
  # FA-115: poller: new Gitea issues, pull requests and comments -> manager/qa/dev terminals (number and link only). It needs the
  # Gitea read token, not a model key: it runs with the Claude token (FA-113) alone, and spends no tokens when idle.
  if [ -s /etc/herdr-tokens/read ]; then
    install -d -o herdr -g herdr /home/herdr/.poller
    # GOGC=off: Go's background GC workers crash ("lfstack.push invalid packing") under qemu amd64 on an arm64 host; the poller is tiny,
    # No GOMEMLIMIT either: it is what starts the crashing GC. The loop restarts it if it dies anyway: it remembers what it announced in .poller.
    (while :; do
      GOGC=off FLOOR=$FLOOR REPO="$REPO_PATH" ALLOWED="${COMMENTERS:-root}" GITEA_TOKEN_FILE=/etc/herdr-tokens/read poller >>/var/log/poller.log 2>&1
      sleep 5
    done) &
  fi
fi
exec /usr/sbin/sshd -D -e
