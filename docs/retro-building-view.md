# Retro: why the building view (UX-107, UX-119) shipped wrong three times

Written 2026-12-23 by the manager. Facts are from the tickets and `git log`; no blame, only what changes.

## What happened
- UX-107 (larger floor) was marked done. The human then found the tower misaligned in the running panel (UX-119, round 1).
- UX-119 went through five rounds of fixes (tags, then tint, then panes, then red storey, then the Building's own storey). Each round was marked "checked" and each time the human found new faults in the running panel.
- Round 2 faults found after round 5 was "checked": the roof is squashed, panes are not on their holes, red panes on a CI-red floor (never wanted), the foundation steps against the lowest storey, the Building's storey is plain instead of the ornate art.

## Why (causes, in order of weight)
1. **Nobody looked at the picture closely.** The QA evidence for round 5 says "the 1-floor shot was only taken, not inspected closely". Shots were about 4 MB, kept out of the repository, and nobody cropped to the tower. A pane 3 px off a hole cannot be seen on a whole-panel shot.
2. **Acceptance criteria could pass while the picture was wrong.** "Each window shows a pane" and "roof, storeys and foundation meet" are true of a picture that still has a visible step. There was no number: no measured pane-to-hole offset.
3. **A decision was made without the human's art as the check.** "On CI-red every pane is red" was written into the ticket as a decision by the building manager. The older screenshots show windows never changed colour on CI failure. Nobody compared against them.
4. **Floor counts in the criteria missed the cases that break.** The criteria asked for 1, 3 and 7 floors; the human uses 9. The red variant was shot only at 3 and 7.
5. **Fixes were tested by unit tests of the code, not of the drawing.** `test_panel.py` passed every round: it checks the data (which pane colour, how many storeys), not that a pane sits on its hole.
6. **Rounds were fixed one symptom at a time.** Each round changed what the last complaint named and did not re-check the whole tower against the art.

## What changes in the way of working
These apply to every ticket that draws something (category `ui`, or `fix` on a view).
1. **No `done` without looked-at shots.** The dev and QA each take shots at the counts the human uses (1, 3 and 9 floors), healthy and in the failing state, cropped to the thing at full size, and each names what they saw. "Taken" is not "looked at": the evidence says what was checked and what was not.
2. **Alignment is a measured test.** Where art is placed on art, a test computes the offset from the pictures (hole centres from the image, not by eye) and fails above 1 px.
3. **Check against the art and the old screenshots before deciding behaviour.** A ticket that changes how something looks compares with the README screenshots and the human's art first; a decision that is not in the art or the human's words is `assumed:` and asked, not decided.
4. **Criteria name the pass state of the picture, not the code.** For example "no storey top shows at the roof corners", not "roof and storey meet".
5. **After a second round on one ticket, stop and re-read the whole brief.** The manager reopens it against the full art and the previous rounds' complaints together, not the newest complaint alone.
6. **Evidence the human can open.** Shots QA relies on are linked from the ticket by a path that exists (cropped, under 1 MB).

## Follow-up
- Rule 1 and 2 are added to `docs/how-we-work.md` (definition of done for UI work).
- The QA and dev role texts need a line for rule 1; role text changes go through the building manager.

## Added by the dev (round 2)
- One fixed pane size could not fit both walls: the right wall's holes are bigger than the left's. Panes now use the measured hole boxes (`factory/windows_measure.py`).
- Tests checked source text (a name in main.js), not the picture; the 1 px fit test replaces that.
- A rule that changes what the human sees (a colour, a state) is asked, not assumed, when the ticket does not state it.
