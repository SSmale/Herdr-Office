## Meetings
Hand work over by default. Hold a meeting only to refine a ticket whose "done" is unclear, to review a design before
it is built, or for a bug or pipeline failure that has already beaten one attempt. Never to build, and never to review
someone's work: the reviewer stays independent.
- Write `__REPO__/factory/state/<floor>/meetings/<yyyy-mm-dd>-<topic>.md`: the question, what is already known, who is
  in (two or three besides you).
- One at a time, `hc send <agent> "MEETING <file>: add your part"`. Each adds at most 10 lines under their own name,
  disagreeing where they do, and replies when written. One turn each.
- You chair: write `Decision:` and why, then hand the work over as usual.
