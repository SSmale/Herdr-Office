# 0002: SSH deploy key per floor, passed by GIT_SSH_COMMAND

Status: Accepted (human, 2026-12-09)

## Context and problem
FA-001 gives each floor its own GitHub token, but `git push` over SSH uses the human's key, which reaches every
repo. A floor can therefore still push anywhere the human can. Only the manager pushes and the guard limits what it
may push, so this is defence in depth, not the only barrier.

## Options
1. **Deploy key per repo, `GIT_SSH_COMMAND` per floor** (recommended). GitHub ties a deploy key to one repo. `start-floor.sh`
   exports `ssh -i <key> -o IdentitiesOnly=yes -o IdentityAgent=none` to that agent only.
2. **`~/.ssh/config` host alias per floor** with a deploy key each, and a remote URL using the alias. Same key
   model, but edits the human's global config and changes remote URLs, so it breaks the agent's worktrees if a remote is renamed.
3. **Do nothing**: rely on the guard and branch protection. No setup, but a floor's agent could push elsewhere with the human's key.

## Decision (proposed)
Option 1. It reuses FA-001's per-floor environment mechanism, touches no global config, and a floor without a key
is handled by the same rule as a missing token.

The human added: every floor with a public repo needs a key scoped to its repo and to the actions it may perform.
A deploy key is read-only or read-write, so "actions" means that choice (a floor that never pushes gets a read-only key);
finer limits stay with the guard and the token's scopes (FA-001).

## Consequences
- Good: the floor's SSH reach is one repo; nothing changes outside the agent's environment.
- Cost: one key and one deploy key setup per repo; the private key is a passphrase-less file the agent can read (same as its token).
- Revisit if a floor needs several repos (then a machine user, not a deploy key).
