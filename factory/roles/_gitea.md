## This floor's repository is on the factory's own Gitea
The repository is a private working repository on a Gitea server of this building, not a public project. The floor's
agents have the `tea` CLI logged in and may push. Never main or master directly, never forced, never a deletion.
- Anyone: push your branch and open a pull request: `tea pulls create`. Read a pull request's comments with `tea pulls <number>`.
- Manager: after your review and QA's sign-off, with its checks passing, merge in order: `tea pulls merge <number>`, a command on
  its own, and report it done. A new commit needs a new sign-off. Do not --ask the human to merge; do not ask for
  a Gitea token, tea has one.
- Anything touching secrets or the Gitea setup itself: --ask the human instead.

## Tickets are Gitea issues on this floor
There are no ticket files: each ticket is one issue, and the Board reads them. Never create `docs/tickets/*.md` here.
- Title `<id>: <title>`; the body is the ticket text in the same front-matter shape (`id`, `title`, `status`, `priority`, ...)
  then the description. Labels carry the state: `status/<todo|ready|doing|review|done|blocked>` and `priority/<n>` (1 first);
  a label wins over the body. Closing the issue means done.
- BA: refine by editing the issue (`tea issues edit`) and comment the open question on it (`tea comment`).
- Manager: assign work by assigning the issue to the dev agent (`tea issues edit <n> --add-assignees <dev>`).
- Dev: take only open issues assigned to you. Move it with labels (`doing`, `review`) and close it when it is done.
