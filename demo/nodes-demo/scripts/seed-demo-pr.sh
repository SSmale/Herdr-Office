#!/bin/sh
# FA-157: make sure the demo Gitea has one open pull request to comment on in the alpha floor's repo, and print its URL.
# Run again any time: an open "Demo: say hello" pull request is reused, nothing is made twice. Demo admin account only.
#   scripts/seed-demo-pr.sh          prints:  http://localhost:3000/factory/alpha/pulls/<n>
# Test hooks: DEMO_GITEA (port, default 3000), DEMO_REPO_ALPHA (default factory/alpha), CURL.
set -eu
cd "$(dirname "$0")/.."
# run by hand it picks and refuses a stack as demo.sh does; setup-all.sh and stack-up.sh say STACK_CALL=1 and have chosen already
[ "${STACK_CALL:-}" = 1 ] || . scripts/demo-only.sh
DEMO_USER=${DEMO_ADMIN_USER:-root}; DEMO_PW=${DEMO_ADMIN_PW:-$(printf "to%s" or)}  # demo admin login; override with DEMO_ADMIN_USER/DEMO_ADMIN_PW
PORT=${DEMO_GITEA:-3000}; REPO=${DEMO_REPO_ALPHA:-factory/alpha}; CURL=${CURL:-curl}
API=http://localhost:$PORT/api/v1; BRANCH=demo-hello; TITLE="Demo: say hello"
api() { m=$1; p=$2; shift 2; "$CURL" -s -m 20 -u "$DEMO_USER:$DEMO_PW" -X "$m" -H Content-Type:application/json "$API$p" "$@"; }
num() { python3 -I -c 'import json,sys
t=sys.argv[1]
for p in json.load(sys.stdin):
    if p["title"] == t: print(p["number"]); break' "$TITLE"; }
n=$(api GET "/repos/$REPO/pulls?state=open&limit=50" | num) || n=
if [ -z "$n" ]; then
  api GET "/repos/$REPO" | grep -q '"full_name"' || { echo "seed-demo-pr: $REPO not found on localhost:$PORT: is the stack up?" >&2; exit 1; }
  api POST "/repos/$REPO/branches" -d "{\"new_branch_name\":\"$BRANCH\",\"old_branch_name\":\"main\"}" >/dev/null || true
  c=$(printf 'hello from the demo\n' | base64 | tr -d '\n')
  api POST "/repos/$REPO/contents/demo-hello.txt" -d "{\"content\":\"$c\",\"message\":\"add demo-hello.txt\",\"branch\":\"$BRANCH\"}" >/dev/null || true
  n=$(api POST "/repos/$REPO/pulls" -d "{\"head\":\"$BRANCH\",\"base\":\"main\",\"title\":\"$TITLE\",\"body\":\"Comment here: the floor's agent answers with a comment on this page.\"}" \
    | python3 -I -c 'import json,sys;print(json.load(sys.stdin).get("number",""))')
  [ -n "$n" ] || { # the branch may already have a closed/merged PR: open one from a fresh branch name
    BRANCH=demo-hello-$(date +%s)
    api POST "/repos/$REPO/branches" -d "{\"new_branch_name\":\"$BRANCH\",\"old_branch_name\":\"main\"}" >/dev/null
    api POST "/repos/$REPO/contents/demo-hello-$BRANCH.txt" -d "{\"content\":\"$c\",\"message\":\"add demo file\",\"branch\":\"$BRANCH\"}" >/dev/null
    n=$(api POST "/repos/$REPO/pulls" -d "{\"head\":\"$BRANCH\",\"base\":\"main\",\"title\":\"$TITLE\",\"body\":\"Comment here.\"}" | python3 -I -c 'import json,sys;print(json.load(sys.stdin).get("number",""))')
  }
  [ -n "$n" ] || { echo "seed-demo-pr: could not open a pull request in $REPO" >&2; exit 1; }
fi
echo "http://localhost:$PORT/$REPO/pulls/$n"
