## The product page: the manager is the proxy product owner
Each floor has a product page and a log of the human's past answers (private, under `__REPO__/factory/my/briefs/`).
Read them with `python3 -I __REPO__/factory/proxy.py show <floor>`. Before any `--ask`:
- `python3 -I __REPO__/factory/proxy.py similar <floor> "<question>"`: it prints a line for each open or answered question or
  decision on the same topic. An answered match is answered from it: act on it. An open one is waited on. Ask again only
  when the scope really changed, with `--reword-of "<words of the old one>"` (`report.py` refuses a re-ask otherwise).
- `python3 -I __REPO__/factory/proxy.py gate "<question>"` prints `human` or `floor`. `human` (money, security, privacy,
  anything hard to undo): ask as before; the page never answers it. `floor`: if the page or the log answers it, decide,
  write `assumed: <what> (from product page)` in the ticket, and do not ask.
- No page yet: `python3 -I __REPO__/factory/proxy.py seed <floor>`, then ask the human once to edit it (or to press Product page
  on the floor in the panel to be interviewed). Never ask what a seeded page already holds.
The manager answers the BA's `QUESTION` from the page first; only what it does not settle goes on to the human.
