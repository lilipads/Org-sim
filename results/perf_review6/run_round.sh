#!/bin/bash
# Stakes games (PERF_REVIEW_STUDY.md §16): the review is each player's only goal, and dominoes have to be
# fetched from boxes by the door. No assigned styles or runner: who plans, fetches, checks and fixes is up to them.
# Usage: results/perf_review6/run_round.sh <seed> <condition> [<condition> ...]   (runs the conditions in parallel)
cd "$(dirname "$0")/../.."
s=$1; shift
if [ $((s % 2)) -eq 1 ]; then T=Maya,Tom,Priya,Leo; else T=Sofia,Omar,Hana,Jack; fi
for c in "$@"; do
  d=results/perf_review6/${c}_s$s
  [ -f $d/summary.json ] && continue
  mkdir -p $d
  python3 experiments/pilot_live.py --view image --big --model sonnet --names $T --seed $s --review $c \
    --wide-hands --depot --stakes --out $d > $d/console.txt 2>&1 &
done
wait
for c in "$@"; do
  d=results/perf_review6/${c}_s$s
  grep -q "hit your" $d/calls.jsonl 2>/dev/null && echo "USAGE LIMIT in $d"
  python3 -m orgsim.oracle $d > /dev/null 2>&1
  python3 -m orgsim.sketch_record $d > /dev/null 2>&1
done
