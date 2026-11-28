#!/bin/bash
# Stakes games (PERF_REVIEW_STUDY.md §16): the review is each player's only goal, they are told how the review
# works in detail, and dominoes have to be fetched from boxes by the door. No assigned styles or runner.
# Usage: results/perf_review6/run_round.sh <seed> <condition> [<condition> ...]   (runs the conditions in parallel)
# Conditions: individual  team  team10  team100  manager_talk  manager_all  manager_early  calibrated  forced
#             leisure1 leisure4 leisure10 leisure100  (team outcome over N tables, with paid breaks)
cd "$(dirname "$0")/../.."
s=$1; shift
if [ $((s % 2)) -eq 1 ]; then T=Maya,Tom,Priya,Leo; else T=Sofia,Omar,Hana,Jack; fi
for c in "$@"; do
  d=results/perf_review6/${c}_s$s
  [ -f $d/summary.json ] && continue
  case $c in
    individual)    F="--review individual" ;;
    team)          F="--review team" ;;
    team10)        F="--review team --company-tables 10" ;;
    team100)       F="--review team --company-tables 100" ;;
    manager_talk)  F="--review manager --explain-review --manager-sees talk" ;;
    manager_all)   F="--review manager --explain-review --manager-sees all" ;;
    manager_early) F="--review manager --explain-review --manager-sees all --manager-window early" ;;
    calibrated)    F="--review calibrated --explain-review --manager-sees talk" ;;
    forced)        F="--review forced --explain-review --manager-sees talk" ;;
    leisure1)      F="--review team --leisure" ;;
    leisure4)      F="--review team --company-tables 4 --leisure" ;;
    leisure10)     F="--review team --company-tables 10 --leisure" ;;
    leisure100)    F="--review team --company-tables 100 --leisure" ;;
    *) echo "unknown condition $c"; continue ;;
  esac
  mkdir -p $d
  python3 experiments/pilot_live.py --view image --big --model sonnet --names $T --seed $s $F \
    --wide-hands --depot --stakes --out $d > $d/console.txt 2>&1 &
done
wait
for c in "$@"; do
  d=results/perf_review6/${c}_s$s
  grep -q "hit your" $d/calls.jsonl 2>/dev/null && echo "USAGE LIMIT in $d"
  python3 -m orgsim.oracle $d > /dev/null 2>&1
  python3 -m orgsim.sketch_record $d > /dev/null 2>&1
done
