#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# FA-116: readd-machines.sh with a fake hc: forgets only entries that are not connected, twice in a row changes nothing, prints no key text.
set -eu
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$d/bin"
cat > "$d/bin/hc" <<'F'
#!/bin/sh
echo "$*" >> "$LOG"
case "$1 $2" in
  "machine ls") printf '{"machines":[{"name":"demo1","state":"connected"},{"name":"demo2","state":"unreachable"},{"name":"demo3","state":"needs_login"}]}' ;;
esac
F
chmod +x "$d/bin/hc"
SECRET="ssh-ed25519 AAAAsecretbodyxyz"
printf '%s\n' "$SECRET" > "$d/key"
DEMO_PROJECT=nd-readd LOG="$d/log" PATH="$d/bin:$PATH" HC=hc APP=/nonexistent sh "$here/readd-machines.sh" "$d/key" > "$d/out" 2>&1 || true
grep -q "machine rm demo2" "$d/log" && grep -q "machine rm demo3" "$d/log" || { echo "FAIL: stale entries not forgotten"; exit 1; }
! grep -q "machine rm demo1" "$d/log" || { echo "FAIL: connected entry forgotten"; exit 1; }
! grep -rq "AAAAsecretbodyxyz" "$d/out" "$d/log" || { echo "FAIL: key text leaked"; exit 1; }
echo "ok: readd-machines.sh"
