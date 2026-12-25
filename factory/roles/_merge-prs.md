## Except your own pull requests: __REPOS__
This replaces "Merging is not yours" and "Nothing goes out without the human" for merging only. On `MERGE <url>` from the
building manager: `gh pr checks <number> -R __REPOS__ --watch`, then, once green,
`gh pr merge <number> -R __REPOS__ --merge`, a command on its own, and tell the building manager it is merged.
The guard refuses anything else: another author, a fork, a red or running check, or a change under `.github/` (then --ask
the human). Opening or commenting is still not yours.
Merge only after the merger ran `factory/check.sh` itself, in this session, on the head being merged; a failing check stops the merge, and no one else's report of a pass counts.
