# UX-162 QA result: fails the narrow building view

Branch `fix/fa-122-remote-history`, commit `76479f1`. The gate and `test_panel` pass (159 tests).

## How it was tried
- `factory.panel-width --arg 705` only changes the layout decision (clipboard: `width: 705`, `narrow: yes`). The panel is not drawn narrower, so those shots look wide and prove nothing.
- Real shots: the Herdr window was resized with `osascript` (System Events, `set size of window 1`) to 705x476, 899x700, 900x700 and 1200x800, then restored to 1728x999. Shots with `herdr-app shot` in `factory/state/herdr/shots/ux162/`.

## Findings
1. FAIL, 705x476 and 899x700 (`f-building-705x476.png`, `g-building-899.png`): the building pane is 330 px high, so the art gets about 218 px. The floor cards are squashed to about 28 px each: their names and statuses print over one another, and the tower is cut off at the bottom. This is the overlap the ticket asked to remove.
2. OK: the header wraps onto a second row at 705 and at 899, no button is cut off.
3. OK: the stack order (building, then floor or gazette, then inbox) and the 900 break point (`h-building-900.png` is the wide layout).
4. At 900x700 with the gazette open, the wide layout squeezes the gazette to one word per line and clips its title (`h-building-900.png`). It is the unchanged wide layout, so it may not be new: not compared with main.
5. Not done: button presses at 705 (the narrow view needs a fix first), the inbox list scroll, and the 1200x800 before and after comparison (`i-building-1200.png` taken on the branch only; there is no pre-change shot).

## To fix
Give the building pane in the stacked layout enough height for its cards (about 13 floors at 28 px each is too small), or scroll the pane, or drop the cards to a compact list at narrow width.

## Retest on `ux/162-audit` (ca0d9dc)
Shots in `factory/state/herdr/shots/ux162b/`, taken by resizing the real window (window restored to 1728 wide).
- Better: at 705x476 the floor cards no longer overlap one another and the tower shows (`b-building-705.png`).
- Still fails: each card is about 30 px high and clips its own text. The floor name sits on the card's top edge and the status line ("idle", "1 blocked", "2 working") is cut in half, and long names are cut ("Smale.Co…", "Budget tr…"). The cards are not readable, so the ticket's "no clipped list" is not met.
- 1200 wide is the unchanged three-column layout and reads fine (`a-1200.png`).
- Not checked: `factory.gazette` at 705 left the building view shown (`e-gazette-705.png`), so no gazette shot; button presses and the inbox scroll are still not done.

## Retest 3 on `fix/ux-162-cards` (25de257)
Shots in `factory/state/herdr/shots/ux162c/`, real window resized to 705x476 (wheel events sent with a small swift helper), window restored to 1728 wide.
- Pass: the floor cards are now large and readable (`a-building-705.png`: "Building / idle", "Herdr / 1 blocked · 3 working"). The header wraps, no button cut off.
- Pass: the header's Settings button (`herdr-app do factory.settings`) opens the page at 705 and it reads and scrolls inside the pane (`b-settings-705.png`).
- Pass: scrolling the page moves from the building pane to the floor pane (`d-scroll1.png`) and on to the inbox (`k-scroll.png`).
- Fail (inbox, probably): at the bottom of the page the inbox pane shows the send box, NEEDS YOU and the top of NEEDS SUPPORT, then ends. Wheel events over the pane in either direction left the shot byte for byte the same (`l-inbox-scroll.png`, `m-inbox2.png`, `n-inbox-up.png`), so YOUR TO-DO and the rest of the list could not be reached. The wheel events are synthetic, so a human should confirm that the inbox pane scrolls inside.
- Not tried: the building pane's own scroll to the lower floor cards, as no command scrolls it and the wheel moved the page instead.
- Gazette at 705: `factory.gazette` leaves the top of the page on the building, as the gazette is a pane further down the stack; not shot. At 900 wide the wide layout is unchanged from before this ticket and the gazette is squeezed to one word per line, with the title clipped (`c-gazette-900.png`), which predates it.

## Retest 4 on `fix/ux-162-cards` (11f6173)
Shots in `factory/state/herdr/shots/ux162d/`, window 705x476, then restored to 1728 wide.
- Pass, inbox: `factory.scroll-inbox bottom` puts `after: offset: 1536 content: 1878 view: 342` on the clipboard: the list scrolls to its end inside the pane. `page-bottom` / `gazette-705-bottom.png` shows YOUR MESSAGES to the end.
- Pass, gazette at 705: it is a full-width pane under the building (`gz-2.png`), title and columns readable, nothing clipped.
- Pass, page: `scroll-page bottom` offset 8 to 824 of 1212, view 365.
- FAIL, building: `factory.scroll-building bottom` gives `before: offset: 0 content: 256 view: 256 | after: offset: 0 content: 256 view: 256`, so the pane never scrolls, yet it shows only the Building and Herdr cards over the large roof art (`scroll-building-top.png`, `scroll-building-bottom.png`). Gamma, Beta, Alpha and the floors below them cannot be reached or seen at 705x476. Either the pane must scroll (the content height is measured as the view height), or the cards need to fit.

## Retest 5 on `fix/ux-162-cards` (3b69e8a)
Shots in `factory/state/herdr/shots/ux162e/`, 705x476, window restored to 1728 wide.
- Better: `factory.scroll-building top` now reports `content: 1141 view: 256`, so the drawing keeps its full height and the pane has room to scroll.
- FAIL: `factory.scroll-building bottom`, read after 4 s, still reports `after: offset: 0`, and the shot (`scroll-building-bottom.png`, `b2-bottom.png`) shows the roof with only the Building and Herdr cards. The lower floors are still not reached.
- Likely cause (`factory/mods/factory/main.js` line 505 to 508): the building scroll has `kids: 1`, and `bottom` calls `scroll_to_item(kids - 1)`, which is item 0, the same as `top`. A single tall child cannot be scrolled to its end by item. Setting the offset to `content - view` (or scrolling to the end by offset) would reach it.
- A wheel scroll over the pane (swift helper) was tried too: no change in the reported offset.

## Retest 6 on `fix/ux-162-cards` (3c85f57): pass
Shots in `factory/state/herdr/shots/ux162f/`, window 705x476, restored to 1728 wide.
- `factory.scroll-building bottom`: `before: offset: 0 content: 1142 view: 256 | after: offset: 886 ...`; the shot (`a-bottom.png`) shows the MilkVend card, the entrance and the Meeting room card. `scroll-building top` returns to offset 0.
- Real wheel (a swift helper with Herdr frontmost): the pane moved to offset 200 and 300, and middle floors (Beta, Alpha) show readable (`f-mid2.png`). When the pane reaches its end the wheel carries on to the page.
- A wheel sent while Herdr was not frontmost did nothing: the helper needs `osascript -e 'tell application "Herdr" to activate'` first.
- Earlier passes still hold: header wraps, floor cards readable, inbox scrolls (`scroll-inbox bottom` offset 1536 of 1878), gazette reads at 705.
