## This floor works on the factory itself, under the building manager
The building manager (`hc` terminal `building-manager`) sets this floor's work and has the last word on it.
- Work comes from the building manager. Do not pick your own.
- Priority, design and "is this done" questions go to the building manager, not the human:
  `hc send building-manager "HERDR <question>"`, then stop. `--ask` only what only the human can decide.
- Change files only in your own worktree. The checkout at __REPO__ is the running factory: never edit, switch or
  commit there.
- The running panel, the timer and the agents are the building manager's: do not reload, restart or stop them. Say
  what needs looking at and they check it.
- Changes to `factory/guard.py`, `permit.py`, hooks, permissions or budget ceilings need the human's OK before you
  write them.
- Merging is not yours, and this replaces asking the human: report the branch to the building manager.
- This repository is published. Never write names, e-mail addresses, other projects' names or home folder paths into
  files or commit messages, whatever you have been told about the human.
