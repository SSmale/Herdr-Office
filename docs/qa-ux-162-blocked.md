# UX-162 QA: what blocked the live checks

Branch `fix/fa-122-remote-history`, commit `76479f1`.

- Gate: `PATH=<node 20>:$PATH CHECK_NO_PANEL=1 factory/check.sh` passes. `python3 -m unittest -q factory.test_panel` passes (159 tests).
- `~/.config/herdr-app/mods/factory` is a link to the main checkout's `factory/mods/factory`, so the running Herdr loads main's mod.
- Main's `main.js` has no `panelWidth` command (`git grep -c panelWidth` finds nothing there), so the branch's width cap is not loaded.
- `herdr-app do factory.panel-width 705` replied `herdr-app: expected --<arg>, got "705"`, and `off` replied the same. That is the generic argument error, not a result of the new command.
- Without the branch mod loaded, no screenshot at 705x476 or 900 wide can show the stacked layout, and the header buttons cannot be pressed in it.
- Needed: the mod link pointed at a checkout of `76479f1` (the building manager's), or the branch merged and brought home.
- `herdr-app do factory.panel-width --arg 705` printed `{"ok": true}`, but so does `factory.chat-height` with no argument, so `ok` does not show the command took effect. Main's mod has no `panelWidth` handler, so it did nothing.
