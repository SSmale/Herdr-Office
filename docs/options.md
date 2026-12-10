# What you can pick next

One section per letter in the [roadmap](roadmap.md). Nothing here is refined except where a ticket is linked.
"UX 2" to "UX 11" are the findings of the panel audit; #numbers are rows in the
[factory backlog](../factory/backlog.md). Sizes: S under an hour, M half a day, L more.

## A. Reply where you read a message (small)
- [UX-008](tickets/UX-008.md), ticket ready: reply from the message dialog. M

## B. Not slip up or miss that a floor is waiting (small)
The audit's own suggestion for what to do first.
- UX 2: Dismiss and Done take one click with no way back; ask for a second press. S
- UX 3: a floor's sign shows one state, so "blocked" hides "for you"; show both, with a total in the header. S
- UX 4: a desk's NEEDS YOU bubble opens the terminal; open the question instead. S
- The answer box's Cancel button keeps what you typed; call it Close. S

## C. Clear all your questions in one sitting (big)
- UX 5: "1 of 3", Skip, Later, Terminal and Copy inside the answer box. M
- UX 9: close with Escape, tick choices with number keys (first check the panel toolkit can). M
- Answer an agent's permission prompt from the panel.

## D. See what needs you without scrolling past clutter (big)
- UX 6: the side column is narrow, with small text and five buttons on each question. S-M, after UX 5
- UX 8: NEEDS SUPPORT sits below messages and to-do, and shows when empty. S
- UX 11: ticket, note and token boxes mostly cannot be clicked or folded. S
- One line per message, collapsible like to-do.
- Move tickets, manager notes and tokens out of the inbox, to the floor view or a "Floor" tab.
- Replace the floor buttons above the message box with one "To: floor" picker.
- Do not list your answers as messages unless the reply says something new.
- Drop a message that has had no reply after a day.
- Triage columns: Needs you, To review, In flight.

## E. Not lose or miss things (big)
- Keep typed drafts across a panel restart.
- Sounds or phone push when a reply arrives.
- UX 10: show how old each question, to-do and message is. M
- UX 7: errors in red that stay; success notes that clear by themselves. S
- Attach a longer file of detail to a question.

## F. Watch and steer agents from the panel (more than one increment)
- The Board button opens the board inside Herdr, not in a text editor. S
- Manager notes full screen, with key lines highlighted (#25).
- Check that a message sent to an agent arrived, and say so if unsure.
- Chat view of an agent beside its terminal, with a "Now" bar.

## G. Stretch the usage limit further (big)
- One floor at a time spends the 5-hour window (#60).
- Roles start only when needed (#61).
- Hold messages when the limit is high (#26).

## H. Hand the factory to someone new (small)
- Retake the README screenshots; best after B to D change the panel. S
- A new project's brief written by interview (#30).

## I. Enjoy the office (more than one increment)
- Office life and seasonal themes (#27).
- A meeting room where you can watch a problem being talked through (#33).

## J. The herdr-world suggestions (more than one increment)
From https://github.com/IvoryHeart/herdr-world (MIT). Each is also listed under F, C or D above.
- **Chat view** (F): beside an agent's terminal, built from the session transcript, not the screen, with a "Now" bar
  (status, running tool). Readable on a phone.
- **Send receipts** (F): after a send, check the agent's transcript and mark it arrived, unsure or misdelivered.
  Never resend by itself.
- **Permission prompts** (C): answer them from the panel. Recognised menus only, whole request shown, answer tied to
  that exact prompt and refused if stale.
- **Triage columns** (D): Needs you, To review, In flight.

## Parked
- Deploys with an approval button, per project: until a project has users (#12).
- Agents on other machines (#16).
