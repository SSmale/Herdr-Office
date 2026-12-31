#!/bin/sh
# FA-144: run on a node as herdr by provision-agents.sh, the role account's token on stdin:  node-role.sh <floor> <role>
# git and tea of an agent with AGENT_ROLE=<role> (set by factory/gateway-env.sh) then act as <floor>-<role>; without one they keep
# the person's login. Attribution only: every agent of a node is one Unix user and can read every role's file (see FA-194).
set -eu
PATH=$HOME/.local/bin:$PATH
user=$1-$2
dir=$HOME/.gitea-roles/$2
token=$(cat)
[ -n "$token" ] || { rm -rf "$dir"; exit 0; }
umask 077
mkdir -p "$dir"
printf '%s' "$user" > "$dir/account"
printf '%s' "$user@demo.invalid" > "$dir/email"
printf 'http://%s:%s@gitea:3000\n' "$user" "$token" > "$dir/git-credentials"
rm -f "$dir/tea/config.yml"
XDG_CONFIG_HOME=$dir tea login add --name factory --url http://gitea:3000 --token "$token" >/dev/null
git config --global credential.helper '!f() { r=$HOME/.gitea-roles/${AGENT_ROLE:-none}/git-credentials; [ -s "$r" ] || r=$HOME/.git-credentials; git credential-store --file "$r" "$1"; }; f'
