#!/bin/sh
# Refuses a commit that adds a merge conflict marker line (FA-148): `<<<<<<< `, `>>>>>>> ` or exactly `=======` at
# the start of an added line. Only added lines of the staged change are read. Paths listed in ALLOWED below may quote
# markers (docs and tests). Agents never bypass it with --no-verify: see docs/safety.md.
ALLOWED='^(docs/|factory/test_|factory/hooks/test_)'
found=$(git diff --cached -U0 --diff-filter=ACMR --no-color | awk -v allowed="$ALLOWED" '
  /^\+\+\+ / { f = substr($0, 7); skip = (f ~ allowed); next }
  /^@@ / { split($3, a, ","); n = substr(a[1], 2) + 0; next }
  /^\+/ {
    line = substr($0, 2)
    if (!skip && (line ~ /^<<<<<<< / || line ~ /^>>>>>>> / || line == "=======")) printf "%s:%d: %s\n", f, n, line
    n++
  }')
if [ -n "$found" ]; then
  echo "Commit refused: conflict marker left in the staged change:" >&2
  echo "$found" >&2
  echo "Resolve the conflict, remove the marker line, stage again. Do not bypass this hook." >&2
  exit 1
fi
