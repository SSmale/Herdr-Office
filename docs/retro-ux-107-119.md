# Retro: why UX-107 and UX-119 shipped wrong three times

The building view was reported wrong after UX-107, after UX-119 and again after its fifth QA round.

## What went wrong
- **Fit was judged by eye.** Offsets of a few pixels between panes and window holes, roof and storey, foundation and storey are easy to miss in a shot and obvious to the person using it. Nothing measured them.
- **One fixed pane size and hand-estimated centres.** The right wall's holes are bigger than the left's; a single 19x40 pane could not fit both.
- **A rule was invented.** Red panes on a CI-red floor were added from a reading of the ticket; windows never did that. The assumption was written in the ticket and never put to the human.
- **Shots were evidence, not inspection.** Shots were taken and described, but the defects (roof corner slivers, double ledge at the base) were not looked for at full size; 9 floors and the Building's own storey were not shot at all in earlier rounds.
- **Tests checked source text** (a name appears in main.js) rather than the picture.

## What changes
- A fit has a measured test: hole boxes come from the picture by `factory/windows_measure.py`, and a test fails over 1 px. New art that must align gets the same.
- No "done" for a drawing change without shots at 1, 3 and 9 floors, healthy and CI-red, cropped to the subject at full size, looked at by the dev and again by the QA role, who write what they saw per defect class (roof, panes, foundation, odd storeys).
- A rule that changes what the human sees (a colour, a state) is asked, not assumed, when the ticket does not state it.
- The definition of done in `docs/how-we-work.md` carries the shots line.
