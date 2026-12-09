# 0001: Adopt a written way of working and ADRs

Status: Accepted

## Context and problem
Work here is done by agents and a human who may return after weeks away. Decisions lived in chat and commit
history, so the reasons were hard to find, and each session re-derived the rules.

## Decision
- Keep [how-we-work.md](../how-we-work.md): branches, definition of done, one source of truth per fact, and this
  repository's gate (`factory/check.sh`). It stays under about 100 lines.
- Record decisions as numbered MADR files in `docs/adr/`. Accepted ones are never edited, only superseded.

## Consequences
- Good: reasons survive, and a newcomer can read two short files instead of the history.
- Good: no new dependencies; plain markdown.
- Cost: a small amount of writing, and the ADR index must be kept in step.
