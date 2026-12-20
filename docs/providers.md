# What is tied to one tool

Today the factory runs Claude Code only. This page says where, and what a different coding tool would take. Facts below are read from this repository; anything about another tool is **unknown: check that tool's own documents**. [Back to the README](../README.md).

| Area | Where | What it relies on | A port would take |
|---|---|---|---|
| Starting an agent | `factory/start-floor.sh` and the other `start-*.sh` | the `claude` command and its flags (`--model`, `--effort`, `--permission-mode`, `--settings`, `--strict-mcp-config`, `--name`) | a launcher for the other tool; its flags are unknown |
| Safety rules | `factory/guard.py`, `permit.py`, generated `claude-hooks.json` (from `factory/examples/`) | Claude Code hooks before and after tool calls, on prompts, on stop, on notifications, and a status line. The main safety layer | the largest part. A tool without such hooks cannot be fenced the same way; unknown for other tools |
| Chat, tokens, audit | `chat.py`, `tokens.py`, `audit.py`, `promptlog.py` | Claude Code's transcript files under `~/.claude/projects/` | a reader for the other tool's transcripts |
| Budget and pace | `limits.py` (writes), `budget.py` (reads) | the plan's usage limits, which Claude Code passes to its status line | any source that fills the two files in [extending](extending.md#usage-numbers) |
| Models | `factory/models.json`, the role texts | names such as `sonnet`, `haiku`, `opus`; effort; context window | a mapping per tool; see [models](models.md) |
| Project instructions | `CLAUDE.md` in each project | Claude Code reads it on start; other tools may read a different file (unknown) | a copy or link under the other name |
| Front desk | `desk.py`, Remote Control | the Claude app | out of scope for a first port |
| **Not tool-specific** | Herdr and `hc`, the panel, tickets, roadmap, git flow, the content of the role texts | | nothing |

The workflow and documents are neutral; the launch, hooks, logs and limits are not. A port is a large piece of work, mostly the safety hooks. It is not planned.

**What a tool needs to be fenced like today** (what this repository relies on): a way to run code before and after each tool call and to refuse one; a way to name a working folder; a transcript to read; a usage limit to read. If a tool lacks one, say what replaces it before using it for a floor.
