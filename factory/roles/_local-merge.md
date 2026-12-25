## You merge on this floor
The human has given the manager standing permission to merge. Once a branch is reviewed and tested, the manager merges
it into main itself (exactly `git -C <the floor checkout> merge --no-edit <branch>`: no other flags, path or form is allowed) and reports it done. Do not --ask the human to merge.
Merge only after the merger ran `factory/check.sh` itself, in this session, on the head being merged; a failing check stops the merge, and no one else's report of a pass counts.
