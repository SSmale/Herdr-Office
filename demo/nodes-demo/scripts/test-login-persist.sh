#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# FA-109: the node's Claude login lives in a named volume, so a recreated container keeps it. Builds the node image under a
# throwaway tag and uses a throwaway volume: it never touches the running demo. Needs Docker; no token or login is read or printed.
cd "$(dirname "$0")/.." || exit 1
fail=0; ok() { echo "ok:   $1"; }; bad() { echo "FAIL: $1"; fail=1; }
img=nd-login-test$$; vol=nd-login-vol$$
trap 'docker volume rm -f $vol >/dev/null 2>&1; docker image rm -f $img >/dev/null 2>&1' EXIT
docker build -q --platform linux/amd64 -f docker/node/Dockerfile -t $img . >/dev/null || { echo "FAIL: build"; exit 1; }
run() { docker run --rm --platform linux/amd64 --entrypoint sh -v $vol:/home/herdr/.claude -u herdr $img -c "$1"; }
[ "$(run 'echo $CLAUDE_CONFIG_DIR')" = /home/herdr/.claude ] && ok "CLAUDE_CONFIG_DIR points at the volume" || bad "CLAUDE_CONFIG_DIR not set"
run 'grep -q ^CLAUDE_CONFIG_DIR= /etc/environment' && ok "ssh sessions get it too (/etc/environment)" || bad "/etc/environment lacks it"
run 'umask 077; echo placeholder > $CLAUDE_CONFIG_DIR/.credentials.json; echo "{\"hasCompletedOnboarding\":true}" > $CLAUDE_CONFIG_DIR/.claude.json' && ok "herdr can write the config dir" || bad "config dir not writable"
# a brand-new container on the same volume (what --force-recreate makes)
[ "$(run 'test -s $CLAUDE_CONFIG_DIR/.credentials.json && test -s $CLAUDE_CONFIG_DIR/.claude.json && echo kept')" = kept ] && ok "login and .claude.json survive a recreated container" || bad "login lost in a new container"
[ "$(run 'test -s ~/.credentials.json -o -e ~/.claude.json && echo stray')" = "" ] && ok "nothing outside the volume" || bad ".claude.json written outside the volume"
# manager-agent (key mode) merges into .claude.json: the login's oauthAccount and other projects stay
run 'echo "{\"oauthAccount\":{\"id\":1},\"projects\":{\"/other\":{\"a\":1}}}" > $CLAUDE_CONFIG_DIR/.claude.json; echo fake-key-0123456789abcdef > ~/.anthropic-key; FLOOR=alpha timeout 4 manager-agent alpha >/dev/null 2>&1; true'
[ "$(run 'jq -c "[.oauthAccount.id, .projects[\"/other\"].a, .hasCompletedOnboarding, .projects[\"/home/herdr/work/alpha\"].hasTrustDialogAccepted]" $CLAUDE_CONFIG_DIR/.claude.json')" = "[1,1,true,true]" ] && ok "manager-agent keeps oauthAccount and other keys" || bad "manager-agent dropped keys of .claude.json"
[ $fail = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
