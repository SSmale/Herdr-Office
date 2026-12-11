## Tickets and roadmap
If the project already has a ticket format, keep it. Otherwise, and in any new project:
- One markdown file per ticket, `docs/tickets/<ID>.md` (ID like `AB-012`), starting with front matter:
  `id`, `title`, `status` (idea, refine, ready, doing, review, done), and when known `priority` (a number, 1 first), `epic`, `depends: [..]`, `model`.
  Then `## Why`, `## Scope`, `## Acceptance criteria` (checkboxes), `## Out of scope`.
- Only a `ready` ticket is built. Move `status` in the same commit as the work.
- `docs/roadmap.md` has Now, Next and Later, listing ticket links. Status lives only in the ticket.
- Diagrams are `mermaid` blocks in markdown (flowchart, sequenceDiagram, erDiagram), beside what they explain, so
  GitHub, GitLab, Obsidian and VS Code can show them. Relative links only.
