# Audit of three builds the human called wrong

2026-12-24. Source: the human's own words in the factory inbox and BL-092 (quoted below), compared with the tickets.
Nothing here was rebuilt from memory. One fix ticket per build; each quotes the ask and has a checkable "done when".

## 1. The terminal and PROMPTS.md epic

**The human's words.** The only words naming this are "the terminal and PROMPTS.md epic". Earlier, separate messages:
"The terminal still not working on 0.92", "Remote terminal view", "terminal.peek failed for the remote floors".
No message of theirs mentions a file called `PROMPTS.md`; the repository has none. `UPSTREAM-PROMPTS.md` appears
only in [FA-072](tickets/FA-072.md) (publish the nodes work upstream), a different job.

**What shipped.** Terminal work is split over FA-082, FA-083, FA-084, UX-140 and FA-107 (remote terminals, chat
logs, live attach, the Terminal button). `docs/permission-prompts.md` and `factory/promptlog.py` (UX-080) count
permission prompts.

**What differs.** Cannot be told. It is not clear which "epic" is meant, nor what was wrong with it. It looks like
two different things joined by "and" (a terminal fix, and something about prompts).

**Not guessed.** Fix ticket [FA-118](tickets/FA-118.md) is `refine` and holds the quotes only. It needs the human to say what they asked for and what is wrong.

## 2. The store room

**The human's words.**
- BL-092 "Filing cabinet": "Subjects that are not projects, each with its own memory, costing nothing while shut".
- 2026-12-11: "I have added some sprites and mockup for the basement storage idea to the folder."
- 2026-12-24 19:22: "clicking on the door should take you to the storeroom, where there is a basement looking floor and then the filing cabinets are different projects that are not repos".
- 2026-12-24 19:20: "the Door for the store room should be something on the floors. it is meant to be on the wall between the whiteboard and the plan".
- 2026-12-24 20:10: "you have got the storeroom feature all wrong."

**What shipped.**
- [UX-149](tickets/UX-149.md): a read-only list of old reports and messages (an archive), with a flat picture.
- [UX-152](tickets/UX-152.md): the door moved to the floor wall.
- [UX-153](tickets/UX-153.md) (ready, not built): a basement where cabinets are README folders. That was a guess.

**What differs.** BL-092 is about subjects that are not projects, each with its own memory. UX-149 built an archive
of old chat. It was not read against BL-092 (its source cites a later message, not BL-092). The mockup under
`design/sprites/` was not used to place anything. UX-153 guessed the meaning of "projects that are not repos".

**Unclear.** What a cabinet holds, how one is made, and what "its own memory" is. Fix ticket
[UX-158](tickets/UX-158.md) holds the quotes and the picture; the missing answers stay open for the chat the human asked for.

## 3. The break room

**The human's words.**
- [UX-066](tickets/UX-066.md): a break room for reference and pinned answers.
- 2026-12-24 19:39: "the break room is meant to have a door on the floors, between the right edge and the plant, this then links to the breakroom empty sprite and then build the room from the furniture sprites".
- 2026-12-24 (audit list): "the break room".

**What shipped.** UX-108 put a wooden door on the FLOORS rail. [UX-150](tickets/UX-150.md) (review) put one flat picture
behind the list. [UX-154](tickets/UX-154.md) (ready, not built) moves the door and builds the room from furniture.

**What differs.** The door is on the rail, not on the floor wall. The room is one flat picture, not the empty room
sprite with furniture placed on it. UX-154 already covers both; it fits their words.

**Unclear.** What goes in the room is only "reference and pinned answers" (UX-066, older words); they may want
something else. Fix ticket [UX-159](tickets/UX-159.md) takes UX-154's scope and adds a "done when" on their words.

## Held until the human replies
UX-149 to UX-154 (store room and break room): no more dev work. UX-153 and UX-154 are marked `refine`; UX-151 is left as it is.
