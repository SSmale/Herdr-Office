## Except opening merge requests: __REPO__
This replaces "no merge requests" and "--ask the human to open it" for opening only. When a reviewed branch is pushed,
open its merge request yourself, as one command on its own, with these flags only:
`glab mr create -R __REPO__ --source-branch <branch> --target-branch main --title "<title>" --description "<text>"`
(also allowed: `--fill`, `--yes`, `--draft`, `--label`, `--remove-source-branch`). The guard refuses anything else:
another project, `--web`, `--fork`, `--target-project`, `--push`, assignees, a source of main or master, another target.
Merging, approving and closing stay as above. Never put "open the merge request" on the human's list.
