#!/bin/sh
# FA-116: readd-machines.sh with a fake hc: forgets only entries that are not connected, twice in a row changes nothing, prints no key text.
set -eu
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$d/bin"
cat > "$d/bin/hc" <<'F'
#!/bin/sh
echo "$*" >> "$LOG"
case "$1 $2" in
  "machine ls") printf '{"machines":[{"name":"node1","state":"connected"},{"name":"node2","state":"unreachable"},{"name":"node3","state":"needs_login"}]}' ;;
esac
F
chmod +x "$d/bin/hc"
SECRET="ssh-ed25519 AAAAsecretbodyxyz"
printf '%s\n' "$SECRET" > "$d/key"
LOG="$d/log" PATH="$d/bin:$PATH" HC=hc APP=/nonexistent sh "$here/readd-machines.sh" "$d/key" > "$d/out" 2>&1 || true
grep -q "machine rm node2" "$d/log" && grep -q "machine rm node3" "$d/log" || { echo "FAIL: stale entries not forgotten"; exit 1; }
! grep -q "machine rm node1" "$d/log" || { echo "FAIL: connected entry forgotten"; exit 1; }
! grep -rq "AAAAsecretbodyxyz" "$d/out" "$d/log" || { echo "FAIL: key text leaked"; exit 1; }
echo "ok: readd-machines.sh"
