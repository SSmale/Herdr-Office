#!/bin/sh
# Starts a floor from floors.json: manager, business analyst, one dev.
#   start-floor.sh <floor id> [--work] [--print] [--only=<agent>]
# --print says what each agent would be started with (one JSON line: [name, argv]) and changes nothing.
# --only=dev starts that one agent, without the timer. Both are used by sync-nodes.py on a node.
# Agents start idle and cost nothing until sent something. --work gives the manager a first task.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
floor=
work=
print=
only=
for arg in "$@"; do
  case $arg in --work) work=--work ;; --print) print=yes ;; --only=*) only=${arg#--only=} ;; *) floor=$arg ;; esac
done
[ -n "$floor" ] || { echo "usage: start-floor.sh <floor id> [--work]" >&2; exit 2; }
setting() { # one value of this floor in floors.json
  python3 -I -c '
import json, sys
floor = next((f for f in json.load(open(sys.argv[1]))["floors"] if f["id"] == sys.argv[2]), {})
value = floor.get(sys.argv[3])
print(" ".join(value) if isinstance(value, list) else "yes" if value is True else "no" if value is False else value or "")
' "$factory/my/floors.json" "$floor" "$1"
}
machine=$(setting machine)
if [ -n "$machine" ]; then # a floor on another machine: read-only unless its node_agents flag is on and the node's guard matches
  roles=$(python3 -I -c '
import json, sys
f = next(f for f in json.load(open(sys.argv[1]))["floors"] if f["id"] == sys.argv[2])
print(" ".join(f.get("roles", ["BA"])))' "$factory/my/floors.json" "$floor")
  [ -z "$print$only" ] || { echo "$floor: --print and --only work on the machine the floor is on" >&2; exit 2; }
  # shellcheck disable=SC2086
  python3 -I "$factory/remote.py" start "$floor" $roles || exit 1
  exit 0
fi
project=$(setting path)
repos=$(setting repos) # several repositories under the path; empty when the path is one
merge=$(setting merge)
merge_repos=$(setting merge_repos) # exceptions on a floor where only the human merges
merge_tested=$(setting merge_tested) # more exceptions, which need the tester's sign-off
retry_jobs=$(setting retry_jobs) # more repositories where the manager may retry a job
open_mr=$(setting open_mr) # the GitLab project whose merge requests the manager opens itself
local=$(setting local) # no remote: start from the local main
under=$(setting under_building) # the floor that works on the factory, for the building manager
push=$(setting push)
gitea=$(setting gitea) # the repository is on the building's own Gitea (tea)
gitlab=$(setting gitlab) # the repository is on GitLab (glab)
plugins_off=$(setting plugins_off) # plugins this floor does not load
force=$(setting force_push) # the manager may rewrite its own work branches
handover=$(setting handover) # a file under this repository the floor should read first
focus=$(setting focus) # a limit the human has put on the floor's work
brief=$(setting brief) # a private file under this repository that the floor works from
increments=$(setting increments) # plan one increment at a time, asked about in one sitting
for repo in ${repos:-.}; do
  git -C "${project:-/nonexistent}/$repo" rev-parse --git-dir >/dev/null 2>&1 || { echo "$floor: floors.json needs a path to a git repository, or one holding its repos" >&2; exit 1; }
done
python3 -I "$factory/sshkey.py" --check "$floor" || exit 1 # a public repository needs a deploy key
if [ -z "$(python3 -I "$factory/ghtoken.py" --has "$floor")$(python3 -I "$factory/ghtoken.py" --has-glab "$floor")" ]; then
  # agents never use the human's gh or glab login: with no token the floor has no forge access (FA-058)
  echo "$floor: no gh_token or glab_token, so its agents have no access to the forge. For GitHub see docs/running-agents.md (gh_token)." >&2
  echo "  For GitLab: 1) in GitLab, as admin, make a personal access token (scope api; per-project if your GitLab offers it) 2) store it:" >&2
  echo "  security add-generic-password -a \"\$USER\" -s herdr-glab-$floor -w   3) in factory/my/floors.json add \"glab_token\": \"keychain:herdr-glab-$floor\" to the floor, then restart it." >&2
fi
hc=$HOME/.local/bin/hc

# Agents start from the remote main: the local one can be far behind.
[ "$local" = yes ] || [ -n "$print" ] || for repo in ${repos:-.}; do git -C "$project/$repo" fetch -q origin; done
[ -n "$print" ] || mkdir -p "$factory/state/$floor" "$factory/inbox/$floor"

# an up to date worktree of one repository; anything uncommitted is left alone
worktree() { # repository, folder
  # the remote's own default branch; a local-only repository has just main
  base=main
  [ "$local" = yes ] || base=$(git -C "$1" rev-parse --abbrev-ref origin/HEAD 2>/dev/null) && [ "$base" != origin/HEAD ] || base=origin/main
  [ "$local" = yes ] || git -C "$1" rev-parse -q --verify "$base" >/dev/null || base=origin/master
  [ -d "$2" ] || git -C "$1" worktree add -q --detach "$2" "$base"
  [ -n "$(git -C "$2" status --porcelain)" ] || git -C "$2" checkout -q --detach "$base"
}

merge_token=$(setting merge_token) # the manager may merge the floor's own pull requests
# Every agent runs through gh-env.sh: empty gh and glab config folders (never the human's login), and that floor's own
# gh_token / glab_token / ssh_key inside the agent's terminal (hc run does not forward this script's environment).

running() { "$hc" get "$1" --json 2>/dev/null | grep -q '"state":"live"'; }

start() { # name role-label role-file first-task (model and effort come from models.json)
  [ -z "$only" ] || [ "$only" = "$1" ] || return 0
  [ -n "$print" ] || ! running "$floor-$1" || return 0 # left as it is: remove an agent first to restart it
  tree=$project/.claude/worktrees/factory-$1
  if [ -n "$print" ]; then :
  elif [ -z "$repos" ]; then
    worktree "$project" "$tree"
  else
    mkdir -p "$tree" # one folder per agent, holding a worktree of each repository
    for repo in $repos; do worktree "$project/$repo" "$tree/$repo"; done
  fi
  chosen=$(python3 -I -c 'import json, sys; m = json.load(open(sys.argv[1])); m = m.get(sys.argv[2]) or m[sys.argv[2].rstrip("0123456789")]; print(m["model"], m.get("effort", ""))' "$factory/models.json" "$1")
  model=${chosen% *} effort=${chosen#* }
  name=$floor-$1 role=$2 prompt=$(cat "$factory/roles/_floor-rules.md" "$factory/roles/$3.md") task=$4
  prompt="$prompt
$(cat "$factory/roles/_by-ticket.md")"
  [ -z "$repos" ] || prompt="$prompt
$(cat "$factory/roles/_several-repos.md")"
  [ "$merge" = yes ] || [ "$local" = yes ] || prompt="$prompt
$(cat "$factory/roles/_no-merge.md")"
  [ -z "$merge_repos" ] || prompt="$prompt
## Except these repositories: $merge_repos
On this floor the manager may merge there (not deployed code). After your code review:
\`glab mr merge <number> -R <group/project>\`, a command on its own with -R exactly so. A pipeline must be green if the
request has one; with none, there is nothing to watch or wait for."
  [ -z "$retry_jobs" ] || prompt="$prompt
## Retrying a failed job: $retry_jobs
The manager may retry a job that failed on a merge request, or that the runner dropped on main, once, before reporting it as an error:
\`glab ci retry <job id> -R <group/project>\`, a command on its own. Never one on a tag; on main only when the runner
failed (runner_system_failure) and main has not moved on."
  [ -z "$merge_tested" ] || prompt="$prompt
$(sed "s|__REPOS__|$merge_tested|" "$factory/roles/_tested-merge.md")"
  [ "$local" != yes ] || prompt="$prompt
$(cat "$factory/roles/_local-only.md")"
  [ "$local" != yes ] || [ "$merge" != yes ] || prompt="$prompt
$(cat "$factory/roles/_local-merge.md")"
  [ "$under" != yes ] || prompt="$prompt
$(cat "$factory/roles/_under-building.md")"
  if [ "$gitea" = yes ]; then prompt="$prompt
$(cat "$factory/roles/_gitea.md")"
  elif [ "$gitlab" = yes ]; then prompt="$prompt
$(cat "$factory/roles/_gitlab.md")"
  else
    [ "$push" = yes ] || [ "$push" = branches ] || prompt="$prompt
$(cat "$factory/roles/_no-push.md")"
    [ "$push" != branches ] || prompt="$prompt
$(cat "$factory/roles/_push-branches.md")"
  fi
  [ "$role" != MGR ] || [ -z "$open_mr" ] || prompt="$prompt
$(sed "s|__REPO__|$open_mr|g" "$factory/roles/_open-mr.md")"
  [ "$force" != yes ] || prompt="$prompt
## Rewriting a work branch
On this floor the manager may fix commit messages on a work branch: \`git push --force-with-lease origin
<local>:<branch>\`, from inside the repository, a command on its own. Never main or master, never plain --force. Only a
factory branch nobody else has commits on, and the tester signs the new commit off again."
  [ -z "$focus" ] || prompt="$prompt
## The human's limit on this floor's work
$focus"
  [ -z "$handover" ] || prompt="$prompt
Before your first task read $(dirname "$factory")/$handover: an earlier agent's report on this project."
  [ -z "$brief" ] || prompt="$prompt
## The brief
$(dirname "$factory")/$brief is the project brief. It is private: do not copy names or household and money details
into the repository, tickets, commit messages or anything sent outside this machine."
  case $role in BA | MGR | DEV) [ "$increments" != yes ] || prompt="$prompt
$(cat "$factory/roles/_increments.md")" ;; esac
  prompt=$(printf '%s\n' "$prompt" | sed "s|__REPO__|$(dirname "$factory")|g")
  case $role in BA | MGR) prompt="$prompt
$(cat "$factory/roles/_tickets.md")
$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/_product-owner.md")" ;; esac
  [ "$role" != MGR ] || prompt="$prompt
$(sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/_meetings.md")"
  [ "$role" != MGR ] || [ -z "$merge_token" ] || prompt="$prompt
$(sed "s|__REPOS__|$(setting gh_repo)|g" "$factory/roles/_merge-prs.md")"
  [ "$role" != MGR ] || prompt="$prompt
## Your staff
This floor has: $(for r in $roles; do printf '%s-%s ' "$floor" "$(printf %s "$r" | tr 'A-Z' 'a-z')"; done)(plus you). Those exist even when they look idle:
send them work with hc send. Only a role not in this list is missing. Check this list before you say a reviewer is absent.
Staffing is between you and the building manager, never a question or to-do for the human. Missing a role you need:
\`hc send building-manager \"STAFF $floor: <role>, <what for>\"\`, on its own, then carry on with other work."
  # those who suggest work are told who they suggest it to; added last, so the profile is passed on as written
  case $role in
    BA | RES | MGR) [ ! -s "$factory/my/profile.md" ] || prompt="$prompt
$(cat "$factory/roles/_profile.md" "$factory/my/profile.md")" ;;
  esac
  case $role in CXR | CXS | CXT) # a Codex agent: its own sandbox is the guard
    [ -z "$print" ] || return 0
    printf '%s\n' "$prompt" | sed "s|__REPO__|$(dirname "$factory")|g" > "$factory/state/codex-prompt-$name.md"
    sed "s|__REPO__|$(dirname "$factory")|g" "$factory/roles/_codex.md" >> "$factory/state/codex-prompt-$name.md"
    set -- sh "$factory/gateway-codex.sh" "$floor" "$1" "$model" "$effort" "$factory/state/codex-prompt-$name.md"
    [ "$work" != --work ] || [ -z "$task" ] || set -- "$@" "$task"
    "$hc" run --bg --no-parent --name "$name" --cwd "$tree" --label floor="$floor" --label role="$role" "$@"
    return ;;
  esac
  settings=$factory/claude-hooks.json
  window=$(python3 -I -c 'import json, sys; m = json.load(open(sys.argv[1])); print((m.get(sys.argv[2]) or m[sys.argv[2].rstrip("0123456789")]).get("window", ""))' "$factory/models.json" "$1")
  if [ -n "$plugins_off$window" ]; then # this agent's own settings; kept where agents may not write
    settings=$factory/state/settings-$floor-$1.json
    [ -n "$print" ] || python3 -I -c '
import json, sys
s = json.load(open(sys.argv[1]))
if sys.argv[3]:
    s["autoCompactWindow"] = int(sys.argv[3])  # room for a big review before the context is summarised
if sys.argv[4:]:
    s["enabledPlugins"] = {p: False for p in sys.argv[4:]}
json.dump(s, open(sys.argv[2], "w"))' "$factory/claude-hooks.json" "$settings" "$window" $plugins_off
  fi
  # no MCP servers: the guard cannot check their tools, and they add to every agent's starting load
  set -- claude --name "$name" --model "$model" ${effort:+--effort "$effort"} --permission-mode auto --settings "$settings" --strict-mcp-config \
    --add-dir "$factory/state/$floor" "$factory/inbox/$floor" ${brief:+"$(dirname "$factory")/$(dirname "$brief")"} --append-system-prompt "$prompt"
  # managers are named in Remote Control, so they can be found in the Claude app
  # the human's permission for managers to merge; guard.py still refuses without a green pipeline
  [ "$role" != MGR ] || { [ "$merge" != yes ] && [ -z "$merge_repos$merge_tested" ]; } || set -- "$@" --allowedTools "Bash(glab mr merge:*)"
  [ "$role" != MGR ] || [ -z "$merge_tested$retry_jobs" ] || set -- "$@" --allowedTools "Bash(glab ci retry:*)"
  [ "$role" != MGR ] || [ "$push" != branches ] || set -- "$@" --allowedTools "Bash(git push --atomic origin:*)"
  # the human's permission (2026-12-10) for a merge_token floor's manager; guard.py holds it to one form on the floor's own repository
  [ "$role" != MGR ] || [ -z "$merge_token" ] || set -- "$@" --allowedTools "Bash(gh pr merge:*)"
  # the human's permission (2026-12-25) for a manager on a floor that merges locally: this one form; guard.py holds it to the floor's own checkout
  [ "$role" != MGR ] || [ "$merge" != yes ] || [ "$local" != yes ] || set -- "$@" --allowedTools "Bash(git -C * merge --no-edit *)"
  [ "$role" != MGR ] || [ "$force" != yes ] || set -- "$@" --allowedTools "Bash(git push --force-with-lease:*)"
  # managers may read the building's files (briefs, docs); never private/
  [ "$role" != MGR ] || set -- "$@" --add-dir "$(dirname "$factory")" --disallowedTools "Read($(dirname "$factory")/private/**)"
  [ "$role" != MGR ] || [ -e "$factory/my/no-remote-control" ] || set -- "$@" --remote-control "$name"
  [ "$work" != --work ] || [ -z "$task" ] || set -- "$@" "$task"
  flag=
  [ "$role" != MGR ] || [ -z "$merge_token" ] || flag=--merge
  set -- sh "$factory/gh-env.sh" "$floor" $flag "$@"
  set -- sh "$factory/gateway-env.sh" "$@" # the gateway settings, in the agent's own terminal
  if [ -n "$print" ]; then
    python3 -I -c 'import json, sys; print(json.dumps([sys.argv[1], sys.argv[2:]]))' "$name" "$@"
    return 0
  fi
  "$hc" run --bg --no-parent --name "$name" --cwd "$tree" --label floor="$floor" --label role="$role" "$@"
}

[ -n "$print$only" ] || python3 -I "$factory/tokens.py"
# one timer for the whole building; it only acts when keep_busy is on
[ -n "$print$only" ] || running factory-timer ||
  "$hc" run --bg --no-parent --name factory-timer --cwd "$(dirname "$factory")" python3 -u "$factory/timer.py" >/dev/null

# floors.json may list a floor's roles; by default it gets them all
roles=$(python3 -I -c '
import json, sys
floor = next(f for f in json.load(open(sys.argv[1]))["floors"] if f["id"] == sys.argv[2])
print(" ".join(floor.get("roles", ["BA", "DEV", "QA", "UX", "DOCS", "SUP", "INFRA", "RES", "SEC"])))
' "$factory/my/floors.json" "$floor")
has() { case " $roles " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

! has DEV || start dev DEV dev ""
for r in $roles; do # more devs: DEV2, DEV3, ...: each its own agent <floor>-dev<n>, desk, chat and budget line
  case $r in DEV[0-9]*) start "$(echo "$r" | tr A-Z a-z)" DEV dev "" ;; esac
done
! has BA || start ba BA business-analyst ""
! has QA || start qa QA qa ""
! has UX || start ux UX ux-designer ""
! has DOCS || start docs DOCS writer ""
! has SUP || start sup SUP support ""
! has INFRA || start infra INFRA infra ""
! has RES || start res RES researcher ""
! has SEC || start sec SEC security ""
! has PKG || start pkg PKG packager ""
! has CM || start cm CM community-manager ""
! has CXR || start cxr CXR codex-reviewer ""
! has CXS || start cxs CXS codex-security ""
! has CXT || start cxt CXT codex-tester ""
start manager MGR manager "From this project's tickets and roadmap pick ONE small todo ticket that is unblocked, not an epic, suited to sonnet and with no local branch yet, and send it to the dev."
