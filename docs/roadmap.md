# Roadmap

Updated 2026-12-18

## Now: trust, finished (3 of 4): undo, button feedback, queued messages
About 2 days. The human's order (2026-12-13): Herdr is the top floor; the aim is to use the tool, not build it. Each ticket's `priority:` is the order of work. Increment 1 (refresh safety, one hit area, no cut-off text, answered messages) was accepted 2026-12-15; the demo before it (UX-057 and the rest) is ticked.
Status: UX-071 and UX-079 are done. UX-070 and UX-076 are built and merged (v0.27.1) and wait for QA on the live panel. UX-077 waits for you to try it. Nothing left to build in Now.
Try it:
1. Press a button that undoes something: Undo appears inline on the card in place of the pressed buttons. (UX-077)
2. Press any panel button: it changes look at once, shows `Sending…` while it works, and failures show in red. (UX-070)
3. Send a message from the panel: it is queued and the timer delivers everything for one agent as one message; Send now still delivers at once. (UX-076)

Not in it: auto-sending the recommended answer, an animated spinner, the file room (BL-092).

- [UX-077](tickets/UX-077.md): Undo inline, replacing the pressed buttons (the human tries it before it is done)
- [UX-070](tickets/UX-070.md): every button shows a pressed and a working state (merged v0.27.1, in QA)
- [UX-076](tickets/UX-076.md): panel messages are queued and delivered in one batch per agent (merged v0.27.0, in QA)

## Next: fewer interruptions (the time savers)
First, two small fixes: [UX-081](tickets/UX-081.md) app replies are queued when the manager is at a prompt (priority 8, ready), and a docs fix, ready for a developer: [FA-026](tickets/FA-026.md) docs no longer point at `factory/backlog.md` or say the human merges (priority 6, haiku). The time savers, in the human's order (2026-12-14): [UX-062](tickets/UX-062.md) one chat history per agent, [UX-063](tickets/UX-063.md) tool commands hidden in the chat, [UX-033](tickets/UX-033.md) newspaper digests (all ready). Also, in order and refined when they reach Next: [FA-021](tickets/FA-021.md) (in review), [UX-080](tickets/UX-080.md) count permission-prompt stops, then UX-048 answer permission prompts from the panel (if still wanted), UX-050 flag stale messages to the floor manager; then one place to see work: [UX-075](tickets/UX-075.md) (tickets screen with the Board tab), [UX-046](tickets/UX-046.md) (built, awaiting QA), [UX-028](tickets/UX-028.md) (in review), [UX-078](tickets/UX-078.md).

## Future
Not refined, nothing asked about them. Order of work is each ticket's `priority:` (1 first): after the above, (community manager FA-020 and FA-022, break room UX-066, notes UX-026 or files UX-073), then the rest; parked last: themes and office life, art, the PWA, Linux, videos, sponsor link, charts, counts. The full list is [the ticket list](tickets/README.md).

- [FA-011](tickets/FA-011.md): Old history is archived
- [FA-012](tickets/FA-012.md): Screenshots in release notes
- [FA-013](tickets/FA-013.md): Videos of finished features
- [FA-014](tickets/FA-014.md): Sponsor link on the public repository
- [FA-015](tickets/FA-015.md): Linux
- [FA-010](tickets/FA-010.md): Time estimates from real durations
- [FA-018](tickets/FA-018.md): Ways of working are the same on every floor
- [UX-025](tickets/UX-025.md): Merge queue count per floor
- [UX-055](tickets/UX-055.md): Caretaker desk shows the metrics graphs
- [FA-016](tickets/FA-016.md): Reference copy of the app
- [FA-017](tickets/FA-017.md): Video of the office
- [UX-026](tickets/UX-026.md): Manager notes you can read back
- [UX-027](tickets/UX-027.md): Office life and themes
- [UX-029](tickets/UX-029.md): Counts on History and Meetings
- [UX-030](tickets/UX-030.md): Floor order shown
- [UX-031](tickets/UX-031.md): Floor warnings sit on the floor
- [UX-032](tickets/UX-032.md): History you can follow
- [UX-034](tickets/UX-034.md): Charts of work and tokens
- [UX-036](tickets/UX-036.md): A web app that installs (PWA)
- [UX-037](tickets/UX-037.md): Notes button
- [UX-038](tickets/UX-038.md): Light and dark
- [UX-039](tickets/UX-039.md): Live pill and profile button
- [UX-040](tickets/UX-040.md): Floor status panel
- [UX-041](tickets/UX-041.md): Settings page
- [UX-042](tickets/UX-042.md): Needs you pops out
- [UX-043](tickets/UX-043.md): History shows what is still open
- [UX-044](tickets/UX-044.md): Needs you keeps its place
- [UX-045](tickets/UX-045.md): Feedback on a question
- [UX-047](tickets/UX-047.md): Send receipts
- [UX-048](tickets/UX-048.md): Answer permission prompts from the panel
- [UX-049](tickets/UX-049.md): Sidebar: one line per message, collapsible
- [UX-050](tickets/UX-050.md): Flag messages with no reply after a day to the floor manager
- [UX-051](tickets/UX-051.md): Leave your answers out of the message list
- [UX-052](tickets/UX-052.md): Move tickets, notes and tokens out of the inbox
- [UX-053](tickets/UX-053.md): Triage columns: needs you, to review, in flight
- [UX-054](tickets/UX-054.md): Single "To: floor" picker
- [UX-064](tickets/UX-064.md): send snailmail at any time, with a clear mark
- [UX-065](tickets/UX-065.md): mark a question out of date and record why it lingered
- [UX-066](tickets/UX-066.md): a break room for reference and pinned answers
- [FA-019](tickets/FA-019.md): every floor suggests its own next ideas
- [FA-020](tickets/FA-020.md): a community manager for public repositories
- [UX-068](tickets/UX-068.md): Follow up on, or cancel, a held message
- [UX-069](tickets/UX-069.md): NEEDS YOU opens as a stack with previous and next
- [UX-072](tickets/UX-072.md): Full role names, and read a role's text and the project's CLAUDE.md in the panel
- [UX-073](tickets/UX-073.md): Open in Finder on a file shown in the panel
- [UX-074](tickets/UX-074.md): Herdr over more than one window
- [FA-022](tickets/FA-022.md): Sprites for the community manager role
- [FA-023](tickets/FA-023.md): One name for the caretaker and for the building manager
- [FA-024](tickets/FA-024.md): A message tells the manager its text, not just a file path
- [FA-025](tickets/FA-025.md): a monthly release-notes summary in the newspaper (after UX-033)

- [UX-023](tickets/UX-023.md): Keep an agent's chat after /clear
- [UX-019](tickets/UX-019.md): Chat messages show who sent them and when
- [UX-008](tickets/UX-008.md): Reply from the message dialog
- [UX-060](tickets/UX-060.md): Send a comment to the business analyst from a ticket
- [UX-059](tickets/UX-059.md): The panel shows its version and links to the changelog
- [UX-061](tickets/UX-061.md): A setting for the desk shuffle
- [UX-035](tickets/UX-035.md): Art fixes

Pick a letter for after this. [What is in each](options.md).

| | You will be able to | Size |
|---|---|---|
| **A** | Reply where you read a message | small |
| **B** | Not slip up or miss that a floor is waiting | small (now) |
| **C** | Clear all your questions in one sitting | big |
| **D** | See what needs you without scrolling past clutter | big |
| **E** | Not lose or miss things: drafts, alerts, age, errors | big |
| **F** | Watch and steer agents from the panel | more than one increment |
| **G** | Stretch the usage limit further | big |
| **H** | Hand the factory to someone new | small |
| **I** | Enjoy the office: themes, meeting room | more than one increment |
| **J** | Use the herdr-world ideas: send receipts, prompts, triage | more than one increment |

Small is about 1 day, big about 3. Parked: deploy approval, other machines.
