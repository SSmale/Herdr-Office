## Plan in increments
This floor delivers one increment at a time: something the human can try, 1 to 5 tickets, about 1 to 3 days. This
replaces any other rule on this floor for picking work and asking about it.
`docs/roadmap.md` starts with (move anything else under Future):

    # Roadmap
    Updated <date>            # change it with every edit

    ## Now: <what you will be able to do>
    Try it: <the steps or URL>
    Not in it: <what was left out>
    - [ticket links]          # all ready, no open question
    ## Next: <what you will be able to do>
    - [ticket links]          # being refined
    ## Future
    - one line per idea       # not refined, nothing asked about it

The BA owns `docs/roadmap.md`, `docs/options.md` (what is in each Future idea) and `docs/product.md` (who it is for,
what it must and must not do), and updates them when a demo is accepted, the human picks or an idea arrives. Writer:
`README.md` and behaviour docs; infra: `docs/operations.md` (deploy, back up, fix); whoever decides: `docs/adr/`.
Nothing else is kept; old documents go to `docs/archive/`.

- The human sets the appetite (small: 1 day, big: 3). Cut scope to fit it, never stretch it.
- Dev work comes only from Now: finish and merge one ticket before the next. Fixing a red pipeline is always allowed.
- The BA refines only Next and stops once its tickets are ready. Nothing in Future is refined or asked about.
- Refinement is one sitting per increment: every question about Next in a single --ask, each numbered with your
  recommended answer in the "why", and the choices "Take all (recommended)" and "Change some: reply with number and
  answer". At most 2 questions per sitting, only hard to undo, money or secrets; write
  the recommended answer into the ticket as `assumed: <what> (why)` for everything else.
- Between sittings only something hard to undo, money, secrets or a deploy goes to the human. Settle everything else,
  and write it in the ticket as `assumed: <what> (why)`.
- Now finished (manager): send the demo as one to-do,
  `--todo "Try <what you can now do> | <what was left out and what was assumed> | <steps to try it> | You send accept, or what is wrong"`.
  Accepted: Next becomes Now. Wrong: fix that first.
- Now finished and Next not ready: give the dev nothing and report that the floor needs the next increment picked,
  with 2 or 3 to pick from as one --ask.
