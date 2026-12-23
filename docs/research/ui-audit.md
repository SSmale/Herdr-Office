# Panel UI audit: duplicated buttons and actions

Read from `factory/mods/factory/main.js` (2850 lines, v0.72.1) on 2026-12-23. Not shot: this is a reading of the code.
The human thinks the same thing is reachable in several places. It is, in 7 places below; each has a ticket.

## Screens and what is on them

| Screen | Opened by | Buttons and actions |
|---|---|---|
| Top bar | always | For You total (opens the oldest question), Changelog, Reload, Your Profile |
| Building Overview (left) | always | + Add Floor, ‹ (slim), the tower: a sign and a wall per floor and the Meeting Room, meters |
| Rail (slim building) | ‹ | one card per floor and the Meeting Room, › (grow) |
| Floor header (right) | a floor | Start/Restart Floor, Demo, Stop Demo, Drafts, Board, Product Page, Tickets, Break Room, Settings, History or Meetings, Pace, ✕ |
| Floor body | a floor | desks (click opens that agent's chat), Needs You cards, To-Do cards, Your Messages, Manager Notes, Spend, message box |
| Needs You card | a floor | Later, Dismiss, Out of Date, Terminal, Copy, Copy Link; the card opens the answer dialog |
| To-Do card | a floor | Done, Read, Message, Copy, Copy Link |
| Your Messages | a floor | a row opens the Reader; Mark All as Read; held rows: Send Now, Cancel, Follow Up |
| Reader | a message | Send Reply, Mark as Read, Star, Stop Waiting, Close |
| Answer dialog | a card | Previous, Next, Close, Undo, Dismiss Question, Out of Date, Send Later toggle, Send Answer or Hold for Later, a Copy per command |
| Chat | a desk | Hide/Show Tool Calls, Terminal, Close, New Messages, Send; its now-bar: Answer or Terminal |
| Tickets / Board | Tickets, Board | Floor picker, Workflow/Backlog/Docs, Up, Down, Park as Later, Comment, doc tabs, Close |
| History | History, Meetings | Reports/Meetings tabs, floor chips, Close |
| Notes | All Notes | Back, floor chips |
| Settings | Settings | steps, Ignore Until Reset, Pace per floor, Close |
| Break Room | Break Room | Open, Unstar, links, Close; pin view: Back, Unstar |
| Drafts | Drafts | Cancel, Send / Confirm Send, Close |
| Add Floor | + Add Floor | Cancel, Ask the Building Manager, Add, Add and Start |
| Gazette | the paper | Later Edition, Earlier Editions, Minimise, Mark as Read |
| Reload popup | the manager | Reload, Not Now |

## Duplicates found

| # | Same thing | Where | Verdict | Ticket |
|---|---|---|---|---|
| 1 | Board and Tickets open the same screen (Board is Tickets pre-set to this floor; the screen has its own floor picker) | floor header | Remove Board; Tickets opens the current floor. Keep the `factory.board-<floor>` command as an alias | UX-128 |
| 2 | Tickets, Break Room, Settings, History are building-wide but sit in every floor's header | floor header | Move Tickets, Break Room, Settings to the top bar; keep History in the floor header, one button | UX-128 |
| 3 | Meetings button and History button open the one History screen (which has Reports/Meetings tabs) | floor header | One History button; the Meeting Room opens it on the Meetings tab | UX-128 |
| 4 | Pace is set in the floor header and in Settings (per floor) | header, Settings | Keep it in Settings only (it is a setting); drop the header button | UX-128 |
| 5 | Terminal twice on the chat screen: the chat's own bar and the now-bar under it. A third on every Needs You card | chat, card | Chat keeps one Terminal (header); the now-bar keeps Answer only; the card keeps Terminal | UX-123 |
| 6 | Dismiss and Out of Date on the card and again in the answer dialog; Copy on the card and a Copy per command in the dialog; Copy and Copy Link twice per card | cards, dialog | Card: Answer, Later, Dismiss. Out of Date, Copy, Copy Link only in the dialog. Dismiss and Out of Date stay distinct (Dismiss tells the asker nothing; Out of Date sends STALE) | UX-124 |
| 7 | The word Later means four things: park a question (card), Send Later (hold a message), Later Edition (gazette), Park as Later (ticket) | card, dialog, gazette, board | Rename: card Later is To-Do; keep Send Later; gazette Newer Edition; ticket Park | UX-125 |
| 8 | The same state said two ways: tower signs show ✎ ◌ and a count, the rail says "drafts", "waiting", "replied" | tower, rail | One wording and one badge set | UX-125 |
| 9 | Back, ‹ Back and Close for the same "leave this screen" (Notes, Break Room pin, Docs) | various | Close leaves a screen; Back steps up inside one | UX-125 |
| 10 | Add and Add and Start | Add Floor form | One Add with a Start Now tick | UX-126 |
| 11 | A floor picker built three times: Tickets, History, Notes (Notes is entered from All Notes in a floor's own card) | three screens | One picker | UX-127 |

## Looked at and kept

- Sign, wall and rail card all open a floor: three targets, one action, by design (the tower is the picture; the rail is its slim form).
- A desk click opens the chat; a Needs You card opens the dialog: different things.
- Reload (top bar) and the Reload popup: the popup is the manager asking, the button is the human.
- Mark as Read in the Reader, Mark All as Read in Your Messages and the gazette's Mark as Read: three different lists.
- Close on each screen: one per screen is right; ✕ and ‹ in the building header fold the panes, not a screen.
- Send Later toggle on the message box and in the dialog: the same control, each where its text box is.

## Order

UX-128 first (the header is what the human sees all day), then UX-123, UX-124. UX-125, UX-126 and UX-127 can go any time.
The six tickets touch different functions of `main.js` (header in `render`, chat in `chatView` and `nowBar`, cards in `alerts`, `todo`
and `dialog`, wording in `rail`, `paperView` and the Notes, Break Room and Docs views, the form in `addForm`, pickers in
`showTickets`, `historyView` and `notesView`): they can be built in parallel; the one shared file is `docs/using.md`.
