#!/bin/sh
# ND-014: one read token per node; a write token only for nodes whose floor has replies on. Each node's token files live in its
# own volume (/t/<node>), so a node never sees another node's tokens. NODES = "node:person:replies(on|off) ...".
# A token that still works is kept (nodes already hold it); otherwise it is recreated. Tokens are never printed.
API=http://gitea:3000/api/v1
mk() { # node person kind scopes-json
  f=/t/$1/$3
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
    : > "/t/$node/write"; echo "no write token for $node (replies off)"
  fi
done

# FA-144: one account and token per agent, <floor>-<role> (same names as factory/gitea_roles.py). AGENTS = "node:floor ...": for each,
# the users alpha-manager alpha-ba alpha-dev alpha-qa alpha-sec alpha-infra are created (throwaway password), added to factory/<floor>
# with the role's permission (manager, dev: write; the rest: read) and given a token in the node's own volume, /t/<node>/<user>.
# Only the manager's token may create repositories/organisations. Run after gitea-repos.sh so the repo exists. Tokens are never printed.
ROLEPERM="manager:write dev:write ba:read qa:read sec:read infra:read"
for a in $AGENTS; do
  node=${a%%:*}; floor=${a#*:}
  for rp in $ROLEPERM; do
    role=${rp%%:*}; perm=${rp#*:}; user=$floor-$role
    curl -s -o /dev/null -u root:toor -H Content-Type:application/json -d "{\"username\":\"$user\",\"email\":\"$user@demo.invalid\",\"password\":\"toor\",\"must_change_password\":false}" $API/admin/users
    curl -s -o /dev/null -u root:toor -H Content-Type:application/json -X PUT -d "{\"permission\":\"$perm\"}" "$API/repos/factory/$floor/collaborators/$user"
    case $role in
      manager) sc='["read:repository","write:repository","read:issue","write:issue","read:user","write:organization"]' ;;
      dev|qa|sec) sc='["read:repository","write:repository","read:issue","write:issue","read:user"]' ;;
      *) sc='["read:repository","read:issue","write:issue","read:user"]' ;;
    esac
    mk "$node" "$user" "$user" "$sc"
  done
done
exit 0
