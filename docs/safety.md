# Safety, permissions and merging

What agents may push and merge, and how you allow more. [Back to the README](../README.md).

**Permissions:** agents start in auto mode, so Claude Code approves most actions itself. Any prompt it still
raises shows under "Needs you".

**Where your files live:** `factory/my/`, `factory/state/`, `factory/inbox/` and `private/` stay on this machine and out of the public copy; a private instance repository may back up `factory/my/` *(changes with the instance-files decision, [options K](options.md))*. Tokens live in the Keychain or 1Password (a floor's app token is also cached for up to 50 minutes, below). See [install](install.md#where-each-kind-of-file-lives).

**Reading:** a manager may read anything in this folder (briefs in `factory/my/briefs/`, docs) except `private/`; other
agents read only their project, their floor's state and inbox. It applies when an agent is started.

**Safety:** only the floor manager may push work branches and open merge requests. It may merge one
once its pipeline is green and it has passed code review, plus UI review if it changes the UI. No agent runs a deploy:
production needs your approval, except where `floors.json` lets a tested merge deploy (see below). `factory/guard.py` refuses the commands that break this (and merging without a green
pipeline). It reads command text, so it is a guard rail, not a sandbox: protect `main` on the server too. The reviews
themselves are not checked by anything. After a `cd`, a merge must name its repository (`-R <group/project>`).

Agents push nothing unless their floor has `"push": true` (or `"branches"`). Only you answer questions and allow
commands, and inside the factory agents may write only their inbox and state folders, their floor's `my/tickets/`
and a cabinet's own notes under `my/cabinets/`, not its rules or records. If the
guard itself fails, the command is refused. The building manager runs without this guard, since it does the pushing
and pull requests you ask for.

**Always refused to agents, whatever the floor allows:** a push that is forced (except below), deletes, pushes all
branches or tags, or names no branch or `main`; git aliases; writing through `gh api` or `glab api`; changing project
settings, releases, schedules or secrets; starting, cancelling or deleting pipelines (only the manager or support retries
a job); signing off a merge (tester only); posting a community reply (your Send, or autopost below); and deleting Docker
volumes, `docker system prune`, `go clean -modcache` and `factory/clean.sh --yes` (the caretaker may run the last, and
remove the named test database volumes).

**Permissions report (FA-137):** `python3 -I factory/permissions.py report` (add `--json` for the panel, `--factory <dir>` to read the
running factory from a worktree) writes one table of floor-wide rules (push, force, merge, forge) and one table per floor with a row
per role: tools allowed and denied, MCP, folders it may write, the guard's refusal texts, what waits for `Allow once`, hooks, and
the budget ceiling. It only reads files and shows no token, `private/` or `factory/my/` content. Its first line says it is made from
the files on disk, so restart an agent after a change. Each line under "Findings" names a file and what to compare: a missing or
out-of-date `claude-hooks.json`, a hook not installed, a role the guard no longer has a rule for, or a setting that only some floors
have (check that is meant). It never says what is right. The panel does not show it.

**Chat history:** the panel's chat is kept on this machine under `factory/state/<floor>/chat/` (gitignored; `factory/check.sh` fails if anything under `factory/state/` is committed), so it survives `/clear`. It holds what was said to and by the agent, which may be private: tool lines and results go through the token redaction, message text does not. Entries not written to for `CHAT_KEEP_DAYS` days (default 30) are removed. Do not copy `factory/state/` into a public repository.

**Your gh and glab login (FA-058):** no agent can use it. Every agent starts with empty `GH_CONFIG_DIR` / `GLAB_CONFIG_DIR`
folders and no inherited token (`factory/gh-env.sh`); a floor's own `gh_token` / `glab_token` is all it has, or nothing. The
guard refuses reading `~/.config/gh` and `~/.config/glab-cli` and, on macOS, `~/Library/Application Support/glab-cli` (also as `$HOME` or `$XDG_CONFIG_HOME`, with a reader such as
`cat`, `cp`, `tar`, `ls` or `python3 -c`), `glab auth status -t`, `glab config get token`, keychain reads of the `gh:` and
`glab` entries, and setting or unsetting `GH_CONFIG_DIR` / `GLAB_CONFIG_DIR`. `health.py` warns about an agent not started
through the wrapper (read from its launch command, never its environment, which could print a token) and a floor with no token.
**Honest limit:** agents still run as your macOS user, so this is an empty environment plus a refusing guard, not an
operating-system wall: a file read the guard does not recognise would still reach `~/.config`. Closing that fully needs a
separate OS user or a sandbox, a later ticket if you want it. A GitLab token's scope does not limit it to one project.

The guard also refuses `env -u`/`-i` on the config folders, `cd`, globs and editors (`vim`, `pbcopy`, `source`, `open`) on the
login folders, and `git credential fill|approve|reject` and `git credential-*` helpers. **The Read tool is not held back:**
`guard.py` has a rule for it (`read_refusal`), but it runs only once `Read` is in the matcher of the guard hook in
`factory/examples/claude-hooks.json`, and `start-floor.sh` denies no Read of the login folders either. Both changes need your
OK. A program that reads the files by a path the guard cannot spell out (a script, an interpreter) also reaches them.

**Community app token (FA-035):** with `app_key`, `app_id` and `app_installation` set, `factory/community.py` makes its own one-hour installation token (issues and pull requests write only) and keeps it up to 50 minutes in `factory/state/app-token-<floor>.json`, mode 600, gitignored like the rest of `state/`. The guard refuses agents reading that file with a command (`cat`, `jq`, `grep`, `cp`, `base64`, `source`, `< file`, and globs that match it; FA-131; not the Read tool, as above). The key is read from the Keychain or 1Password only by the Send, check and label steps, goes to `openssl` through a pipe, and appears in no output, argv or file; the token's redaction is the one above.

**GitHub tokens:** a floor with `gh_token` gives its agents that token in their environment, so `gh` works with it: that is
the point of it, and it means an agent can reach its own. What is covered: report text, notes, questions, history entries and messages
between agents have anything shaped like a GitHub token (`ghp_`, `github_pat_` and the like) or the running token's own
value replaced with `[token removed]` before it is written (`factory/redact.py`), and `factory/check.sh` fails if one is
committed. The guard also refuses `env` and `printenv` with nothing to run (not as the word `grep` searches for), `export -p`, `echo`/`printf` of
`$GH_TOKEN` or `$GITHUB_TOKEN`, `gh auth token`, `gh auth status -t`, `security find-generic-password`, every `op` command (1Password is the human's, in any position of a pipe), and reading `floors.json` with `cat`, `grep`, `jq`, `python -c` and the like. It reads command text, so
a script that reads them itself gets past it. What is not covered: an agent can still read its own token another way
(a script, `/proc`-style tricks), and put one in a file it writes or in a command's output, which Claude Code keeps in
its transcript.

**One-time permissions:** a floor manager can ask to run one blocked command (`factory/permit.py ask`). It appears as
a question showing the whole command and the reason, with **Allow once** and **No**. Only exactly "Allow once" allows
it, from the panel or from your own tap in the Claude app (read by a hook from the question box, not from what the
front desk says). The front desk never escalates or closes a question on its own: `desk.py escalate` and `moot` refuse an agent (moot also accepts the question's own asker), and the box's "Escalate" and "Close: <why>" run only as the human's answer. The manager may then run that exact command once, within 24 hours; `factory/state/permits.log` keeps
every request, decision and use. Anything blocked can be asked for, deploys and deletions included, so read it before
you allow it. Auto mode may still refuse the command, and the permission is spent either way. For a merge, that one answer is the whole approval: the manager raises no second item for it and runs the merge itself after "Allow once". Like the rest of the
guard, this stops mistakes and shortcuts, not a determined script.

**Rewriting branches:** with `"force_push": true` the manager may `git push --force-with-lease` a work branch to fix
commit messages: never `main`, never plain `--force`.

**Floors without push** (`"push"` unset or `false`, the default): agents commit locally and ask before anything is
pushed or posted. With `"push": "branches"` the manager may push branches, pull request branches included, to fix CI:
never main or master, forced or deleting. Pull requests, comments and merges stay yours.

**Local floors** (`"local": true`) have no remote. Branches stay on this Mac and you merge them, unless the floor also has
`"merge": true`: then its manager merges reviewed, tested branches into main itself (`roles/_local-merge.md`). The one command it runs unasked is `git -C <the floor's own checkout> merge --no-edit <branch name>`: `start-floor.sh` pre-approves it only for that manager, and `guard.py` refuses any other `git -C ... merge` on the floor (other path, flags, a non-manager). A `brief` is
a private file the floor reads but must not copy into its repository.

**Gitea and GitLab floors** (`"gitea": true` or `"gitlab": true`, with `"push": "branches"`; off by default): agents
push work branches and open pull requests (`tea`) or merge requests (`glab`), read the comments, and the manager merges
after review, QA's sign-off and (GitLab) approval. `roles/_gitea.md` and `roles/_gitlab.md` replace the branches-only
text. The guard is unchanged: `glab mr merge` still needs `"merge": true` and a green pipeline; `tea` is not checked by it, so
protect `main` on the Gitea server.

**Saved drafts:** text you have typed and not sent is kept in `factory/state/drafts.json` so a panel reload loses nothing. It is plain text on this machine, gitignored, never sent anywhere, and sent or dismissed text is removed from it.

**Limiting a floor's work:** a floor's `focus` in `floors.json` is added to its agents' instructions when they start,
for example "pipeline fixes only".

**Floors with several repositories** give each agent a folder holding a worktree of each.

**Who merges:** only a floor with `"merge": true` in `floors.json`. Elsewhere, on a floor with `push`, agents push
branches and open merge requests and you merge. New floors start with neither: set `push` and `merge` to allow them.
Before you do, check what merging to `main` deploys. A repository listed in a floor's `merge_repos` is one more
exception, meant for what is not deployed: the manager merges there after review, with `-R`; no pipeline is needed, but
one that exists must pass. A floor with `"no_ci": true` (a private repository with no pipeline) is treated the same way for
its own requests.

**Merging what deploys** (`merge_tested`, a list of repositories). **This lets agents release to production without
you.** The manager merges there once the pipeline is green, it has reviewed the change, and the tester has run it and
signed off the commit they tested (`factory/signoff.py <group/project> <number> <commit>`; refused if the branch has
moved on). The manager may also retry a failed job on such a merge request, once, never on a tag, and on `main` only when GitLab says the runner failed (`runner_system_failure`) and `main` is still on that commit; `retry_jobs` (a list of repositories) allows only that retry elsewhere. Set the floor's
`"warning"` text so the panel shows it, and remove both before the project has users.

**A GitLab floor that opens its own merge requests** (`"open_mr": "<group/project>"` in `floors.json`, with `push` set;
off until you add it). The guard lets the manager run `glab mr create -R <group/project> --source-branch <branch>
--target-branch main` with a title and description (also `--fill`, `--yes`, `--draft`, `--label`,
`--remove-source-branch`), only for that project and a branch other than main or master. Every other flag, such as
`--web`, `--fork`, `--target-project`, `--push` or an assignee, and any other project is refused. Merging is untouched: the
`merge` flag rules above still apply. The request is opened with the floor's own token. The GitHub equivalent is
`"open_pr": "<owner/name>"`: the manager may run `gh pr create -R <owner/name> --base main --head <branch>` and no other
project. A floor with its own branches lists them in `protected`; its requests may then go into any branch, but merging
into a listed branch, `main` or `master` is not the manager's.

**Community manager autopost** (`"community_autopost": true` on the floor in `factory/my/floors.json`; default off, FA-086).
Off, every reply stays a draft the human sends and `community.py close` refuses. On, the floor's own community manager may
run `community.py autopost <floor>` (posts waiting drafts under the floor's GitHub App, then moves them to `sent/`) and
`community.py close <floor> <n> --reason "..."` (a comment, then closes one open **issue** of the floor's `gh_repo`, never a
pull request; refusals and successes both go to `community/audit.log`). The guard lets only that floor's `-cm` agent run them.
The app needs the *Issues* write permission; without it GitHub refuses and nothing is closed. Nobody merges, reopens or edits.

**A floor that merges its own pull requests** (`"merge_token": "keychain:<service>"` with `gh_repo`; GitHub only, off
until you add both). Only its manager gets that token (a private instance's `public.py`, not in this repository, also uses it to open the pull request). The guard
lets the manager run `gh pr merge <number> -R <owner/name> --merge` when the request is open, into `main`, from the same
repository, opened by the repository owner, every check green, and nothing under `.github/` changed (with `protected`, into
any branch not listed there and not `main` or `master`); it refuses opening (unless `open_pr` allows it),
editing, reviewing, closing or commenting. It may also run `gh pr update-branch <number> -R <owner/name>` (alone, no flags) on a request that passes the same tests. The token: fine-grained, that one repository, *Contents* and *Pull requests*
read and write, stored with `security add-generic-password -s <service> -a "$USER" -w` (it prompts for the value).
Restart the floor afterwards. Starting it also gives the manager the permission rule `Bash(gh pr merge:*)`, without
which auto mode refuses the merge. A token that can write contents is more than the guard allows, and the guard reads command
text only, so keep a `main` ruleset that requires a pull request.

**Merges:** the manager hands each merge or pull request (`glab`, or `gh` for GitHub) to `factory/watch.py`, which tells it when the pipeline ends, and
adds a note and a Mac notification when it merges.

## The Stop hook
`factory/stop-check.py` (FA-056, human's OK 2026-12-22) keeps an agent working once when it stops with a human message unanswered or blocked with nothing asked. It never blocks twice in a row, never a manager, and fails open: any error lets the agent stop. See [running agents](running-agents.md).

## The proxy product owner
A floor's product page (`factory/my/briefs/<floor>.md`) and decisions log let the manager and BA settle a question the
human already answered. They never settle one that touches money, security, privacy or anything hard to undo: `proxy.py gate`
sends those to the human, and an agent that is unsure treats it as one. Both files are personal and never committed.

## A full week stops everything

At the weekly ceiling (`week.max`, default 99%, unless the weekly limit is ignored) `budget.week_full` is true
(`python3 factory/budget.py week-full` exits 0). Then nothing is exempt:
- Every message is held, to any agent (building-manager and building-care too; `FIX`, `HUMAN DIRECTION` and `TASK CI`
  too: they stay exempt only from the 5-hour hold). Panel messages are held even with `queue_panel` on. They are
  delivered once, in send order, after the weekly reset. Offline mode (Settings, **Go offline**) does the same until you
switch it off. **Send now** (`desk.py release <floor>/<name>`) still sends one on purpose.
- The timer wakes, nudges, restarts and starts nothing; it only waits for the reset in `limits.json`.
- Running agents finish their step; nothing is killed. The panel shows a banner "Week full" with the reset time and the count held.

## The conflict-marker hook (FA-148)
A git pre-commit hook refuses a commit whose staged change adds a line starting with `<<<<<<< `, `>>>>>>> ` or exactly
`=======`, and names the file and line. Files under `docs/` and test files (`factory/test_*`, `factory/hooks/test_*`) may quote markers; a
quoted marker that is indented or not at the line start passes anywhere. `factory/setup.sh` installs it into the
repository's shared hooks folder, so every worktree has it. In an emergency a human may bypass it with
`git commit --no-verify`; agents never do: resolve the conflict instead.

## Old history is moved, never deleted (FA-011)
`factory/ageoff.py` (run by the timer, no model) moves old text and image files from `factory/state/<floor>/` and the floor's
inbox into `factory/state/archive/<floor>/`, keeping their paths. Handover, notes and json state stay. It deletes nothing;
`ageoff.py restore <floor> <path>` puts one back. Repository files are never moved by it.
