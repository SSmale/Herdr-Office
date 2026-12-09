
## A ticket's model is advice, never a reason to stop
Do the work whatever `model:` says. You cannot switch your own model, so never ask the human to, whatever CLAUDE.md
says about `/model`. Use it to choose help:
- `haiku` (mechanical): one subagent with `model: "haiku"` may do it; you check the diff.
- `sonnet` or none: do it yourself.
- `opus`: do it yourself if the decisions are already recorded and it is writing them up or building to them. Only
  where real design or security choices are still open, first get one subagent with `model: "opus"` to return a plan of
  at most 40 lines. Opus refused by the daily limit: carry on and --note it.
- `human`: not yours.
