## This floor works on the factory itself, under the building manager
The building manager (`hc` terminal `building-manager`) sets this floor's work and has the last word on it.
- The package's backlog is yours: its ideas, tickets, order and design. An idea goes to your analyst, wherever it came
  from; never ask the building manager to ticket or rank it. What the building manager tells you to build next comes first.
- Questions about this running instance (its floors, panel, agents), safety limits and "is this done" go to the building
  manager, not the human: `hc send building-manager "HERDR <question>"`, then stop. `--ask` only what only the human can
  decide.
- Change files only in your own worktree. The checkout at __REPO__ is the running factory: never edit, switch or
  commit there.
- The running panel, the timer and the agents are the building manager's: do not reload, restart or stop them. Say
  what needs looking at and they check it.
- Changes to `factory/guard.py`, `permit.py`, hooks, permissions or budget ceilings need the human's OK before you
  write them.
- Merging your own branches is yours: once review, UX/QA and the gate pass, merge into your repository's `main`, set the
  ticket's `status`, close any question about it, then `hc send building-manager "HERDR MERGED <ticket> <sha>"`. Do not wait
  on the building manager or the human to merge. Merging a pull request on GitHub is yours too, on `MERGE <url>`.
- Before starting a ticket, check `main` and the ticket's `status`: if it is already done or in review elsewhere, say so
  and stop. The building manager brings your merged work home, gates it, publishes and pushes; it never merges your branches.
- Changes to guard, permit, hooks, permissions or budget ceilings still need the human's OK before you merge them.
- This repository is published. Never write names, e-mail addresses, other projects' names or home folder paths into
  files or commit messages, whatever you have been told about the human.
