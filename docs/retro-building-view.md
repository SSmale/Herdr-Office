# Retro: why the building view shipped wrong three times

Updated 2026-12-23. Tickets: [UX-107](tickets/UX-107.md), [UX-119](tickets/UX-119.md), [UX-120](tickets/UX-120.md).

## What happened
1. UX-107 (the larger floor) was merged with its own criterion, "shot of the building with 1, 3 and 7 floors", unchecked: the ticket later said the criteria were not checked drawn.
2. UX-119 fixed the fit, but still went out wrong: roof over a dark band, markers off the windows, squashed labels.
3. It was rewritten once the human's window panes were found never to have been used: the code drew tags and a tint instead of panes.
4. UX-119 went out again with the roof corners, pane offsets, red floors and foundation line still wrong (UX-120).

## Why
- **No one looked at the picture before "done".** Tests and the gate pass on code that draws a wrong picture; nothing in the gate sees pixels.
- **The ticket said the wrong thing.** Mine (the BA's): UX-119 first said "no new art is coming" and "markers on painted windows", written from a second-hand description of the idea instead of the human's art files. The panes were in the folder; I had not opened it. Two corrections later the ticket matched what the human meant.
- **"Windows line up" was judged by eye.** No measured check existed, so each round found new offsets.
- **The shot, when taken, was the dev's own** and not looked at by someone else against the criteria.

## What changes (proposed; the manager and the human confirm)
- A ui ticket is not `check` or `done` without drawn shots at 1, 3 and 9 floors, healthy and red, cropped at full size, looked at by the QA role, attached before the PR.
- A criterion about alignment gets a measured test (a script reading the pictures), not "looks right".
- The BA opens the art files named by the human before writing a ticket that says what art exists or does not.
- A third report on the same view stops the line: the next ticket is written with the human's own words quoted and the shots agreed first.
