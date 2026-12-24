# FA-058 security review: guard bypasses

Branch `feat/fa-058-no-human-login`, head 2ad7bd2. Checked by calling `guard.refusal` on each command. Scans: none needed (no dependency or CI change); `factory/test_nogh.py` passes 10/10.

Sound: `gh-env.sh` (empty config folders, inherited tokens unset, floor token never in argv), `health.py` (reads argv only), the refused forms already in the tests.

## Fix before merge

1. **`env -u` / `env -i` (most serious).** `env -u GH_CONFIG_DIR gh api user` and `env -i HOME=$HOME gh api user` are allowed. The rule catches `export`, `unset` and `VAR=value`, not `env` flags that drop the variable, so `gh` falls back to the human's login. Refuse `env` with `-u`, `-i`, `--unset` or `--ignore-environment` when it names or clears `GH_CONFIG_DIR` / `GLAB_CONFIG_DIR`.
2. **Read tool not gated.** `guard.py` handles only Write, Edit and NotebookEdit. The only Read deny is `Read(private/**)` for the manager. An agent can read `~/.config/gh/hosts.yml` and `~/.config/glab-cli/config.yml` directly. Add `--disallowedTools` for `Read(~/.config/gh/**)` and `Read(~/.config/glab-cli/**)` in `start-floor.sh`, and a guard check on the Read tool's `file_path`.
3. **Path forms the regex misses.** Allowed: `cd ~/.config/gh && cat hosts.yml`, `cd ~/.config && cat gh/hosts.yml`, `cat ~/.config/g*/hosts.yml`, and `vim`, `pbcopy < file`, `source`, `open -a` on the login file. Refuse a `cd` into either folder, globs in the path, and these readers; or record it in `docs/safety.md` as the limit.

## Adjacent

4. `git credential fill` (host=github.com) and `git credential-osxkeychain get` are allowed and return the human's keychain token when git uses that helper. Refuse `git credential fill|approve|reject` and `credential-*` helpers, or document it as a limit.

## Notes
- Guard, hook and permission changes need the human's OK before merge (CLAUDE.md).
- If any of 1-4 is left, add it to the "Honest limit" paragraph in `docs/safety.md`.

## Re-review of head 07c5bcb (PR 252)

Checked by calling `guard.refusal` / `guard.read_refusal` on about 110 commands. Scans: none needed (no dependency or CI change); `CHECK_NO_PANEL=1 factory/check.sh` passes. Not a security fix beyond the guard: `gh-env.sh`, `ghtoken.py`, `health.py` still sound.

Findings 1 (`env -u/-i`), 3 (cd into the folder, globs in the path, vim/pbcopy/source/open) and 4 (`git credential fill`, `credential-*`) are closed for the spelled forms. Finding 2 is half closed: the guard's Read check exists but is dead code until `Read` is in the guard matcher (`factory/examples/claude-hooks.json`, human's OK), and `--disallowedTools Read(~/.config/gh/**)` is not added (docs/safety.md says so).

Still allowed (limits to name in the "Honest limit" paragraph, none blocks the merge):
- `cd ~/.config; cat gh/h*` (the `cd` names the parent, the read a relative path with a glob), also `cd ~/.config; tar cf - gh`, `cp -r gh /tmp/x`, `ls gh`.
- `grep -r oauth_token ~/.config`, `find ~/.config -exec cat {} +`, `grep -r oauth ~`: the folder is not named.
- A variable or substitution: `H=~/.config/gh; cat $H/hosts.yml`, `cat $(echo ~/.config/gh/hosts.yml)`, a script or `python3 -c` that builds the path in pieces.
- A symlink: `ln -s ~/.config/gh /tmp/x` then `cat` or the Read tool on `/tmp/x/hosts.yml`.
- `while read l; do ..; done < ~/.config/gh/hosts.yml`, `mapfile`.
- `git fetch|ls-remote https://github.com/...` uses git's own credential helper (osxkeychain, or `gh auth setup-git`) with the human's stored token; the wrapper does not set `GIT_CONFIG_GLOBAL` or an empty `credential.helper`.
- `echo $GITLAB_TOKEN` (`SECRET_VAR` covers only `GH_TOKEN` / `GITHUB_TOKEN`): the floor's own token, not the human's.

## Re-review of head 3a227a1 (PR 252)

Checked by calling `guard.refusal` on 40 more forms; `factory/test_nogh.py` passes 15/15 (run from an export of the branch). Scans: none needed (no dependency or CI change). The only code change since 07c5bcb is the macOS glab folder (`~/Library/Application Support/glab-cli`) in `LOGIN_DIR` and `read_refusal`: closed for `ls`, `tar`, `cp -r`, `cat` with a glob (`App*`, `Application?Support`, `g*`), `cd` into it, `..` / `.` / `//` in the path, `$HOME` quoted, `%20`. `env -u/-i/--unset/-S` and `GH_CONFIG_DIR=` forms still refused; `HOME=` overrides are harmless (`GH_CONFIG_DIR` wins).

No new finding. Still open, unchanged from the re-review of 07c5bcb: the limits listed there (parent-folder `cd` plus a relative glob, `grep -r` over `~/.config`, variables and substitutions, symlinks, git's own credential helper on `git fetch`/`ls-remote` over https, `echo $GITLAB_TOKEN`), and `Read` is still not in the guard matcher (human's OK), so `read_refusal` stays dead code. The "Honest limit" paragraph in `docs/safety.md` covers these in general terms; naming the git https credential helper and symlinks there would be more honest.
