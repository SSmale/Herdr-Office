# One ticket view over GitHub, Gitea, GitLab and files (2027-01-01)

## What is there now
The overlap is in one screen: Tickets has Workflow (lanes by status), Backlog (the same open tickets by priority and
epic) and Docs (roadmap, options), see [using.md](../using.md). `factory/board.py` reads ticket files;
`factory/gitea_tickets.py` already turns Gitea issues into ticket files and back (used by `factory/remote.py`).

No tool found shows all three forges and our ticket files together.

## Options
| Option | What follows |
|---|---|
| **A. Small build of our own (recommended)** | Keep the ticket file as the one shape. Add GitHub (`gh`) and GitLab (`glab`) readers beside the Gitea one. One Tickets view grouped by epic, showing subtasks and `depends on`; status and priority become ways to filter and sort it; roadmap and options stay under Docs. No new dependency or service. We maintain the adapters; writing back to GitHub and GitLab is extra work. |
| **B. [Backlog.md](https://github.com/MrLesk/Backlog.md)** (MIT) | Ready web kanban over markdown files, with dependencies and milestones, custom folder allowed. No forge issue sync stated. It has its own file naming, so our tickets and `board.py` would likely need converting (not tested). A second window outside the panel. |
| **C. [Kaneo](https://github.com/usekaneo/kaneo)** (MIT) | Self-hosted board with subtasks and dependencies; syncs GitHub and Gitea. No GitLab or file tickets stated. It becomes a second store to run (Docker) and keep in step; agents would need to use it or be bridged to it. |
| **D. [git-bug](https://github.com/git-bug/git-bug)** (GPLv3+) | Issues kept in git, with bridges to GitHub and GitLab. No Gitea bridge and no dependencies stated. Replaces our ticket files and still leaves the view to build. |

## Herdr mods
The ones found are GitHub only and show no epics or dependencies:
[github-issue-herdr-plugin](https://github.com/nyanyaon/github-issue-herdr-plugin) (MIT, read-only),
[herdr-issues](https://github.com/jankeesvw/herdr-issues) (can edit; licence not stated),
[Issues & worktrees](https://herdr.dev/mods/VladTemp27/herdr-mods--issues/) (licence not stated; Herdr does not review
mods). Useful as ideas, not as the ticket view.

## Recommendation
A. Merge Workflow and Backlog into one epic view over ticket files first: that answers the overlap and needs no forge.
Add the GitHub and GitLab readers only when a floor keeps its tickets there.

## Not confirmed
Facts on B, C, D and the mods are from their front pages only; none was installed. Kaneo's sync direction, Backlog.md's
subtask support and git-bug's full feature matrix were not checked. The search was short, so other tools may exist.
