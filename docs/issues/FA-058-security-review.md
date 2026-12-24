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
