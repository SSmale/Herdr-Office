# sourced by every agent-facing git wrapper (ND-017 F5): the ONLY way the agent's shell reaches git.
# Fixed environment: no system/global config, no hooks, no fsmonitor, explicit GIT_DIR/GIT_WORK_TREE (nothing inherited can redirect git);
# refuses to run when the checkout holds a nested .git (a planted repo config could otherwise run commands).
: "${FLOOR:?FLOOR not set}"
W=/home/herdr/work/$FLOOR
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_EXEC_PATH GIT_SSH_COMMAND GIT_ASKPASS GIT_EXTERNAL_DIFF GIT_PAGER GIT_EDITOR GIT_SEQUENCE_EDITOR PAGER EDITOR
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_DIR="$W/.git" GIT_WORK_TREE="$W"
export GIT_CONFIG_COUNT=3 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null GIT_CONFIG_KEY_1=core.fsmonitor GIT_CONFIG_VALUE_1=false GIT_CONFIG_KEY_2=core.pager GIT_CONFIG_VALUE_2=cat
nested=$(find "$W" -mindepth 2 -name .git -not -path "$W/.git/*" 2>/dev/null | head -1)
[ -z "$nested" ] || { echo "refused: nested .git in the checkout ($nested): remove it first" >&2; exit 2; }
cd "$W" || exit 1
