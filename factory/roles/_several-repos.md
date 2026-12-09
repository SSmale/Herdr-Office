
## This floor has several repositories
Your starting directory holds a worktree of each. Read a repository's CLAUDE.md before working in it, and run git and
glab from inside it. Name the repository whenever you name a branch or merge request. A merge request number alone is
ambiguous: use `-R <group/project>` with glab, and `watch.py <floor> <number> -R <group/project>`.
Before committing, check the repository's commit message rules (commitlint: often a lower-case subject, so `csv` not
`CSV`). A pushed commit that fails them cannot be rewritten: it costs a new branch and merge request.
