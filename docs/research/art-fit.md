# New building art: what does not fit (2026-12-23)

The four sheets in the inbox folder `sprites-2026-12-23/` were looked at next to the current art (`factory/mods/factory/assets/cut14/`) and a
shot of the tower (`storey-large`, `storey-boss`, `rooftop`, `pane-*`). Sizes and positions are read by eye from the pictures, not from
pixel counts, so they are good to a few percent; the cut step will give exact numbers. Nothing here was cut or put in the panel.

Reference slant: the tower is 2:1 isometric (a rim edge falls one unit for two across, about 0.5). Storey body 740 wide in a 1152 picture.

## 1. windows.png: one doubt first, the rest fits
- **Slant looks swapped (needs a check before cutting).** The left column's panes rise to the right (frame top and sill both climb). The
  tower's left face falls to the right (windows 0 to 4 step down toward the front corner). The right column falls to the right, but the right
  face rises. So the columns may be the wrong way round for "left face" and "right face". The README names them by face, so this may be a
  naming slip; I did not guess. Cheapest check: cut one pane each way and shoot it (`herdr-app do factory.tower-1`).
- **State mapping fits.** Rows: dark, pale blue, green, yellow, red. Today `paneOf` gives green working, blue idle, yellow needs, red blocked, and
  null (a bare window) for anything else. Row 1 (dark) has no state today: it is the empty or off seat, so it would replace the bare window.
  Needs a rule: which status is "off" (an empty chair, a floor with no agent)? Red still wins over yellow.
- **Size and footprint do not fit as is.** The pane includes a thick frame and a sill that sticks out, about 140 by 250 of a 416 by 250 cell
  (aspect 0.56). Today's pane art is about 180 by 377 cut (aspect 0.48) and is laid exactly on the measured hole (`WINDOW_BOXES`, 52 by 109
  for the left face, 58 by 115 for the right). The new frame is wider than the hole, so it must be sized by its outer frame, not its glass, or it
  covers the wall around the hole. Expect new boxes for both faces.
- **Glow.** Each lit pane has a soft halo wider than the frame. On a wall with 5 windows 68 apart it will touch the next pane and lap onto
  the next storey's panes (storey step 71). Cut the halo off, or draw it small.
- **Noise.** Grey speckle around the panes (dots and blotches) is in the file. Clean it in the cut, or it shows as dirt on the wall.

## 2. balcony-lights.png: the premise is out of date
- **There is no balcony status window to remove.** UX-119 round 2 already took the panes off the Building's storey; its state is the lamp
  dot on its sign (`main.js` near line 1406, `storey-boss`). So "takes the place of the status window" has nothing to replace. Decide: do the
  lanterns replace the sign lamp, or sit beside it? Facts to feed (red = a failing CI or a Blocked, amber = Needs You, green otherwise) are
  fine and are the same facts the sign lamp could take.
- **The art already has two lanterns.** `storey-boss.png` has two small brass wall lanterns painted in, either side of the door (about 25 by 45
  of 998 by 700). New ones would sit on top of them and show both. Either paint the old two out in the storey picture or put the new ones
  exactly over them.
- **Size.** A new lantern is about 130 by 210 plus a halo of about 190 on its sheet. On the tower the old ones are about 18 by 33 on screen.
  At that scale the new brass detail is lost and the halo, not the lantern, shows.
- **Slant.** Both columns are drawn flat and front-on (an upright backplate). The tower's two faces are slanted, so a flat lantern looks stuck
  on. Fine at 18 by 33; visible if they are drawn larger.
- **Columns.** The README says the left column's arm hangs to the left. In the picture the left column's backplate is on the left and the
  lantern and its hook lean right. Treat the left column as "on the door's left" and check with a shot.
- Three rows (green, amber, red) are enough for the proposed three states. Noise as for the windows.

## 3. roof.png: fits, with three adjustments
- **Slant fits.** Its rim edges run about 2:1, like the storey tips and the current `rooftop`.
- **Footprint.** Rim about 1180 wide in a 1345 picture (current: 1083 in 1092), centred, so the existing rule (rim tips meet the storey tips,
  scale = body width over rim width) works. New constants are needed: rim width, tip height and front corner in `towerPlan`
  (`ROOF_TIP`, `RF`, and the front corner 546 by 548 now). The picture is 1345 by 736, so its aspect differs from 1092 by 616.
- **Edge thickness does not match.** Its skirt is a two-step lip about 60 high (about 5% of the rim width). The storeys' slab edge is about
  3.4%, and the current rooftop's about 2.3% before the wall. It will look chunkier than the plates below it, and it hides more of the
  Building storey's cornice. Ask for a thinner lip, or accept it.
- **The old roof shows a blue wall strip under the rim; the new one has none.** Nothing wrong, but the join to the dark Building storey
  changes: there is no matching colour strip any more.
- Stray dots around the picture, as in the other sheets.

## 4. remote-floors.jpg: fits the storey, but nothing feeds it
- **Slant, wall height and top plate fit.** Top edges run about 2:1; each slab has the same beige flat top and base plinth as `storey-large`.
- **Footprint is smaller.** Each slab is about 500 wide on a 576 half of the sheet; `storey-large` is 740 wide. Scale each cut by about 1.48.
- **Windows do not fit the pane boxes.** The slabs draw 5 windows on the left face and 3 on the right, and a router box covers the place
  of the 4th. The tower expects 5 and 4 (nine seats, `WINDOW_BOXES`). So a remote floor has eight seats, the window holes are in other
  places (new boxes for both slabs), and the seat for the covered window has nowhere to show.
- **Edge cut.** It is a JPEG on magenta: expect a magenta fringe at every edge (the JPEG blurs it), and the captions must be cut out.
- **State mapping has no data.** FINE or BROKEN would follow "the remote node is reachable". No such fact exists in the panel, and FA-064
  (remote floors) is parked, so there is no remote floor to show it on today. Also unclear: a BROKEN slab (orange-red) and a CI-red floor
  (red wall) are two reds; a remote floor that is both needs a rule.
- **For the human or manager, not me:** I did not ask the human about FA-064 (parked). The sheet can be cut for later, but there is nothing to
  see it on until a remote floor exists.

## Summary
| Sheet | Slant | Footprint | Edge | State mapping |
|---|---|---|---|---|
| windows | probably swapped columns, check | frame wider than the hole, new boxes | n/a | dark row needs a meaning |
| balcony lights | flat, front-on | tiny on the tower, old painted ones show | n/a | replaces the sign lamp, not a window |
| roof | fits | new rim constants | about 5% against 3.4%, chunky | n/a |
| remote floors | fits | scale 1.48, 8 seats not 9 | magenta fringe | no data, parked |

## Also
- `factory/cut.py` (the README's cutting tool) is not in this branch, only in the running checkout; the cut cannot be tried from here.
- Images are cached by path: a new version folder (`cut15`) in `main.js` and `text.js` together.
