#!/bin/sh
# ND-021: make sure every floor's repo exists as <owner>/<name> (REPOS = "alpha:factory/alpha:person1 beta:factory/beta:person1,person2 ...":
# floor:path:writers), idempotent, never overwrites content: owner (organization) if missing, repo with an initial main if missing,
# private, branch change (from main) if missing, main protected (push and merge only by root), collaborators with write. No pull request is seeded.
A="curl -s -o /dev/null -w %{http_code} -u root:toor -H Content-Type:application/json"
API=http://gitea:3000/api/v1
for spec in $REPOS; do
  floor=${spec%%:*}; rest=${spec#*:}; path=${rest%%:*}; writers=${rest#*:}
  case "$path" in */*) ;; *) echo "bad repo path $path"; continue ;; esac
  o=${path%/*}; r=${path#*/}
  [ "$(printf %s "$path" | grep -Ec '^[a-z0-9_-]+/[a-z0-9_-]+$')" = 1 ] || { echo "bad repo path $path"; continue; }
  if [ "$($A $API/users/$o)" = 404 ]; then echo "owner $o: $($A $API/orgs -d "{\"username\":\"$o\",\"visibility\":\"private\"}")"; fi
  if [ "$($A $API/repos/$o/$r)" = 404 ]; then
    echo "repo $path created: $($A $API/admin/users/$o/repos -d "{\"name\":\"$r\",\"auto_init\":true,\"private\":true,\"readme\":\"Default\",\"default_branch\":\"main\"}")"
  fi
  $A $API/repos/$o/$r -X PATCH -d '{"private":true}' >/dev/null; echo "private $path"
  if [ "$($A $API/repos/$o/$r/branches/change)" = 404 ]; then
    echo "branch change on $path: $($A $API/repos/$o/$r/branches -d '{"new_branch_name":"change","old_branch_name":"main"}')"
  fi
  # main: push only by root, MERGE only by root (ND-022: without a merge whitelist anyone with write, i.e. the agent's token, could merge a pull request)
  prot='{"branch_name":"main","enable_push":true,"enable_push_whitelist":true,"push_whitelist_usernames":["root"],"enable_merge_whitelist":true,"merge_whitelist_usernames":["root"],"required_approvals":0}'
  if [ "$($A $API/repos/$o/$r/branch_protections/main)" = 404 ]; then
    echo "protect main on $path: $($A $API/repos/$o/$r/branch_protections -d "$prot")"
  else
    echo "protection of main on $path updated: $($A $API/repos/$o/$r/branch_protections/main -X PATCH -d "$prot")"
  fi
  for p in $(echo "$writers" | tr ',' ' '); do
    echo "collaborator $p on $path: $($A $API/repos/$o/$r/collaborators/$p -X PUT -d '{"permission":"write"}')"
  done
done
exit 0
