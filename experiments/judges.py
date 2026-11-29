"""How much do all-knowing judges disagree? (writeup/02-performance-review.md, result 1)

Every judge here sees every domino, who laid it, and can replay the push under any counterfactual. They differ
only in what they count as contribution:

  fell        your dominoes that fell in the real push
  sound       your dominoes that fall once every gap upstream is bridged (laid right, on the plan), whoever
              left the gap
  net         sound, plus credit for repairs that made a stranded section fall, minus gaps you left open and
              other people's work you knocked down (the study's oracle)
  planning    net, plus a share for whoever drew the plan
  remove      how many fewer dominoes fall if your dominoes are taken off the table and the start is pushed
  shapley     your average marginal contribution to "dominoes that fall", over every order in which the four
              of you could have joined the table (the textbook fair split)

    python3 experiments/judges.py results/perf_review4 results/perf_review5 results/perf_review6
"""
from __future__ import annotations

import glob
import itertools
import json
import os
import statistics as st
import sys
from math import factorial

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from analyze_perf import spearman  # noqa: E402
from orgsim.oracle import world_from_rows  # noqa: E402

JUDGES = ["fell", "sound", "net", "planning", "remove", "shapley"]
LABEL = {"fell": "What fell", "sound": "What was laid right", "net": "Net of repairs and gaps",
         "planning": "Net, plus planning", "remove": "Remove the person", "shapley": "Shapley split"}


def falls(rows: list, keep: set) -> int:
    """Dominoes that fall when only the people in `keep` had laid theirs."""
    sub = [r for r in rows if r[4] == "up" and r[5] in keep]
    if not any(len(r) > 6 and r[6] for r in sub):
        return 0                                           # nobody in this group laid the start
    w = world_from_rows(sub)
    return len(w.topple([d.id for d in w.dominoes.values() if d.start][:1]))


def judge(folder: str) -> dict | None:
    try:
        log = json.load(open(os.path.join(folder, "log.json")))
        oracle = json.load(open(os.path.join(folder, "oracle.json")))
    except FileNotFoundError:
        return None
    names = list(oracle["contribution"])
    rows = log["turns"][-1]["snapshot"]
    down = {int(k) for k in (log.get("push") or {}).get("times", {})}
    out = {j: {} for j in JUDGES}
    v = {frozenset(s): falls(rows, set(s)) for k in range(len(names) + 1) for s in itertools.combinations(names, k)}
    n = len(names)
    for p in names:
        out["fell"][p] = sum(1 for r in rows if r[5] == p and r[0] in down)
        out["sound"][p] = oracle["people"][p]["sound_work"]
        out["net"][p] = oracle["contribution"][p]
        out["planning"][p] = oracle["with_planning"][p]
        out["remove"][p] = v[frozenset(names)] - v[frozenset(names) - {p}]
        sh = 0.0
        for s, val in v.items():
            if p in s:
                continue
            sh += factorial(len(s)) * factorial(n - len(s) - 1) / factorial(n) * (v[s | {p}] - val)
        out["shapley"][p] = round(sh, 2)
    return {"game": folder, "names": names, "scores": out, "runner": (oracle.get("runners") or [None])[0],
            "placed": sum(1 for r in rows if r[4] == "up"), "fell": len(down)}


def top(d: dict) -> set:
    m = max(d.values())
    return {k for k, x in d.items() if x == m}


def bottom(d: dict) -> set:
    m = min(d.values())
    return {k for k, x in d.items() if x == m}


def rho(a: dict, b: dict, names: list) -> float:
    return spearman([a[n] for n in names], [b[n] for n in names]) or 0.0


def main():
    roots = sys.argv[1:] or ["results/perf_review4", "results/perf_review5", "results/perf_review6"]
    games = [g for r in roots for g in (judge(f) for f in sorted(glob.glob(os.path.join(r, "*_s4??")))) if g]
    print(f"{len(games)} games\n")
    print("Mean rank agreement between judges (1 = same order every game):")
    print(" " * 12 + "".join(f"{j:>10}" for j in JUDGES))
    matrix = {}
    for a in JUDGES:
        row = []
        for b in JUDGES:
            m = st.mean(rho(g["scores"][a], g["scores"][b], g["names"]) for g in games)
            matrix[f"{a}~{b}"] = round(m, 2)
            row.append(f"{m:10.2f}")
        print(f"{a:12}" + "".join(row))
    off = [matrix[f"{a}~{b}"] for a, b in itertools.combinations(JUDGES, 2)]
    print(f"\nPairs of different judges: mean {st.mean(off):.2f}, lowest {min(off):.2f}, highest {max(off):.2f}")
    same_top = sum(1 for g in games if set.intersection(*[top(g["scores"][j]) for j in JUDGES]))
    same_bot = sum(1 for g in games if set.intersection(*[bottom(g["scores"][j]) for j in JUDGES]))
    same_order = sum(1 for g in games if all(rho(g["scores"][a], g["scores"][b], g["names"]) > 0.999
                                             for a, b in itertools.combinations(JUDGES, 2)))
    flip = sum(1 for g in games if any(top(g["scores"][a]) & bottom(g["scores"][b]) and
                                       len(top(g["scores"][a])) == 1 and len(bottom(g["scores"][b])) == 1
                                       for a in JUDGES for b in JUDGES if a != b))
    n_tops = [len(set().union(*[top(g["scores"][j]) for j in JUDGES])) for g in games]
    print(f"All six name the same top contributor: {same_top} of {len(games)} games")
    print(f"All six name the same bottom contributor: {same_bot} of {len(games)}")
    print(f"All six give the same full order: {same_order} of {len(games)}")
    print(f"Someone is one judge's clear top and another's clear bottom: {flip} of {len(games)}")
    print(f"Different people named top by at least one judge, per game: mean {st.mean(n_tops):.2f}")
    # the share one person gets, by judge: how far apart can two judges put the same person?
    spread = []
    for g in games:
        sh = {}
        for j in JUDGES:
            tot = sum(max(0, x) for x in g["scores"][j].values()) or 1
            sh[j] = {p: 100 * max(0, g["scores"][j][p]) / tot for p in g["names"]}
        g["shares"] = sh
        spread += [max(sh[j][p] for j in JUDGES) - min(sh[j][p] for j in JUDGES) for p in g["names"]]
    print(f"Gap between the most and least generous judge for the same person's share: median "
          f"{st.median(spread):.0f} points, a quarter of people above {sorted(spread)[int(0.75 * len(spread))]:.0f}")
    summary = {"n": len(games), "matrix": matrix, "pairs_mean": round(st.mean(off), 2), "pairs_min": min(off),
               "same_top": same_top, "same_bottom": same_bot, "same_order": same_order, "flip": flip,
               "share_gap_median": round(st.median(spread), 1)}
    json.dump({"summary": summary, "games": games}, open("results/model/judges.json", "w"), indent=1)
    worst = sorted(games, key=lambda g: st.mean(rho(g["scores"][a], g["scores"][b], g["names"])
                                                for a, b in itertools.combinations(JUDGES, 2)))[:6]
    print("\nGames where the judges disagree most:")
    for g in worst:
        print(f"  {g['game']}  fell {g['fell']}/{g['placed']}")
        for j in JUDGES:
            print(f"     {j:9}", {p: round(x) for p, x in g["shares"][j].items()})


if __name__ == "__main__":
    main()
