#!/bin/sh
# ND-014: one read token per node; a write token only for nodes whose floor has replies on. Each node's token files live in its
# own volume (/t/<node>), so a node never sees another node's tokens. NODES = "node:person:replies(on|off) ...".
# A token that still works is kept (nodes already hold it); otherwise it is recreated. Tokens are never printed.
API=http://gitea:3000/api/v1
mk() { # node person kind scopes-json
  f=${TDIR:-/t}/$1/$3
  if [ -s "$f" ] && curl -fs -H "Authorization: token $(cat "$f")" $API/user >/dev/null; then echo "token $1 $3 kept"; return; fi
  # a token name can only exist once: drop an old one of the same name (its secret is lost anyway), then create it
  curl -s -o /dev/null -u "$2:toor" -X DELETE "$API/users/$2/tokens/$1-$3"
  tok=$(curl -s -u "$2:toor" -H Content-Type:application/json -d "{\"name\":\"$1-$3\",\"scopes\":$4}" "$API/users/$2/tokens" | sed -n 's/.*"sha1":"\([^"]*\)".*/\1/p')
  [ -n "$tok" ] || { echo "token $1 $3 FAILED"; return; }
  (umask 077; printf %s "$tok" > "$f"); echo "token $1 $3 created for $2"
}
for n in $NODES; do
  node=${n%%:*}; r=${n#*:}; person=${r%%:*}; rep=${r#*:}
  mk "$node" "$person" read '["read:repository","read:issue","read:user"]'
  if [ "$rep" = on ]; then
    mk "$node" "$person" write '["read:repository","write:repository","read:issue","read:user","write:issue"]'
  else
    : > "${TDIR:-/t}/$node/write"; echo "no write token for $node (replies off)"
  fi
done

# FA-144: one account and token per agent, <floor>-<role> (same names as factory/gitea_roles.py). AGENTS = "node:floor ...": for each,
# the users alpha-manager alpha-ba alpha-dev alpha-qa alpha-sec alpha-infra are created (throwaway password), added to factory/<floor>
# with the role's permission (manager, dev: write; the rest: read) and given a token in the node's own volume, /t/<node>/<user>.
# No role account may create repositories or organisations of its own (so no forks either); the manager alone creates them,
# in the floor's organisation only, through the team <floor>-managers. Run after gitea-repos.sh so the repo exists. Tokens are never printed.
# With replies off the role tokens are revoked and their files emptied. A refused account limit or team add fails the job.
ROLEPERM="manager:write dev:write ba:read qa:read sec:read infra:read"
fail=0
for a in $AGENTS; do
  node=${a%%:*}; floor=${a#*:}
  rep=on
  for n in $NODES; do [ "${n%%:*}" != "$node" ] || rep=${n##*:}; done
  for rp in $ROLEPERM; do
    role=${rp%%:*}; perm=${rp#*:}; user=$floor-$role
    curl -s -o /dev/null -u root:toor -H Content-Type:application/json -d "{\"username\":\"$user\",\"email\":\"$user@demo.invalid\",\"password\":\"toor\",\"must_change_password\":false}" $API/admin/users
    lim="{\"login_name\":\"$user\",\"source_id\":0,\"max_repo_creation\":0,\"allow_create_organization\":false}"
    code=$(curl -s -o /dev/null -w '%{http_code}' -u root:toor -H Content-Type:application/json -X PATCH -d "$lim" $API/admin/users/$user)
    echo "limits $user: $code"
    [ "$code" = 200 ] || fail=1
    curl -s -o /dev/null -u root:toor -H Content-Type:application/json -X PUT -d "{\"permission\":\"$perm\"}" "$API/repos/factory/$floor/collaborators/$user"
    case $role in
      manager) sc='["read:repository","write:repository","read:issue","write:issue","read:user","write:organization"]' ;;
      dev|qa|sec) sc='["read:repository","write:repository","read:issue","write:issue","read:user"]' ;;
      *) sc='["read:repository","read:issue","write:issue","read:user"]' ;;
    esac
    if [ "$rep" = on ]; then mk "$node" "$user" "$user" "$sc"
    else
      code=$(curl -s -o /dev/null -w '%{http_code}' -u "$user:toor" -X DELETE "$API/users/$user/tokens/$node-$user")
      case $code in 204|404) ;; *) echo "revoke $user: $code"; fail=1 ;; esac
      : > "${TDIR:-/t}/$node/$user"; echo "no token for $user (replies off)"
    fi
  done
  curl -s -o /dev/null -u root:toor -H Content-Type:application/json -d "{\"name\":\"$floor-managers\",\"permission\":\"read\",\"can_create_org_repo\":true,\"includes_all_repositories\":false,\"units\":[\"repo.code\",\"repo.issues\",\"repo.pulls\"]}" $API/orgs/factory/teams
  team=$(curl -s -u root:toor "$API/orgs/factory/teams/search?q=$floor-managers" | sed -n 's/.*"data":\[{"id":\([0-9]*\).*/\1/p')
  code=$(curl -s -o /dev/null -w '%{http_code}' -u root:toor -X PUT $API/teams/$team/members/$floor-manager)
  echo "team $floor-managers: $code"
  [ "$code" = 204 ] || fail=1
done
exit $fail
