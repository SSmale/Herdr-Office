#!/bin/sh
# Runs an agent with its own forge access and nothing of the human's, inside the agent's terminal (hc run does not pass the
# caller's environment on, and a token in the arguments would show in ps and in herdr's saved launch command).
#   gh-env.sh <floor id or agent name> [--merge] claude ...      --merge: the manager, who gets the floor's `merge_token` when it resolves
# Every agent, floor or factory (building-manager, front-desk, building-care): GH_CONFIG_DIR and GLAB_CONFIG_DIR are empty folders, so
# gh and glab cannot use the human's login, and inherited tokens are removed. Then the floor's own `gh_token` / `glab_token` from
# floors.json set GH_TOKEN / GITLAB_TOKEN (ghtoken.py prints a warning and sets nothing when one does not resolve). No token: no access.
set -u
factory=$(cd "$(dirname "$0")" && pwd)
floor=$1
shift
merge=
if [ "${1:-}" = --merge ]; then merge=$1; shift; fi
mkdir -p "$factory/state/$floor/no-gh" "$factory/state/$floor/no-glab"
GH_CONFIG_DIR=$factory/state/$floor/no-gh
GLAB_CONFIG_DIR=$factory/state/$floor/no-glab
export GH_CONFIG_DIR GLAB_CONFIG_DIR
unset GH_TOKEN GITHUB_TOKEN GITLAB_TOKEN GITLAB_ACCESS_TOKEN GLAB_TOKEN
if [ -n "$(python3 -I "$factory/ghtoken.py" --has "$floor")" ]; then
  if token=$(python3 -I "$factory/ghtoken.py" "$floor") && [ -n "$token" ]; then GH_TOKEN=$token; export GH_TOKEN; fi
  if [ -n "$merge" ] && token=$(python3 -I "$factory/ghtoken.py" --merge "$floor") && [ -n "$token" ]; then GH_TOKEN=$token; export GH_TOKEN; fi
fi
if [ -n "$(python3 -I "$factory/ghtoken.py" --has-glab "$floor")" ]; then
  if token=$(python3 -I "$factory/ghtoken.py" --glab "$floor") && [ -n "$token" ]; then GITLAB_TOKEN=$token; export GITLAB_TOKEN; fi
fi
unset token
if [ -n "$(python3 -I "$factory/sshkey.py" --has "$floor")" ]; then
  GIT_SSH_COMMAND=$(python3 -I "$factory/sshkey.py" "$floor") && export GIT_SSH_COMMAND
fi
exec "$@"
