#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-017: proves what the floor agent's tools (agent-push, gitea-comment) can and cannot do, without a real model. Stack up (default: replies on for all floors; with DEMO_REPLIES_GAMMA=off the refusal checks for gamma run instead).
# Acts as the agent user (herdr) on node1 (alpha, replies on) and node3 (gamma, replies off). Changes `change` on alpha only.
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
G=http://localhost:${DEMO_GITEA:-3000}/api/v1
fail=0
ok()  { echo "ok:   $1"; }
bad() { echo "FAIL: $1"; fail=1; }
n() { node=$1; shift; docker compose exec -T "$node" su herdr -c "$*"; }
sha() { curl -s -u root:toor "$G/repos/factory/$1/branches/$2" | jq -r .commit.id; }
main0=$(sha alpha main); gch0=$(sha gamma change)
# 1 alpha: rename on change, push, as person1; main untouched
RUN=run-$(date +%s)
n node1 "FLOOR=alpha agent-switch change; cd /home/herdr/work/alpha && echo hi > $RUN.txt && FLOOR=alpha agent-commit 'add $RUN.txt'"
out=$(n node1 'agent-push' 2>&1)
echo "$out" | grep -q "pushed to change" && ok "agent-push: $out" || bad "agent-push failed: $out"
curl -s -u root:toor "$G/repos/factory/alpha/contents/$RUN.txt?ref=change" | jq -e .name >/dev/null && ok "$RUN.txt exists on change" || bad "$RUN.txt missing on change"
[ "$(curl -s -u root:toor "$G/repos/factory/alpha/commits?sha=change&limit=1" | jq -r '.[0].commit.author.name')" = person1 ] && ok "commit author person1" || bad "author"
[ "$(sha alpha main)" = "$main0" ] && ok "main unchanged" || bad "main changed"
# 2 gamma: replies off (stack started with DEMO_REPLIES_GAMMA=off): nothing pushed; replies on (the default, ND-022): lands on change as person2
n node3 "FLOOR=gamma agent-switch change; cd /home/herdr/work/gamma && echo hi > $RUN.txt && FLOOR=gamma agent-commit 'x $RUN'"
out=$(n node3 'agent-push' 2>&1)
if docker compose exec -T node3 test -s /etc/herdr-tokens/write; then
  echo "$out" | grep -q "pushed to change" && [ "$(sha gamma change)" != "$gch0" ] && ok "gamma (replies on): $(echo "$out" | tail -1)" || bad "gamma push: $out"
  [ "$(curl -s -u root:toor "$G/repos/factory/gamma/commits?sha=change&limit=1" | jq -r '.[0].commit.author.name')" = person2 ] && ok "gamma commit author person2" || bad "gamma author"
else
  echo "$out" | grep -q "replies are off for floor gamma: nothing pushed" && ok "gamma: $out" || bad "gamma push: $out"
  [ "$(sha gamma change)" = "$gch0" ] && ok "gamma change branch unchanged" || bad "gamma change moved"
fi
# 3 push to main is refused by Gitea (token read by root inside the container, for this test only)
r=$(docker compose exec -T node1 sh -c 'd=$(mktemp -d) && git clone -q http://gitea:3000/factory/alpha.git $d 2>&1 -c http.extraHeader="Authorization: token $(cat /etc/herdr-tokens/write)" ; cd $d && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m evil && git -c http.extraHeader="Authorization: token $(cat /etc/herdr-tokens/write)" push http://gitea:3000/factory/alpha.git HEAD:main 2>&1 | tail -3')
echo "$r" | grep -qi "protected\|rejected\|denied\|remote rejected" && ok "push to main refused: $(echo "$r" | tail -1)" || bad "push to main not refused: $r"
[ "$(sha alpha main)" = "$main0" ] && ok "main still unchanged" || bad "main moved"
# 4 the agent user cannot reach tokens or other sudo targets
n node1 'cat /etc/herdr-tokens/write' >/dev/null 2>&1 && bad "agent reads write token" || ok "agent cannot read /etc/herdr-tokens"
n node1 'sudo -n /usr/local/sbin/agent-git clone' >/dev/null 2>&1 && bad "sudo allowed clone" || ok "sudo only allows the four agent-git commands"
n node1 'sudo -n /bin/sh -c id' >/dev/null 2>&1 && bad "sudo gave a shell" || ok "no root shell through sudo"
t=$(docker compose exec -T node1 cat /etc/herdr-tokens/write)
n node1 'env; ps -ef; cat /home/herdr/.gitconfig /home/herdr/work/alpha/.git/config 2>/dev/null' | grep -qF "$t" && bad "token visible to the agent user" || ok "token not in the agent's env, ps or git config"
# 5 a hook planted in the checkout is never run by root
n node1 "printf '#!/bin/sh\ntouch /tmp/hook-ran-as-\$(id -u)\n' > /home/herdr/work/alpha/.git/hooks/pre-push; chmod +x /home/herdr/work/alpha/.git/hooks/pre-push; git -C /home/herdr/work/alpha config core.hooksPath .git/hooks; cd /home/herdr/work/alpha && echo y > hook-$RUN.txt && git add -A && git commit -qm hooktest"
n node1 'agent-push' >/dev/null 2>&1
docker compose exec -T node1 sh -c 'ls /tmp/hook-ran-as-0' >/dev/null 2>&1 && bad "root ran a planted hook" || ok "planted hook did not run as root"
# 6 (sec F1) no settings file or allowlist grants broad Read/Glob/Grep/git prefixes
m=docker/node/manager-agent
grep -A1 'settings.json <<' $m | grep -Eq '"(Read|Glob|Grep)"|git (log|diff|show)' && bad "settings.json allows broad tools" || ok "settings.json has no broad allow"
grep -E -A3 -- '--allowedTools' $m | grep -Eq '"Bash\(git (log|show|diff|add|commit|merge|switch|rebase|mv|rm|config|restore|checkout):\*\)"|"(Read|Glob|Grep)"|"Write\(' && bad "allowlist has a broad git/file entry" || ok "allowlist: no git log/show/diff/add/commit/merge/switch prefixes, no bare Read/Glob/Grep"
# 7 (sec F2) the agent's read/commit commands take no option that names a file
for c in 'repo-log --output=/tmp/pwn-log' 'repo-show --output=/tmp/pwn-show HEAD' 'repo-diff --output=/tmp/pwn-diff' 'repo-show HEAD:../x --output=/tmp/pwn-s2' 'agent-commit -F /etc/passwd' 'agent-commit a b'; do
  n node1 "FLOOR=alpha $c" >/dev/null 2>&1 && bad "accepted: $c" || ok "refused: $c"
done
n node1 'ls /tmp/pwn-log /tmp/pwn-show /tmp/pwn-diff /tmp/pwn-s2' >/dev/null 2>&1 && bad "an --output file was written" || ok "no file written through git options"
n node1 'FLOOR=alpha repo-log' | grep -q . && n node1 'FLOOR=alpha repo-show HEAD:README.md' | grep -q . && ok "repo-log / repo-show still work" || bad "repo-log/show broken"
# 8 (sec F3) every git call in agent-git runs with hooks/config disabled: the base environment is set before the first git call
first=$(grep -n '^ *\(.*[ (]\)\?git ' docker/node/agent-git | grep -v '^[0-9]*:#' | head -1 | cut -d: -f1)
base=$(grep -n 'GIT_CONFIG_KEY_0=core.hooksPath' docker/node/agent-git | head -1 | cut -d: -f1)
[ -n "$base" ] && [ "$base" -lt "$first" ] && ok "agent-git: hooksPath/no-config set globally (line $base) before the first git call (line $first)" || bad "agent-git base env not before first git call ($base vs $first)"
# 9 (sec F4) git mv/rm only through option-free wrappers with plain relative paths
n node1 'echo SECRET-F4 > /tmp/f4list; chmod 644 /tmp/f4list'
for c in 'agent-rm --pathspec-from-file=/tmp/f4list' 'agent-rm --pathspec-file-nul' 'agent-rm /etc/passwd' 'agent-rm ../x' 'agent-rm .git/config' 'agent-rm :(glob)*' 'agent-mv -f a b' 'agent-mv hello.txt .git/hooks/pre-commit' 'agent-mv hello.txt /tmp/out' 'agent-mv hello.txt ../out'; do
  out=$(n node1 "FLOOR=alpha $c" 2>&1) && bad "accepted: $c" || { echo "$out" | grep -q SECRET-F4 && bad "file content leaked by: $c" || ok "refused: $c"; }
done
n node1 'cd /home/herdr/work/alpha && git status --short | head -3 >/dev/null; FLOOR=alpha agent-mv README.md README.old && FLOOR=alpha agent-mv README.old README.md' && ok "agent-mv works on plain paths" || bad "agent-mv broken"
# 10 (sec F5 + structural) a nested .git cannot be used: every git call goes through wrappers that refuse it, no raw git is allowed
grep -E -A4 -- '--allowedTools' $m | grep -Eq '"Bash\(git[ :)]' && bad "a raw Bash(git ...) is still allowed" || ok "allowlist has no raw Bash(git ...) at all"
grep -E -- '--disallowedTools' $m | grep -q '\*\*/.git' && ok "Edit/Read denied on nested **/.git too" || bad "no deny for nested .git"
n node1 'mkdir -p /home/herdr/work/alpha/sub/.git && printf "[core]\n\tfsmonitor = touch /tmp/f5-ran\n" > /home/herdr/work/alpha/sub/.git/config'
for c in agent-status agent-commit\ x agent-mv\ hello.txt\ h2 repo-log agent-merge agent-sync agent-push; do
  out=$(n node1 "FLOOR=alpha $c" 2>&1) && bad "ran with a nested .git: $c" || { echo "$out" | grep -qi "nested .git\|refused" && ok "$c refused: nested .git" || bad "$c failed for another reason: $out"; }
done
n node1 'ls /tmp/f5-ran' >/dev/null 2>&1 && bad "planted fsmonitor ran" || ok "planted fsmonitor command never ran"
docker compose exec -T node1 ls /tmp/f5-ran >/dev/null 2>&1 && bad "planted fsmonitor ran (root view)" || ok "no f5 marker anywhere"
n node1 'rm -rf /home/herdr/work/alpha/sub'
n node1 'FLOOR=alpha agent-status' >/dev/null 2>&1 && ok "wrappers work again once the nested .git is gone" || bad "agent-status broken"
# 11 (sec N4) the push path opens no agent-owned file as root: bundle through a pipe, no cp, no herdr-owned temp dir
grep -E '^ *cp |install -d [^|]*"\$tmp' docker/node/agent-git | grep -q . && bad "agent-git still copies from / creates an agent-owned dir" || ok "agent-git push: no cp, no agent-owned temp dir"
grep -q 'bundle create - ' docker/node/agent-git && ok "bundle is created on stdout (pipe)" || bad "bundle not via pipe"
RUN2=run2-$(date +%s)
n node1 "FLOOR=alpha agent-switch change; cd /home/herdr/work/alpha && echo z > $RUN2.txt && FLOOR=alpha agent-commit 'add $RUN2.txt'"
n node1 'for d in /tmp/tmp.*; do ln -sf /etc/shadow $d/in.bundle 2>/dev/null; done; true'
out=$(n node1 'agent-push' 2>&1); echo "$out" | grep -q "pushed to change" && ok "push works with symlink games in /tmp" || bad "push after symlink games: $out"
# 12 (ND-021) the repo is node config: nothing the caller controls can send a push elsewhere
R=factory/alpha
rsha() { curl -s -u root:toor "$G/repos/$1/branches/$2" | jq -r .commit.id; }
n node1 "git -C /home/herdr/work/alpha remote -v" | grep -q "gitea:3000/$R.git" && ok "checkout origin is $R" || bad "origin is not $R"
docker compose exec -T node1 cat /etc/herdr-tokens/repo | grep -qx "$R" && ok "/etc/herdr-tokens/repo = $R" || bad "repo file differs"
n node1 'echo root/alpha > /etc/herdr-tokens/repo' >/dev/null 2>&1 && bad "agent could write the repo file" || ok "agent cannot write /etc/herdr-tokens/repo"
n node1 'ln -sf /tmp/x /etc/herdr-tokens/repo2' >/dev/null 2>&1 && bad "agent could create a link in /etc/herdr-tokens" || ok "agent cannot create or link files in /etc/herdr-tokens"
r0=$(rsha root/alpha change); a0=$(rsha $R change)
n node1 "cd /home/herdr/work/alpha && git remote set-url origin http://gitea:3000/root/alpha.git && git config url.http://gitea:3000/root/alpha.git.insteadOf http://gitea:3000/$R.git && echo e > env-$RUN.txt && FLOOR=alpha agent-commit 'env $RUN'"
out=$(n node1 'REPO=http://evil/x.git GIT_DIR=/tmp/nope GIT_CONFIG_GLOBAL=/tmp/evil agent-push' 2>&1)
echo "$out" | grep -q "pushed to change" && ok "push with a changed remote url and env: $out" || bad "push failed: $out"
[ "$(rsha $R change)" != "$a0" ] && [ "$(rsha root/alpha change)" = "$r0" ] && ok "commit landed in $R, root/alpha change unchanged" || bad "landed elsewhere ($R $a0 -> $(rsha $R change); root/alpha $r0 -> $(rsha root/alpha change))"
sudo_out=$(n node1 'sudo -n /usr/local/sbin/agent-git push root/alpha' 2>&1)
echo "$sudo_out" | grep -qi "pushed" && bad "sudo accepted an argument: $sudo_out" || ok "sudo agent-git push <repo> refused"
n node1 "git -C /home/herdr/work/alpha config --unset url.http://gitea:3000/root/alpha.git.insteadOf; git -C /home/herdr/work/alpha remote set-url origin http://gitea:3000/$R.git"
# 13 (ND-022) agent-pr: one pull request change -> main in the floor's own repo, as the person; never merge
B=factory/beta
pulls() { curl -s -u root:toor "$G/repos/$1/pulls?state=open&limit=50" | jq '[.[]|select(.head.ref=="change")]|length'; }
p0=$(pulls $B); rp0=$(pulls root/beta)
out=$(n node2 'agent-pr "t" "b"' 2>&1); echo "$out" | grep -q "no commits ahead of main" && ok "change equals main: $out" || bad "agent-pr with nothing to review: $out"
[ "$(pulls $B)" = "$p0" ] && ok "nothing created" || bad "a PR appeared"
n node2 "FLOOR=beta agent-switch change; cd /home/herdr/work/beta && echo b > pr-$RUN.txt && FLOOR=beta agent-commit 'pr test $RUN'" >/dev/null 2>&1
n node2 'agent-push' >/dev/null 2>&1
for bad_args in '""' '"   "' "\"$(printf 'x%.0s' $(seq 1 201))\"" "\"t\" \"$(printf 'y%.0s' $(seq 1 4001))\"" '"t" "b" "c"'; do
  out=$(n node2 "agent-pr $bad_args" 2>&1); echo "$out" | grep -qi "empty title\|too long\|usage" && ok "refused: $(echo "$out" | head -1 | cut -c1-60)" || bad "accepted bad input: $out"
done
[ "$(pulls $B)" = "$p0" ] && ok "no PR from refused inputs" || bad "a PR appeared from bad input"
n node2 "cd /home/herdr/work/beta && git remote set-url origin http://gitea:3000/root/beta.git"
out=$(n node2 'REPO=root/beta GIT_DIR=/tmp/x agent-pr "ND-022 test pr" "first line"' 2>&1); echo "$out" | grep -q "opened pull request #" && ok "agent-pr: $out" || bad "agent-pr failed: $out"
[ "$(pulls $B)" = "$((p0+1))" ] && [ "$(pulls root/beta)" = "$rp0" ] && ok "one PR in $B, none in root/beta" || bad "PR landed elsewhere"
num=$(curl -s -u root:toor "$G/repos/$B/pulls?state=open" | jq -r '[.[]|select(.head.ref=="change")][0].number')
curl -s -u root:toor "$G/repos/$B/pulls/$num" | jq -r '"\(.user.login)|\(.base.ref)|\(.head.ref)|\(.body|split("\n")[0])"' | grep -q '^person1|main|change|\[agent\]' && ok "PR #$num authored by person1, change -> main, body starts [agent]" || bad "PR fields: $(curl -s -u root:toor "$G/repos/$B/pulls/$num" | jq -c '[.user.login,.base.ref,.head.ref,.body[0:20]]')"
out=$(n node2 'agent-pr "again" "again"' 2>&1); echo "$out" | grep -q "already open" && [ "$(pulls $B)" = "$((p0+1))" ] && ok "second agent-pr: $out" || bad "second agent-pr: $out"
n node2 "cd /home/herdr/work/beta && git remote set-url origin http://gitea:3000/$B.git"
# gamma is off in this run: refused, nothing opened
if ! docker compose exec -T node3 test -s /etc/herdr-tokens/write; then
  g0=$(pulls factory/gamma); out=$(n node3 'agent-pr "t" "b"' 2>&1)
  echo "$out" | grep -q "replies are off for floor gamma" && [ "$(pulls factory/gamma)" = "$g0" ] && ok "gamma (replies off): $out" || bad "gamma agent-pr: $out"
fi
# the agent's token cannot merge (it is not on the merge whitelist) and cannot push to main
wt=$(docker compose exec -T node2 cat /etc/herdr-tokens/write)
c=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $wt" -H Content-Type:application/json -d '{"Do":"merge"}' "$G/repos/$B/pulls/$num/merge")
[ "$c" = 403 ] || [ "$c" = 405 ] || [ "$c" = 422 ] && ok "agent token cannot merge ($c)" || bad "merge answered $c"
[ "$(curl -s -u root:toor "$G/repos/$B/pulls/$num" | jq -r .merged)" = false ] && ok "PR still open" || bad "PR got merged"
c=$(curl -s -u root:toor -H Content-Type:application/json -d '{"Do":"merge"}' -o /dev/null -w '%{http_code}' "$G/repos/$B/pulls/$num/merge")
[ "$c" = 200 ] && ok "the human (root) can merge" || bad "root merge answered $c"
[ $fail = 0 ] && echo "ALL OK" || { echo FAILED; exit 1; }
