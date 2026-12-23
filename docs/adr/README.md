# Architecture Decision Records

ADRs use the [MADR](https://adr.github.io/madr/) format. Each is short: context, decision, consequences.

- Files are numbered: `NNNN-short-title.md`, starting at 0001.
- Add one only for a choice already made that someone would ask "why?" about. Not for routine changes.
- An accepted ADR is never edited. To change a decision, add a new ADR that supersedes it, and mark the old one
  "Superseded by NNNN" in this table.

| # | Decision | Status |
|---|---|---|
| [0001](0001-adopt-how-we-work-and-adrs.md) | Adopt a written way of working and ADRs | Accepted |
| [0002](0002-ssh-deploy-key-per-floor.md) | SSH deploy key per floor, via GIT_SSH_COMMAND | Accepted |
| [0003](0003-proxy-product-owner.md) | Proxy product owner: a product page and decisions log per floor | Accepted |
| [0004](0004-nodes-and-per-user-access.md) | Several nodes, each user reaching only their own | Proposed |
