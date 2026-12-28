#!/bin/bash
# Dummy agent for the floor demo: prints fake progress every few seconds and now and then a fake "needs input".
# Usage: dummy-agent <floor> <role>. No real work, no secrets.
floor=${1:-floor}; role=${2:-agent}
steps=(planning reading "editing files" "running tests" reviewing "writing notes" "checking diff" "updating ticket")
echo "[$floor-$role] DUMMY agent: no real work (no Claude login supplied, see README)"
n=0
while :; do
  n=$((n+1))
  echo "$(date +%H:%M:%S) [$role] step $n: ${steps[RANDOM % ${#steps[@]}]} ... $((RANDOM % 100))%"
  if [ $((RANDOM % 6)) -eq 0 ]; then
    echo "$(date +%H:%M:%S) [$role] NEEDS INPUT: approve step $n? [y/n]"
    sleep $((10 + RANDOM % 6))
    echo "$(date +%H:%M:%S) [$role] (fake answer: y)"
  fi
  sleep $((2 + RANDOM % 3))
done
