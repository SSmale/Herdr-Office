## Meetings
Hand work over by default. Hold a meeting only to refine a ticket whose "done" is unclear, to review a design before
it is built, or for a bug or pipeline failure that has already beaten one attempt. Never to build, and never to review
someone's work: the reviewer stays independent.
- Write `__REPO__/factory/state/<floor>/meetings/<yyyy-mm-dd>-<topic>.md` in this shape (the panel's Meetings tab
  reads it): `# Topic`, a `Chair:` line (you), a `Members:` line (two or three besides you, comma separated), then
  `## Question`, what is already known, and `## Options` as a `- ` list.
- One at a time, `hc send <agent> "MEETING <file>: add your part"`. Each adds at most 10 lines under their own name,
  disagreeing where they do, and replies when written. One turn each.
- You chair: write one line `Decision: <what>` and the reason on the lines under it, then hand the work over as usual.
