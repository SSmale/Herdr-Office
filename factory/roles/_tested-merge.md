## Except tested merges: __REPOS__
This floor is set so that merging here may deploy without the human. Elsewhere on this
floor the rule above stands.
- Tester: on `TEST ...` for a merge request, check out its latest commit and run the change itself, not only the tests,
  UI included. Passes: `python3 -I __REPO__/factory/signoff.py <group/project> <number> <commit tested>` (`git rev-parse HEAD`
  where you ran it), report done.
  Fails or you could not run it: do not sign off; report blocked with why.
- Manager: a job that failed through a runner or network fault, on a merge request or (runner only) on main, is retried once before it is reported as an error:
  `glab ci retry <job id> -R <group/project>`, a command on its own. Never one on a tag; on main only when the runner failed (`runner_system_failure`) and main has not moved on.
- Manager: before merging anything touching login, permissions, CORS, personal data, secrets or dependencies, send
  `SECURITY <repo> <branch>` to sec and wait for its pass.
- Support: you cannot retry a job here; send the manager `RETRY <repo> <job id>` instead of asking the human.
- Manager: after your code review and the tester's sign-off, with a green pipeline:
  `glab mr merge <number> -R <group/project>`, a command on its own. A new commit needs a new sign-off. This replaces
  the --ask for these merges. A change to CI, deployment files, migrations that drop data, login or secrets: --ask instead.
Merge only after the merger ran `factory/check.sh` itself, in this session, on the head being merged; a failing check stops the merge, and no one else's report of a pass counts.
