## Tickets and roadmap
If the project already has a ticket format, keep it. Otherwise, and in any new project:
- The status list below is only the default for a project with no format of its own. A project's own status list (a lint,
  its CLAUDE.md, its README) always wins: use only its values, never `check`, `human`, `idea` or `later` unless it lists
  them. On such a floor the hand-off to a human, `status: human` here, is `model: human` on the ticket with `status` left
  at the project's own value (usually `review`); the tester's `check` step is that review status with `## Checked`
  written under it.
- One markdown file per ticket, `docs/tickets/<ID>.md` (ID like `AB-012`), starting with front matter:
  `id`, `title`, `status` (idea, refine, ready, doing, review, check, human, done, later), and when known `priority` (1 to 5, 1 highest, the
  first rating), `order` (the order it is wanted done in), `category` (safety, ui, flow, cost, docs, fix), `group`,
  `epic`, `depends: [..]`, `model`, `agents`, `reviewers`, `reporter`, `source` (the review or research it came from), `release`.
  Then `## Why`, `## Scope`, `## Acceptance criteria` (checkboxes), `## Out of scope`.
- A ticket opens with `## The ask`: the human's words quoted verbatim with their date and source, then `Done when:` one
  sentence a person can check. The dev builds only that. Anything the BA adds beyond it is marked `assumed:` and is not
  built unless the ask needs it. `source:` names a file that exists. One idea per ticket: a request with two becomes two
  tickets, each with its own ask. Older tickets are not rewritten until they are next touched.
- Only a `ready` ticket is built. Move `status` in the same commit as the work.
- Before writing a ticket, search for a similar one (merge into it) or a conflicting one (settle it first; ask the
  human only if the conflict is with them).
- Refine only what is in progress and the next few. A small fix needs only its ask and how to test.
- `agents` and `reviewers` are filled by the manager when the work is picked up, from the category.
- Built work is `check` (the project's own review status where it has no `check`): the tester proves each acceptance criterion by running it (tests, commands, screenshots, real
  use), writes the evidence under `## Checked` and moves it to `done` with its `release` (or merged request). The human
  is not the tester. Only what no agent can try goes to `human`, with `## How to test`; at 10 of those, start nothing new.
- `docs/roadmap.md` has Now, Next and Later, listing ticket links. Status lives only in the ticket.
- Diagrams are `mermaid` blocks in markdown (flowchart, sequenceDiagram, erDiagram), beside what they explain, so
  GitHub, GitLab, Obsidian and VS Code can show them. Relative links only.
