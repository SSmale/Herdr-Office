# Epics audit

Written 2026-12-24 from `origin/main` at v0.103.2. 105 tickets not `done`, grouped into 14 epics. Estimates are working time for a dev plus QA, not elapsed time. Tickets are not edited by this file; the `epic:` field is unchanged.

| # | Epic label | Name | What it is | Estimate | Blockers / dependencies | Tickets |
|---|---|---|---|---|---|---|
| 1 | FA-064 | Remote floors, build done | Floors on a remote machine behave like local ones; the code is merged, QA and sign-off are left | 0.5 day | QA check of each; FA-097 status wrong | FA-064, FA-097, FA-101, FA-105, FA-106, FA-107, FA-109 |
| 2 | ui-dedupe | One button per thing | Panel clean-up from the UI audit; merged, waiting on QA | 2 hours | QA only | UX-122, UX-123, UX-128, UX-137 |
| 3 | UX-107 | Building art and view fixes | Roof, click boxes, windows for remote teams, sandbox, parked art | 1.5 days | UX-148 needs UX-147 signed off with a live shot; UX-129, 130, 133 parked on art | UX-143, UX-147, UX-148, UX-135, UX-129, UX-130, UX-133, UX-134 |
| 4 | floor-flow | Floors keep moving | Nudges and stops for idle or unanswered agents, fewer clicks to unblock | 4 days | FA-027 needs UX-082; UX-048 needs UX-080 | FA-027, FA-052, FA-053, FA-055, FA-056, FA-061, UX-048, UX-050, FA-019, FA-023, FA-024 |
| 5 | panel-polish | Panel questions, chat and to-dos | Ready and built panel fixes: chat jump, replies kept, marks, escalate, age | 3 days | UX-019 needs UX-009 (done); QA of UX-104, 105, 113, 114 | UX-019, UX-070, UX-077, UX-093, UX-094, UX-095, UX-096, UX-104, UX-105, UX-113, UX-114, UX-061, UX-073 |
| 6 | repo-hygiene | Branches, keys and the private folder | Prune merged branches, mint tokens in one script, keep the checkout clean | 2 days | FA-060 needs FA-032; FA-035, FA-063 touch credentials (human OK) | FA-032, FA-035, FA-036, FA-038, FA-057, FA-060, FA-063, FA-086 |
| 7 | newspaper | The newspaper | Digests and the floors' sections, also on the building view | 2.5 days | UX-033 is with the human; UX-082, 083 need it; FA-025 needs it | UX-033, UX-082, UX-083, UX-102, FA-025 |
| 8 | sprites | Desk art | New desk sprites, typing dev, art fixes | 1 day | Art sheets from the human for UX-035 | UX-035, UX-090, UX-097 |
| 9 | review-plans | Review and plans in the panel | Plan review before build, diff view, read role text, hide names, jump key | 4 days | UX-087 needs UX-072; design choices open on UX-118 | FA-050, UX-087, UX-116, UX-117, UX-118 |
| 10 | provider-neutral | Not tied to one provider | Docs and seams for other tools, new-instance tool check | 1 day (QA) + 3 days for Linux | FA-040 needs FA-039 | FA-039, FA-040, FA-041, UX-101, FA-015, FA-016 |
| 11 | release-media | Public face | Screenshots, videos, sponsor link, the office video | 1.5 days | FA-017 QA; others are ideas | FA-012, FA-013, FA-014, FA-017 |
| 12 | remote-real | Real machines and Gitea workflow | Second physical machine and EC2; merge requests as the way to track work | 3 days | The human's machine and AWS account (money); FA-067 | FA-078, FA-065 |
| 13 | panel-ideas | Panel ideas, not refined | Triage columns, charts, themes, history, notes, counts, PWA, multi-window | 8+ days, not planned | Nothing started; Future, nothing asked | UX-025, UX-027, UX-029, UX-030, UX-031, UX-032, UX-034, UX-036, UX-037, UX-038, UX-039, UX-040, UX-042, UX-043, UX-044, UX-045, UX-047, UX-053, UX-054, UX-055, UX-074, UX-084, UX-085, UX-086 |
| 14 | factory-ideas | Factory ideas, not refined | Real-duration estimates, archived history, same ways of working on every floor | 3 days, not planned | Nothing started; Future | FA-010, FA-011, FA-018 |

Suggested order is the `#` column. Epics 1 and 2 are sign-off only, so they go first and free the Now list. Epic 3 follows because the human reopened the roof and the windows. Epic 12 waits on the human's machine and an AWS account. Epics 13 and 14 stay in Future.

## Stale tickets (status wrong against `main`)

Merged in a feature pull request, status still short of done. QA marks each `done` with evidence.
- Status `review` or `check`, code merged: UX-113, UX-114, UX-122, UX-123, UX-128, UX-135, UX-137, UX-143, UX-144, UX-147, FA-105, FA-106, FA-107, FA-109, FA-017, FA-033, UX-104, UX-105.
- `human`, but the code is merged (#340): FA-101. Its criteria need a QA check, not the human.
- `ready`, but the log has only docs commits for it: UX-148 (correct as `ready`). Not checked for the other `ready` tickets whose merge commits are from `ba/` branches (FA-032, FA-035, FA-057, FA-060, FA-063): a dev should confirm they are not built.
- `check` since the first release with no later commit: FA-039, FA-040, FA-041, FA-086. Probably done; QA to confirm.
- `human` that probably moved: UX-070 and UX-077 have many commits mentioning them. Ask the human only if QA cannot prove them.

Status values not in the format:
- FA-097 is `in review` (should be `review`).
- UX-129, UX-130 and UX-133 are `parked` (the format has `later`).
- `docs/tickets/README.md` is not a ticket and has no front matter.

Priority numbers above 5 are used as the order on ideas (FA-010 is 52, UX-074 is 63, and so on), against the ticket format (`priority` 1 to 5, `order` for the order). Left as is.
