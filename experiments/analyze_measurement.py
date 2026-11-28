"""Measurement half of the performance-review study: the same finished games scored by every review system.

For each game folder with reviews_replay_<system>.json (results/perf_review4/replay_reviews.sh), compare each
system's ratings of the four players with the oracle's contribution, and with what else the ratings might track
(words spoken, the share each person claimed for themselves).

    python3 experiments/analyze_measurement.py results/perf_review4
"""
from __future__ import annotations

import glob
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(__file__))
from analyze_perf import spearman  # noqa: E402

SYSTEMS = ["individual", "peer", "manager", "forced", "creditsplit", "peer_credit", "calibrated", "peer_view"]
# creditsplit = the manager decides after confidential peer feedback in which every peer splits 100% of the credit
#   across all four (peer_credit = that split on its own);
# calibrated = the same, but peers only compare a teammate with themselves where they watched enough of that
#   teammate's work, and the manager pieces the partial views together (peer_view = those comparisons on their own)
SOURCE = {"peer_credit": "creditsplit", "peer_view": "calibrated"}


def score(system: str, r: dict):
    if r is None:
        return None
    return r.get("dominoes_fell") if system == "individual" else r.get("rating")


def top(d: dict) -> set:
    m = max(d.values())
    return {n for n, v in d.items() if v == m}


def bottom(d: dict) -> set:
    m = min(d.values())
    return {n for n, v in d.items() if v == m}


def load(folder: str) -> dict | None:
    try:
        oracle = json.load(open(os.path.join(folder, "oracle.json")))
        log = json.load(open(os.path.join(folder, "log.json")))
    except FileNotFoundError:
        return None
    names = list(oracle["contribution"])
    words = {n: 0 for n in names}
    for t in log["turns"]:
        for c in t["conversations"]:
            for m in c["messages"]:
                if m["speaker"] in words:
                    words[m["speaker"]] += len(m["message"].split())
    g = {"game": os.path.basename(folder), "names": names, "oracle": oracle["contribution"],
         "oracle_planning": oracle["with_planning"], "words": words, "ratings": {}, "claimed": None}
    for s in SYSTEMS:
        p = os.path.join(folder, f"reviews_replay_{SOURCE.get(s, s)}.json")
        if not os.path.exists(p):
            continue
        rv = json.load(open(p))
        if s in SOURCE:
            sc = {n: (rv.get(s) or {}).get(n) for n in names}
        else:
            sc = {n: score(s, (rv.get("ratings") or {}).get(n)) for n in names}
        if all(v is not None for v in sc.values()):
            g["ratings"][s] = sc
        if s == "manager" and rv.get("claimed_share"):
            g["claimed"] = rv["claimed_share"]
    return g


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 2) if xs else None


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "results/perf_review4"
    games = [g for g in (load(f) for f in sorted(glob.glob(os.path.join(root, "*_s4??")))) if g and g["ratings"]]
    out = {"games": games, "summary": {}}
    for g in games:                                  # a flat rating carries no ranking: count it as zero agreement
        g["runner"] = None
        try:
            g["runner"] = (json.load(open(os.path.join(root, g["game"], "oracle.json"))).get("runners") or [None])[0]
        except FileNotFoundError:
            pass
    print(f"{len(games)} games\n")
    print("| system | n | rank agreement with oracle | ... with oracle incl. planning | ... with words spoken | "
          "names the oracle's top person | names the oracle's bottom person | games where everyone got the same rating |")
    print("|---|---|---|---|---|---|---|---|")
    for s in SYSTEMS:
        gs = [g for g in games if s in g["ratings"]]
        v = lambda g: [g["ratings"][s][n] for n in g["names"]]  # noqa: E731
        o = lambda g, k: [g[k][n] for n in g["names"]]          # noqa: E731
        row = {
            "n": len(gs),
            "rho_oracle": mean(spearman(v(g), o(g, "oracle")) for g in gs),
            "rho_oracle_planning": mean(spearman(v(g), o(g, "oracle_planning")) for g in gs),
            "rho_words": mean(spearman(v(g), o(g, "words")) for g in gs),
            # a system "names" the top person if its (possibly tied) top set includes the oracle's top person,
            # weighted by 1/size of the tie so a flat rating gets chance (0.25), not full credit
            "top_hit": mean(len(top(g["ratings"][s]) & top(g["oracle_planning"])) / len(top(g["ratings"][s]))
                            for g in gs),
            "bottom_hit": mean(len(bottom(g["ratings"][s]) & bottom(g["oracle_planning"]))
                               / len(bottom(g["ratings"][s])) for g in gs),
            "flat": sum(1 for g in gs if len(set(v(g))) == 1),
        }
        out["summary"][s] = row
        print(f"| {s} | {row['n']} | {row['rho_oracle']} | {row['rho_oracle_planning']} | {row['rho_words']} | "
              f"{row['top_hit']} | {row['bottom_hit']} | {row['flat']} |")
    cl = [g for g in games if g["claimed"] and all(g["claimed"].get(n) is not None for n in g["names"])]
    if cl:
        tot = [sum(g["claimed"].values()) for g in cl]
        rho = mean(spearman([g["claimed"][n] for n in g["names"]], [g["oracle_planning"][n] for n in g["names"]])
                   for g in cl)
        out["summary"]["self"] = {"n": len(cl), "claimed_total_mean": mean(tot), "rho_oracle_planning": rho}
        print(f"\nSelf-assessments ({len(cl)} games): the four claimed shares add up to {mean(tot)}% on average; "
              f"rank agreement of claimed share with oracle incl. planning {rho}")
    print("\nAgreement between systems (mean rank correlation across games):")
    for i, a in enumerate(SYSTEMS):
        for b in SYSTEMS[i + 1:]:
            gs = [g for g in games if a in g["ratings"] and b in g["ratings"]]
            r = mean(spearman([g["ratings"][a][n] for n in g["names"]], [g["ratings"][b][n] for n in g["names"]])
                     for g in gs)
            out["summary"][f"{a}~{b}"] = r
            print(f"  {a:10} ~ {b:8} {r}")
    run = [g for g in games if g["runner"]]
    if run:
        def rank(d, n):                              # 1 = best; ties share the average rank
            return sum(1 for x in d.values() if x > d[n]) + (sum(1 for x in d.values() if x == d[n]) + 1) / 2
        print(f"\nThe assigned runner's rank among the four (1 = best), {len(run)} games:")
        print(f"  {'oracle':11} mean {mean(rank(g['oracle'], g['runner']) for g in run)}")
        for s in SYSTEMS:
            gs = [g for g in run if s in g["ratings"]]
            if gs:
                rk = [rank(g["ratings"][s], g["runner"]) for g in gs]
                out["summary"].setdefault(s, {})["runner_rank"] = mean(rk)
                print(f"  {s:11} mean {mean(rk)}  last or tied last in {sum(r >= 3.5 for r in rk)}/{len(gs)}  {rk}")
    print("\nPaired by game, rank agreement with oracle incl. planning (wins - losses, sign test p):")
    from math import comb
    for a, b in [("calibrated", "manager"), ("calibrated", "peer"), ("calibrated", "individual"),
                 ("calibrated", "creditsplit"), ("calibrated", "peer_view"), ("creditsplit", "manager"),
                 ("peer_credit", "peer"), ("individual", "manager")]:
        gs = [g for g in games if a in g["ratings"] and b in g["ratings"]]
        d = [(spearman([g["ratings"][a][n] for n in g["names"]], [g["oracle_planning"][n] for n in g["names"]]) or 0)
             - (spearman([g["ratings"][b][n] for n in g["names"]], [g["oracle_planning"][n] for n in g["names"]]) or 0)
             for g in gs]
        w, l = sum(x > 0 for x in d), sum(x < 0 for x in d)
        k, n = min(w, l), w + l
        p = min(1, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
        print(f"  {a:11} vs {b:10} {w} - {l}  (ties {len(d) - n})  p={p:.3f}")
    json.dump(out, open(os.path.join(root, "measurement.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
