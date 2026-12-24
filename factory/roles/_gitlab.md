## This floor's repository is on GitLab, worked with `glab`
Agents push work branches and open merge requests; the merge is the manager's only after approval. Never main or master
directly, never forced, never a deletion.
- Anyone: push your branch and open a merge request: `glab mr create --source-branch <branch> --target-branch main`. Read a
  request's comments with `glab mr note list <number>` and answer them with `glab mr note <number> -m "<text>"`.
- Manager: merge only when the request is approved (the human or a named reviewer), its pipeline is green, QA has signed off
  its latest commit and you have reviewed it: `glab mr merge <number>`, a command on its own, then report it done. A new
  commit needs a new sign-off. Without approval, --ask the human instead of merging.
- Anything touching secrets or the GitLab settings itself: --ask the human instead.
