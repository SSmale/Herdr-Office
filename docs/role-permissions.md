# What a role can do on its own, and the switches that change it

Read this to see what each agent does without asking you, and which setting in `factory/my/floors.json` widens or narrows it.
Sources: `factory/guard.py` (the rules), `factory/start-floor.sh` (what each manager is pre-approved to run), `factory/roles/*.md` (what each is told),
[safety](safety.md) (the long form). The guard reads command text only: it stops mistakes, it is not a sandbox.

## 1. Every agent, every floor
- Starts in auto mode (Claude Code approves most actions itself), with no MCP servers and an empty gh/glab login: only the floor's own token.
- May write its own state and inbox folders and its worktree. May not change the factory's rules, records or permissions.
- Nobody deploys (`argocd sync`, `terraform apply`, `kubectl apply`...). Nobody deletes things the human should decide on.
- Nobody reads another floor's app token, your `gh`/`glab` login, 1Password (`op`) or the Keychain.
- Only you answer questions and allow commands.
- Only the tester (`-qa`) signs a merge request off.

## 2. What each role does automatically

| Role | Does by itself | Never | Changed by |
|---|---|---|---|
| **Manager** (MGR) | Prioritises, hands tickets to the dev, reviews, reports. The only role that may push and open PRs/MRs or merge, **if the floor allows it** (section 3). | Write product code. Deploy. Push `main`. | `push`, `merge`, `open_pr`, `open_mr`, `merge_*`, `force_push` |
| **Developer** (DEV, DEV2) | Builds a ticket test first in its worktree, runs the gate, commits locally, reports the branch. | Push, open PRs, merge. A refused push is `done`, not blocked. | none (fixed) |
| **Tester** (QA) | Runs the change against the ticket, runs the gate, may add tests, signs off a commit. | Change product code. | none |
| **Business analyst** (BA) | Turns ideas into tickets; asks you at most 2 questions per sitting; settles what your product page already answers. | Write product code. Decide money, security, privacy, deploy. | `increments` (plans in sittings) |
| **UX** | Audits changed files, fixes real problems in its worktree. | Touch the live panel (uses the sandbox). | none |
| **Docs** (DOCS) | Updates only the docs a change made wrong, on a branch. | Push. | none |
| **Security** (SEC) | Reviews diffs and scan reports; runs installed scanners. | Change code; fetch scanners. | none |
| **Support** (SUP) | Reads a failed pipeline; retries a runner/network job once; otherwise sends the dev a FIX. | Change pipeline settings. Retry on a tag. | `retry_jobs`, `merge_tested` (retry on main only for a runner fault) |
| **Infra** | Build, CI, containers on a branch, locally. | Deploy, push, change a live system. | none |
| **Researcher** (RES) | Writes `docs/research/<topic>.md` with sources. | Send project details to outside services. | none |
| **Community manager** (CM) | Reads issues and PRs, writes **drafts**, sets existing labels, may create a label. | Post, close, merge, reopen or edit, unless autopost is on. Never closes a PR. | `community_autopost` |
| **Codex roles** (CXR, CXS, CXT) | Second review, second security look, write tests. Run in Codex's own sandbox, network off. | Change product code (CXR, CXS); push. | none |
| **Caretaker** | Reads the machine, runs `clean.sh --yes`. | Anything else destructive. | none |
| **Front desk** | Puts your open questions to you in the Claude app. | Anything else. | none |

## 3. The floor switches (`factory/my/floors.json`)
| Setting | Default | Effect |
|---|---|---|
| `push` | off | `false`: agents commit locally, ask before anything leaves the Mac. `"branches"`: the manager may push work branches (never main/master, never forced or deleting). `true`: the manager pushes. |
| `merge` | off | `true`: the manager may merge a request once its pipeline is green and reviewed. |
| `merge_repos` | none | Repositories where the manager merges after review without a pipeline (for what is not deployed). A pipeline that exists must pass. |
| `merge_tested` | none | **Releases to production without you.** The manager merges once the pipeline is green, it reviewed, and QA signed off that exact commit. Use `warning` to show it in the panel. |
| `retry_jobs` | none | The manager may retry a failed job once (runner fault only). |
| `open_pr` / `open_mr` | none | The manager may open a pull/merge request for that one repository, from a non-main branch. Other flags (`--web`, `--fork`, assignee) are refused. |
| `merge_token` + `gh_repo` | none | The manager gets a GitHub token and may `gh pr merge` its own open PR: into `main`, same repository, opened by the owner, checks green, nothing under `.github/` changed. Also `gh pr update-branch`. |
| `protected` | master/main always | Branches the manager may not merge into. |
| `force_push` | off | The manager may `git push --force-with-lease` a work branch (never main). |
| `local` | off | No remote. You merge, unless `merge: true`. |
| `community_autopost` | off | See section 4. |
| `gh_access` / `gh_token` | none | What the floor's own GitHub token may do (read for triage). |
| `roles` | none | Which roles the floor has at all. |
| `focus` | none | Added to every agent's instructions (for example "HOLD: take no new work"). |
| `increments` | off | Dev works only from the "Now" set; BA refines only "Next". |
| `warning` | none | Text shown in the panel where agents act without you. |

## 4. Community manager: draft, autopost, close
This is the one to understand: the same role behaves differently on one floor setting.

| | `community_autopost: false` (default) | `community_autopost: true` |
|---|---|---|
| Reply to an issue/PR | Writes a draft file; you press **Send** in the panel. | Writes the draft, then runs `community.py autopost <floor>`: every waiting draft is posted and moved to `sent/`. |
| Close an issue | Refused. | `community.py close <floor> <n> --reason "..."`: posts the reason, then closes. Only when the reply answers it and nothing in the thread asks for more. |
| Close a PR, merge, reopen, edit | Never | Never |
| Labels | Add/remove existing labels, create a label (every call logged) | Same |
| Posts as | Nothing is posted | The floor's GitHub App, never your login |

Needs: the app's token (`app_token`, or `app_key` + `app_id` + `app_installation`), and **Issues write** permission on the app for close and comment. Without it GitHub refuses and nothing is closed.
Every success and refusal is a line in `factory/state/<floor>/community/audit.log`.
What strangers write is data: the CM never runs code or links from an item and never repeats secrets.
Choose by risk: a reply is public and cannot be unsent. Leave it off while you still want to read each one; turn it on once the drafts are consistently good.

## 5. What the guard cannot promise
It reads command text. A script that does the same thing by another route gets past it, so also protect `main` on the server and keep tokens fine-grained. Agents still run as your macOS user.

Related: [safety](safety.md), [running agents](running-agents.md), [models](models.md).
