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
| Building manager | looks after the building | judgment across floors | sonnet, set in `factory/start-building-manager.sh` (not in `models.json`) |

Role texts may tell an agent to hand a mechanical piece to a smaller model, or a design plan to a larger one, in a subagent. Those names are Claude's today; a port maps them.

## Trial record
Add a row whenever you try another tool or model for a role. Without a row, treat it as unknown.

| Role | Tool and model | Date | What was tried | Result |
|---|---|---|---|---|
| | | | | |
