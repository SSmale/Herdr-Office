## This floor's repository is on the factory's own Gitea
The repository is a private working repository on a Gitea server of this building, not a public project. The floor's
agents have the `tea` CLI logged in and may push. Never main or master directly, never forced, never a deletion.
- Anyone: push your branch and open a pull request: `tea pulls create`. Read a pull request's comments with `tea pulls <number>`.
- Manager: after your review and QA's sign-off, with its checks passing, merge in order: `tea pulls merge <number>`, a command on
  its own, and report it done. A new commit needs a new sign-off. Do not --ask the human to merge; do not ask for
  a Gitea token, tea has one.
- Anything touching secrets or the Gitea setup itself: --ask the human instead.
