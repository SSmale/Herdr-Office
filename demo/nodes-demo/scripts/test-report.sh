#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-015: tests who-sees-what.sh offline with a fake `docker`: checks the matrix, that revoking a key changes the next run,
# and that only read commands (cat, hc ls) are ever sent to a node.
cd "$(dirname "$0")/.."
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
cat > "$t/docker" <<'F'
#!/bin/sh
# fake: docker compose exec -T <node> <cmd...>; logs the command; answers from $T/<node>.keys
shift 3; n=$1; shift
echo "$*" >> "$T/calls"
case "$*" in
  *"/keys/"*) printf 'user1 AAAAK1\nuser2 AAAAK2\nuser3 AAAAK3\n' ;;
  "cat /home/herdr/.ssh/authorized_keys") cat "$T/$n.keys" ;;
  "su herdr -c hc ls") echo "{\"terminals\":[{\"name\":\"fl$n-manager\"},{\"name\":\"fl$n-dev\"}]}" ;;
  *) echo "UNEXPECTED $*" >> "$T/bad" ;;
esac
F
chmod +x "$t/docker"
export T=$t DOCKER="$t/docker" DEMO_NODES="n1 n2"
printf 'ssh-ed25519 AAAAK1 u\n' > "$t/n1.keys"
printf 'ssh-ed25519 AAAAK1 u\nssh-ed25519 AAAAK2 u\ncommand="/usr/local/bin/herdr-observe-only",restrict,pty ssh-ed25519 AAAAK3 u\n' > "$t/n2.keys"
fail=0
out=$(scripts/who-sees-what.sh)
want='user1    n1     fln1     control
user1    n2     fln2     control
user2    n2     fln2     control
user3    n2     fln2     observe'
echo "$out" | tail -n +2 | grep -q "user3    n2     fln2     observe" && [ "$(echo "$out" | tail -n +2)" = "$want" ] && echo "ok: matrix" || { echo "FAIL matrix:"; echo "$out"; fail=1; }
printf 'ssh-ed25519 AAAAK1 u\n' > "$t/n2.keys"   # revoke user2 and user3 on n2
out=$(scripts/who-sees-what.sh)
echo "$out" | grep -q 'user[23]' && { echo "FAIL revoke still shown"; fail=1; } || echo "ok: revoked keys vanish on the next run"
[ ! -s "$t/bad" ] && ! grep -Eq 'kill|send|rm |>|tee|sed -i|add|run' "$t/calls" && echo "ok: only read commands (cat, hc ls)" || { echo "FAIL write call:"; cat "$t/bad" "$t/calls"; fail=1; }
exit $fail
