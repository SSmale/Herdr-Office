#!/bin/sh
# Runs a floor's agent with that floor's own GitHub token and SSH deploy key (GIT_SSH_COMMAND), inside the agent's terminal (hc run does not pass the
# caller's environment on, and a token in the arguments would show in ps and in herdr's saved launch command).
#   gh-env.sh <floor id> [--merge] claude ...      --merge: the manager, who gets the floor's `merge_token` when it resolves
# Floor without gh_token: runs the command unchanged. With one: GH_CONFIG_DIR is an empty folder, so gh cannot use
# the human's login; GH_TOKEN is the token, or unset when it did not resolve (ghtoken.py prints the warning).
set -u
factory=$(cd "$(dirname "$0")" && pwd)
floor=$1
shift
merge=
if [ "${1:-}" = --merge ]; then merge=$1; shift; fi
if [ -n "$(python3 -I "$factory/ghtoken.py" --has "$floor")" ]; then
  mkdir -p "$factory/state/$floor/no-gh"
  GH_CONFIG_DIR=$factory/state/$floor/no-gh
  export GH_CONFIG_DIR
  unset GH_TOKEN GITHUB_TOKEN
  if token=$(python3 -I "$factory/ghtoken.py" "$floor") && [ -n "$token" ]; then GH_TOKEN=$token; export GH_TOKEN; fi
  if [ -n "$merge" ] && token=$(python3 -I "$factory/ghtoken.py" --merge "$floor") && [ -n "$token" ]; then GH_TOKEN=$token; export GH_TOKEN; fi
  unset token
fi
if [ -n "$(python3 -I "$factory/sshkey.py" --has "$floor")" ]; then
  GIT_SSH_COMMAND=$(python3 -I "$factory/sshkey.py" "$floor") && export GIT_SSH_COMMAND
fi
exec "$@"
