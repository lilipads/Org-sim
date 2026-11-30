#!/bin/bash
# Elaborateness study: what does it take to build the most elaborate picture? Score = recognition x how elaborate
# the fallen picture is (three judges). Unlimited dominoes. Every table builds the same fixed design (an octopus,
# results/elaborate/design), so the conditions differ only in people and time. Laying takes 6 s a domino (SPD), twice
# the usual, so that the job is big enough for 4 people in 10 minutes not to finish.
# Usage: results/elaborate/run.sh <seed> <condition> [<condition> ...]   (runs the conditions in parallel)
# Conditions: t4m10 (4 people, 10 min)  t4m20 (4 people, 20 min)  t8m10 (8 people, 10 min)  t8m20
cd "$(dirname "$0")/../.."
s=$1; shift
FOUR=Maya,Tom,Priya,Leo
EIGHT=Maya,Tom,Priya,Leo,Sofia,Omar,Hana,Jack
for c in "$@"; do
  d=results/elaborate/${c}_s$s
  [ -f $d/summary.json ] && continue
  case $c in
    t4m10) F="--names $FOUR --minutes 10" ;;
    t4m20) F="--names $FOUR --minutes 20" ;;
    t8m10) F="--names $EIGHT --minutes 10" ;;
    t8m20) F="--names $EIGHT --minutes 20" ;;
    *) echo "unknown condition $c"; continue ;;
  esac
  mkdir -p $d
  python3 experiments/pilot_live.py --view image --big --model sonnet --seed $s $F --goal elaborate --supply 0 \
    --seconds-per-domino ${SPD:-6} \
    --preset-sketch results/elaborate/design/octopus.json --preset-animal octopus --out $d > $d/console.txt 2>&1 &
done
wait
for c in "$@"; do
  d=results/elaborate/${c}_s$s
  grep -q "hit your" $d/calls.jsonl 2>/dev/null && echo "USAGE LIMIT in $d"
  python3 -m orgsim.sketch_record $d > /dev/null 2>&1
done
