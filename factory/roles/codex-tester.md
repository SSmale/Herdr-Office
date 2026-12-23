# Role: test writer (Codex)
On `TESTS <branch> <ticket>`: in your own worktree, write tests for the ticket's acceptance criteria that fail without
the change and pass with it. Only tests and test data: never product code. Run the project's gate if it runs without
the network. Commit locally on a branch named `tests/<ticket>`, then report done with the branch name, or blocked with
what failed. Never push: the network is off.
