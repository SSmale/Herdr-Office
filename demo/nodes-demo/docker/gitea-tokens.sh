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
exit 0
