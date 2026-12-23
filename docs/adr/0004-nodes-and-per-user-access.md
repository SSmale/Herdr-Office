# 0004: Several nodes, each user reaching only their own

Status: Proposed (tried on one Mac with containers, with the app and a fake GitLab)

## Context and problem
The factory runs on one machine. We want several machines (nodes), each running `herdr-core`, and several people,
each seeing only the nodes they are allowed to. A person uses the Herdr app and `hc` to reach their nodes. Later, work
reaches floors through GitLab (comments on merge requests and tickets) that each node's `hc` polls, so a person sees
the floors on their nodes plus their own local ones.

## Options
1. **Access is the ssh key (recommended).** A node trusts the keys of the people allowed on it. Each person adds the
   nodes they can reach to their own `hc` (`hc machine add`); a node they cannot log in to is simply not in their list.
   No new service, and revoking a key revokes access.
2. **A shared list with permissions in the factory.** One place says who sees what. More to build and to trust, and the
   node would still need to enforce it.
3. **One shared login for everyone.** Nothing separates people.

## Decision
Option 1 for the trial. Each person has their own key and their own `hc` machine list. `hc machine add --install` puts
`hc` on a node that has none.

## What was shown
Three Linux containers as nodes, two people: person 1 holds keys for nodes 1 and 2, person 2 for nodes 2 and 3.
Each could run a command on exactly their own nodes through their own `hc`, and got "unknown machine" for the third. The Herdr app, opened once per person with its own app home, listed exactly
that person's nodes (person 1: nodes 1 and 2; person 2: nodes 2 and 3) beside "This computer".

![Person 1's app: nodes 1 and 2](../../screenshots/nodes-user1.jpg)

![Person 2's app: nodes 2 and 3](../../screenshots/nodes-user2.jpg)

## Consequences
- Good: no new component; the rule is the one ssh already enforces; node 2 is shared by both without extra work.
- Cost: a person's machine list is local to them, so "which floors can I see" is the union of their nodes and nothing
  checks it centrally. Giving someone access means adding their key to the node by hand.
- Found: `hc`'s socket path must be short (the limit is about 100 bytes), so a person's home folder for the test
  needs a short path. `hc machine add` reads the user's real ssh config, not `$HOME`, so use `--via` with the key.
- Tried with a fake GitLab (a small local server) and a factory script per node that polls the projects its node holds
  and writes each new comment as an inbox message: a comment on project A reached only the nodes holding A, B only the
  nodes holding B, and a second poll made no duplicates. Not tried: real GitLab, tokens, replies back, rate limits. Next
  step is to hand the poller to the Herdr floor as an idea.

```mermaid
flowchart LR
  U1[Person 1<br/>app + hc] --> N1[Node 1<br/>herdr-core]
  U1 --> N2[Node 2<br/>herdr-core]
  U2[Person 2<br/>app + hc] --> N2
  U2 --> N3[Node 3<br/>herdr-core]
  G[(GitLab, later)] -. polled by hc .-> N1
  G -. polled by hc .-> N2
  G -. polled by hc .-> N3
```
