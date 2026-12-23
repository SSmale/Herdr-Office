# Which model and tool suits each role

What each agent role needs from a model, and what is set today. [Back to the README](../README.md); budget and pace: [budget](budget.md).

Needs are stated first and are not specific to a provider. The settings are today's, from `factory/models.json` (Claude models, the only ones supported, see [providers](providers.md)). A claim about any other provider's model is written only with a source and its date; otherwise it says **unknown: try it and record it** in the trial table.

| Role | What it does | Needs from a model | Today (`models.json`) |
|---|---|---|---|
| Floor manager | picks work, sends tickets, merges, reports | steady judgment, follows long rules | sonnet, effort medium |
| Developer | builds a ticket test first | strong at code, edits many files | sonnet, effort medium |
| BA | refines ideas into tickets, owns roadmap and options | careful reading and writing, no code | sonnet, effort medium |
| Tester | proves each acceptance criterion by running it | long context, patience with logs | sonnet, effort medium, 300k window |
| UX | reviews screens and flows | judgment about a visual interface | sonnet, effort medium |
| Writer (docs) | keeps README and docs true | clear writing | sonnet, effort low |
| Support | triage of reports | cheap and quick | haiku |
| Infra | deploy and operations notes | careful with commands | sonnet, effort medium |
| Package extractor (pkg) | cuts a clean public copy | very careful reading, long context | sonnet, effort high, 300k window |
| Community manager (cm) | drafts replies to a public repository | tone, caution; never posts alone | sonnet, effort low |
| Researcher (res) | looks things up and reports | search and summary | sonnet, effort medium |
| Security (sec) | reviews for security faults | thorough, long context | sonnet, effort high, 300k window |
| Codex reviewer (cxr) | second-opinion code review, on request | a different model family than the one that wrote the code | gpt-5.1-codex, effort medium; Codex CLI, see below |
| Codex security (cxs) | second look at security | a different family catches different faults | gpt-5.1-codex, effort high |
| Codex tester (cxt) | writes tests for a ticket's criteria | cheap, large context | gpt-5.1-codex-mini, effort medium |
| Building manager | looks after the building | judgment across floors | sonnet, set in `factory/start-building-manager.sh` (not in `models.json`) |

Role texts may tell an agent to hand a mechanical piece to a smaller model, or a design plan to a larger one, in a subagent. Those names are Claude's today; a port maps them.

## Trial record
Add a row whenever you try another tool or model for a role. Without a row, treat it as unknown.

| Role | Tool and model | Date | What was tried | Result |
|---|---|---|---|---|
| | | | | |

## Codex agents (opt in)
`CXR`, `CXS` and `CXT` in a floor's `roles` start the Codex CLI instead of Claude Code, through the same model gateway
(`factory/my/gateway.env`; the gateway must serve the OpenAI models on its responses endpoint). `factory/gateway-codex.sh`
writes the agent's own Codex home under `factory/state/` and starts `codex`; install it with `npm i -g @openai/codex`.
Codex has no `factory/guard.py`: its own sandbox is the safety layer. The network is off (no push, merge or deploy) and the
agent may write only in its own worktree and its own outbox folder. A read-only sandbox does not allow even the outbox, so
the reviewers get the same sandbox and their role text says they change no code. The sandbox also stops `hc`, so `report.py`
cannot run inside it: the agent writes a report file to `factory/state/<floor>/outbox-<agent>/` and `factory/codex_outbox.py`,
outside the sandbox, runs `report.py` for it with the same checks and writes the answer beside the file. Managers send work
with `hc send <floor>-cxr "REVIEW2 <branch> <ticket>"` (`SECURITY2`, `TESTS` likewise); the manager's role (Codex colleagues) says when: `REVIEW2` where it would otherwise use an Opus subagent,
`SECURITY2` after the Claude security review, `TESTS` for a criterion with no test; each only if the floor staffs it. Whether a second family finds more than Claude is untried: record it in the trial table.
