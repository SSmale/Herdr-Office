# How we work

One human, an AI assistant and a team of agents working on the factory itself. The aim is to use the human's
time and the agents' tokens well, and to leave a trail someone can pick up months later without an LLM.

## One source of truth per fact
| Fact | Lives in |
|---|---|
| What the factory does, how to run it | [README.md](../README.md) |
| How to set it up on a new machine | [install.md](install.md) |
| What is left to build | [docs/tickets/](tickets/): one ticket per item |
| Why a choice was made | [adr/](adr/) |
| Rules for working here | [CLAUDE.md](../CLAUDE.md) |
| Each role's instructions | `factory/roles/` |

Behaviour, `README.md` and the ticket's `status` change in the same commit. There is no separate status document.

## Questions to the human
Refine only what is in Next. At most 2 questions per sitting, and only for what is hard to undo, money or secrets.
Everything reversible is assumed with the recommended answer and written in the ticket as `assumed: <what> (why)`.

## The loop for each change
One change is one branch with conventional commits (`feat: …`, `fix: …`, `docs: …`).

Branches are named `<type>/<ticket>-short-name`, e.g. `feat/fa-001-gh-token`, `fix/fa-007-guard-env`. The type is
the commit type (`feat`, `fix`, `docs`, `chore`). Work with no ticket is `<type>/<topic>`, e.g. `docs/branch-naming`.
Never a `-2` copy: a name says what the branch is for, and a merged branch is deleted.
Prune merged branches with `python3 -I factory/prune_branches.py` (dry run; `--apply` deletes, `--remote` adds merged pull request branches on origin).
One pull request per ticket by default; a `merge/<ticket>-<ticket>` integration branch only when the tickets depend on each other.

1. **Clarify.** If "done" is unclear, settle it first and write it down. Skip this for small, clear changes.
2. **Test first** for logic with rules (guard, budget): a failing test, then the code.
3. **Gate.** `factory/check.sh` must pass: shell syntax, JSON validity, the unit tests and the panel check.
   Run it the same way whoever made the change.
4. **Review.** Someone other than the author reads the diff against what was asked.
5. **Merge.** The floor merges its own branch once review, UX/QA and the gate pass. Nobody pushes or deploys without the human.
   Changes to guard, permit, hooks, permissions or budget ceilings still need the human's OK first.

## A new feature works on a remote floor
A floor may live on another machine. A new feature that shows or changes a floor's tickets, docs, board, meetings,
messages, reports, history or spend must work on a remote floor too, or its ticket says why not (under `## Assumed`,
and the gap is listed in [remote-nodes.md](remote-nodes.md)). It reads and writes through the floor's `via`
(`run(via, ...)` in `factory/mods/factory/status.js`) or the state mirror, never a floor's files directly.
`factory/test_remote_access.py` fails on a new direct `readTextFile` in the panel; list it there with the reason only if
the file is the factory's own or mirrored. `factory/test_floor_reads.py` does the same for the Python scripts: a new use of a
floor's `path` or `checkout` fails with its file and line; use `board.root_of` or `hc exec --on`, or allow the file there with
its reason. A new feature uses the access layer, or its ticket says why not.

## Plan before building (FA-050)
A ticket that changes behaviour (category not `docs` or `chore`) has a plan beside it, `docs/tickets/<ID>.plan.md`: one screen with `## Outcome`, `## Steps`, `## Exercise` (the `herdr-app do` command that shows it works) and `## Not done`; Mermaid is allowed. Front matter `plan_for: <ID>`, `status: planned|approved`. The human opens it in the panel (`herdr-app do factory.plan-<ID>`), comments once and presses **Approve** or **Changes**; one press sends `PLAN REVIEW <ID>: approve|changes` and the comments to the floor's manager. One round: the owner revises with `> changed:` marks, then the dev builds; a second round only if the human asks. The dev does not start before `approved`. `factory/check.sh` (`python3 -I factory/plan.py check`) fails a ticket in doing, review or check without a plan or without `## Exercise`; `plan: none` in the ticket exempts it.

## Definition of done
- [ ] What was asked is met, and nothing more was added
- [ ] The ticket's `## The ask` is quoted verbatim; QA ticked `Done when` by running it, with a shot under `## Checked`; the merger ran `factory/check.sh` on the head being merged, in that session
- [ ] `factory/check.sh` passes
- [ ] `README.md` and the ticket match the new behaviour
- [ ] A change to what the panel draws is not done until shots of it (for the tower: 1, 3 and 9 floors, healthy and CI-red, cropped at full size) were taken and looked at by the dev and by QA, and a test measures the fit from the pictures (see `docs/retro-building-view.md`)
- [ ] A clip of a finished feature is recorded with `factory/clip.sh <name> <seconds>` (macOS `screencapture`, run around a `herdr-app do` script). It lands in `factory/my/clips/`, which is private and ignored: a clip is attached to the GitHub release or pull request by hand, and is never committed.
- [ ] A choice someone will later ask "why?" about has an ADR
- [ ] The feature works on a remote (machine) floor as on a local one: it goes through the floor's via and never reads a floor's files directly (see `docs/remote-nodes.md`). An exception only when there is no alternative, only the human may grant it, and it is logged in [exceptions.md](exceptions.md). Review and QA reject a feature without this
- [ ] Nothing personal is committed: `private/` stays out and `factory/my/` stays out of the public copy, and so do names, e-mail addresses and home paths
- [ ] Nothing is left behind: everything committed on the work branch and every branch pushed where the floor allows it; anything that cannot be is reported as blocked

## Where files live
Package files are committed and shared. `factory/my/`, `factory/state/`, `factory/inbox/` and `private/` are this machine's:
never in the public copy, and `state/` is never committed anywhere. An instance may track `factory/my/` in its own
private repository as a backup *(changes with the instance-files decision, [options K](options.md))*. The human's own
checkout of a floor's project is theirs; the factory only fast-forwards it when that loses nothing *(changes with
[FA-036](tickets/FA-036.md))*. See [install.md](install.md#where-each-kind-of-file-lives).

## Safety changes need the human
Changes to `factory/guard.py`, `permit.py`, hooks, permissions or budget ceilings need the human's OK before they
are written.

## Choosing a model
Use the smallest model that can do the job.

| Model | Use for |
|---|---|
| Opus | Judgement, design and risk: open design or security choices, hard-to-undo reviews |
| Sonnet | Normal implementation and review from a clear request |
| Haiku | Mechanical work with no choices: renames, moving files, wide searches |

## Saving tokens
- `CLAUDE.md` stays short: commands, rules and links.
- Read the part of a file you need, not all of it.
- Long logs and reports go to files, not into chat.

## Documentation
- Say the why, not only the what. Code must be maintainable without an LLM.
- Code comments: write self-documenting code. Comment only unusually complex logic, or why a non-obvious workaround is needed; never what the code does. Leave existing comments alone unless your change touches them; a floor-wide clean-up is its own ticket, when the human asks.
- Diagrams are Mermaid blocks beside what they explain.
- ADRs use [MADR](https://adr.github.io/madr/); see [adr/README.md](adr/README.md).
- Relative links only.
