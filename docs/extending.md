# Where things can be changed

A map for changing a part of the factory, for a person or an agent. [Back to the README](../README.md).

| To change | File | How to check | Safe? |
|---|---|---|---|
| Where the usage numbers come from | the two files in [usage numbers](#usage-numbers) | `python3 factory/budget.py <floor>` prints go or hold with the reason | yes |
| Which model and effort each role uses | `factory/models.json` | start the agent again (`factory/restart-agent.sh`); see [models](models.md) | yes |
| Pace, weight, weekly limit | `factory/my/budget.json` or the panel's Pace button | `budget.py <floor>` | ceilings need the human's OK |
| The coding tool launcher | `factory/start-floor.sh` and the other `start-*.sh` | start one floor and `hc ls --table` | needs care; see [providers](providers.md) |
| Rules that stop an agent's actions | `factory/examples/claude-hooks.json`, `factory/guard.py`, `factory/permit.py` | `factory/check.sh` | **needs the human's OK** |
| What each role does | `factory/roles/*.md` (shared parts start with `_`); `__REPO__` is filled in at start | restart that agent | yes; permissions and merge rules need the human's OK |
| Floors | `factory/my/floors.json`, or `python3 factory/add_floor.py` | `hc ls --table` | yes |
| The panel | `factory/mods/factory/` | the panel check in `factory/check.sh` | yes |
| Generated files (`claude-hooks.json`, `front-desk-hooks.json`, `layouts/factory.json`) | edit the file in `factory/examples/`, then run `factory/setup.sh` | the generated file changed | yes |

Every Claude-specific part, with what it does, why, and what replaces it, is listed in [providers](providers.md). To swap one:

1. Find its entry there; note what it does and why, since the replacement must do the same job.
2. Change only that file. Anything under hooks, `guard.py`, `permit.py` or permissions needs the human's OK first.
3. Check with the command in the table above, then `factory/check.sh`.
4. If the new part reads or writes a file other parts use (`limits.json`, `tokens.json`), keep that file's shape; then nothing else changes.

Run `factory/check.sh` after any change (`CHECK_NO_PANEL=1` without Herdr).

## Usage numbers
With a model gateway, `factory/gateway_usage.py` is already such a writer: see [install](install.md#6b-a-model-gateway-instead-of-a-claude-login-optional).

`budget.py` decides whether a floor may start new work. It only **reads** two files, so any program that writes them can replace the Claude-specific writers (`factory/limits.py` and `factory/tokens.py`). This is how to use another token-usage source.

`factory/state/limits.json`:
```json
{"five_hour": {"used_percentage": 54, "resets_at": 1797814800},
 "seven_day": {"used_percentage": 7,  "resets_at": 1798401600}}
```
- `used_percentage` is 0 to 100 of the limit you want to pace against; `resets_at` is epoch seconds or an ISO-8601 UTC string. A window whose `resets_at` is past counts as unused.
- `five_hour` is the short window the pace uses; `seven_day` is the week. Map your tracker's windows onto these two names.
- Optional `samples`, a list of `[epoch seconds, percent]`, shows how fast the short window is being used.

`factory/state/tokens.json`:
```json
{"date": "2026-12-20", "floors": {"<floor id>": {"used": 0, "cached": 0, "opus": 0}}}
```
- `date` is today in local time; a file from another day counts as empty. One entry per floor id in `floors.json`. `used`, `cached` are token counts; `opus` is tokens on the most expensive model (write 0 if your tracker has no such split).

**Recipe for an agent:**
1. Find out how the work tracker reports usage (a command, a file or a web page). Ask the human if unknown; do not guess.
2. Write a small script that turns it into the two files above, written to a temporary name then renamed so a reader never sees half a file.
3. Run it on its own schedule, often enough that `limits.json` is never older than a few minutes.
4. Stop the Claude writers from overwriting it: the hooks call `limits.py` (the status line) and `tokens.py` (on prompts and on stop). Changing hooks needs the human's OK.
5. Check: `python3 factory/budget.py <floor>` gives a sensible go or hold with the right percentage in its reason.
