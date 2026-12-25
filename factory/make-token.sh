#!/bin/sh
# make-token.sh <service> <floor>: the one way a floor credential is made. Run it from your own shell, never from an agent.
#   service: gitlab | cloudflare | github
# Opens the provider's prefilled token page, takes the token on a hidden prompt (never echoed, never in argv or logs),
# stores it in the macOS keychain as herdr-<service>-<floor> and in 1Password under the same name, and prints only the names.
# The interface <service> <floor> is fixed: Terraform can later replace the "make the token" step (create it, same stores)
# with no caller change. This replaces the old glab-tokens.sh and glab-to-1password.sh.
set -eu

# One table: service | page that makes the token | scopes to tick
page_for() {
    case "$1" in
        gitlab) echo "https://gitlab.com/-/user_settings/personal_access_tokens?name=herdr-gitlab-$2&scopes=api,read_repository,write_repository" ;;
        cloudflare) echo "https://dash.cloudflare.com/profile/api-tokens" ;;
        github) echo "https://github.com/settings/personal-access-tokens/new" ;;
        *) return 1 ;;
    esac
}
scopes_for() {
    case "$1" in
        gitlab) echo "api, read_repository, write_repository" ;;
        cloudflare) echo "Zone:Read, Zone:Edit, DNS:Edit, Zone Rulesets:Edit, Bot Management:Edit, Single Redirect/Transform rules:Edit, Account:Read" ;;
        github) echo "Contents:Read and write, Pull requests:Read and write, Issues:Read and write, Metadata:Read" ;;
    esac
}

service="${1:-}" floor="${2:-}"
[ -n "$service" ] && [ -n "$floor" ] || { echo "usage: make-token.sh <gitlab|cloudflare|github> <floor>" >&2; exit 2; }
url=$(page_for "$service" "$floor") || { echo "unknown service: $service (gitlab, cloudflare, github)" >&2; exit 2; }
case "$floor" in *[!A-Za-z0-9_-]*) echo "bad floor name: $floor" >&2; exit 2 ;; esac
name="herdr-$service-$floor"

echo "Opening the page. Scopes: $(scopes_for "$service")"
open "$url"
printf 'Paste the token (hidden), then Enter: ' >&2
old=$(stty -g 2>/dev/null || true)
[ -z "$old" ] || stty -echo
IFS= read -r token || true
[ -z "$old" ] || stty "$old"
echo >&2
[ -n "$token" ] || { echo "no token given, nothing stored" >&2; exit 1; }

# keychain: the command goes in on stdin, so the value is never in argv
hex=$(printf %s "$token" | od -An -tx1 | tr -d ' \n')
printf 'add-generic-password -U -a herdr -s %s -X %s\n' "$name" "$hex" | security -i >/dev/null
# 1Password: a JSON template on stdin
printf %s "$token" | python3 -I -c '
import json, sys
print(json.dumps({"title": sys.argv[1], "category": "API_CREDENTIAL",
                  "fields": [{"id": "credential", "type": "CONCEALED", "label": "credential", "value": sys.stdin.read()}]}))
' "$name" | op item create --template=/dev/stdin >/dev/null
token=""

echo "stored: keychain $name, 1Password $name"
echo "in floors.json use: \"keychain:$name\""
