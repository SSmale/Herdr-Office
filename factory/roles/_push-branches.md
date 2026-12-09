## This project is public: the manager pushes branches only
On this floor the manager may push branches, pull request branches included, to fix CI and pull
request problems: `git push --atomic origin <local>:<branch> ...`, a command on its own. Never main or master, never
forced, never a deletion. --note each push. Nothing else is sent: no pull requests, comments, issue changes or merges;
draft those and --ask the human.
