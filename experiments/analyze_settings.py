"""Controlled comparisons of review settings on the same finished games (PERF_REVIEW_STUDY.md §17).

Reads every reviews_replay_<variant>.json in the game folders given and reports, per variant and per set of
games: rank agreement with the oracle (with planning), rank agreement with words spoken, and where the assigned
runner lands. Then the peer-selection comparison from the "everyone judges everyone" replay (calibrated+k0).

    python3 experiments/analyze_settings.py results/perf_review4 results/perf_review5
"""
from __future__ import annotations

import glob
import json
import os
import statistics as st
import sys
from math import comb

sys.path.insert(0, os.path.dirname(__file__))
from analyze_perf import spearman  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from orgsim.review import COMPARE  # noqa: E402


def words_of(log: dict, names: list) -> dict:
    w = {n: 0 for n in names}
    for t in log["turns"]:
        for c in t["conversations"]:
            for m in c["messages"]:
                if m["speaker"] in w:
                    w[m["speaker"]] += len(m["message"].split())
    return w


def rank(d: dict, n: str) -> float:
    return sum(1 for x in d.values() if x > d[n]) + (sum(1 for x in d.values() if x == d[n]) + 1) / 2


def rho(a: dict, b: dict, names: list) -> float:
    return spearman([a[n] for n in names], [b[n] for n in names]) or 0.0   # a flat rating carries no ranking


def view(given: dict, names: list, keep) -> dict | None:
    """Pieced-together comparisons, using only statements keep(rater, about, coverage) lets through."""
    out = {}
    for name in names:
        v = []
        for rater, g in given.items():
            for n, c in (g.get("compared_with_mine") or {}).items():
                if c not in COMPARE or not keep(rater, n, (g.get("coverage") or {}).get(n)):
                    continue
                if n == name:
                    v.append(COMPARE[c])
                elif rater == name:
                    v.append(-COMPARE[c])
        if not v:
            return None
        out[name] = sum(v) / len(v)
    return out


def load(folder: str) -> dict | None:
    try:
        oracle = json.load(open(os.path.join(folder, "oracle.json")))
        log = json.load(open(os.path.join(folder, "log.json")))
    except FileNotFoundError:
        return None
    names = list(oracle["contribution"])
    g = {"game": os.path.basename(folder), "names": names, "truth": oracle["with_planning"],
         "words": words_of(log, names), "runner": (oracle.get("runners") or [None])[0], "ratings": {}}
    for p in glob.glob(os.path.join(folder, "reviews_replay_*.json")):
        v = os.path.basename(p)[len("reviews_replay_"):-len(".json")]
        rv = json.load(open(p))
        r = rv.get("ratings") or {}
        sc = {n: ((r.get(n) or {}).get("dominoes_fell") if v == "individual" else (r.get(n) or {}).get("rating"))
              for n in names}
        if all(x is not None for x in sc.values()):
            g["ratings"][v] = sc
        if v == "calibrated+k0" and rv.get("peer_feedback"):
            fb, nom = rv["peer_feedback"], rv.get("peer_nominated") or {}
            best = {n: max((r_ for r_ in fb if r_ != n), key=lambda r_: (fb[r_]["coverage"].get(n) or 0))
                    for n in names}
            worst = {n: min((r_ for r_ in fb if r_ != n), key=lambda r_: (fb[r_]["coverage"].get(n) or 0))
                     for n in names}
            sel = {
                "peers: everyone judges everyone": lambda r_, n, c: True,
                "peers: only those who watched a third or more": lambda r_, n, c: c is None or c >= 0.33,
                "peers: only those who watched less than a third": lambda r_, n, c: c is not None and c < 0.33,
                "peers: the one who watched most": lambda r_, n, c: best[n] == r_,
                "peers: the one who watched least": lambda r_, n, c: worst[n] == r_,
                "peers: the reviewer each person nominated": lambda r_, n, c: nom.get(n) == r_,
            }
            for k, f in sel.items():
                # one-reviewer selections: score a person only from statements about them
                if "the one" in k or "nominated" in k:
                    pv = {}
                    for n in names:
                        v_ = [COMPARE[c] for r_, g_ in fb.items()
                              for m, c in (g_.get("compared_with_mine") or {}).items()
                              if m == n and c in COMPARE and f(r_, n, None)]
                        pv[n] = sum(v_) / len(v_) if v_ else None
                    pv = pv if all(x is not None for x in pv.values()) else None
                else:
                    pv = view(fb, names, f)
                if pv:
                    g["ratings"][k] = pv
            g["nominated_best"] = sum(nom.get(n) == best[n] for n in names) / len(names)
    return g


def table(games: list, label: str, variants: list):
    print(f"\n### {label} ({len(games)} games)\n")
    print("| setting | games | agreement with oracle | agreement with words spoken | runner's mean rank (1-4) |")
    print("|---|---|---|---|---|")
    for v in variants:
        gs = [g for g in games if v in g["ratings"]]
        if not gs:
            continue
        a = st.mean(rho(g["ratings"][v], g["truth"], g["names"]) for g in gs)
        w = st.mean(rho(g["ratings"][v], g["words"], g["names"]) for g in gs)
        run = [rank(g["ratings"][v], g["runner"]) for g in gs if g["runner"]]
        print(f"| {v} | {len(gs)} | {a:.2f} | {w:.2f} | {st.mean(run):.1f} |" if run else
              f"| {v} | {len(gs)} | {a:.2f} | {w:.2f} | - |")


def paired(games: list, a: str, b: str) -> str:
    gs = [g for g in games if a in g["ratings"] and b in g["ratings"]]
    d = [rho(g["ratings"][a], g["truth"], g["names"]) - rho(g["ratings"][b], g["truth"], g["names"]) for g in gs]
    w, l = sum(x > 0 for x in d), sum(x < 0 for x in d)
    n, k = w + l, min(w, l)
    p = min(1, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
    return f"{a}  vs  {b}: {w} - {l} (ties {len(d) - n}), p = {p:.3f}"


def main():
    roots = sys.argv[1:] or ["results/perf_review4", "results/perf_review5"]
    games = [g for r in roots for g in (load(f) for f in sorted(glob.glob(os.path.join(r, "*_s4??")))) if g]
    variants = sorted({v for g in games for v in g["ratings"]})
    for r in roots:
        table([g for g in games if any(os.path.exists(os.path.join(r, g["game"])) for _ in [0])],
              r, variants)
    print("\nPaired by game, agreement with oracle (all games given):")
    pairs = [("manager@all33", "manager"), ("manager@build33", "manager"), ("manager@all33", "manager@build33"),
             ("manager@talk67", "manager@talk15"), ("manager@all67", "manager@all15"),
             ("manager@all15", "manager@talk67"), ("manager@all67", "individual"),
             ("peers: only those who watched a third or more", "peers: only those who watched less than a third"),
             ("peers: the one who watched most", "peers: the one who watched least"),
             ("peers: the one who watched most", "peers: the reviewer each person nominated"),
             ("peers: everyone judges everyone", "peers: only those who watched a third or more")]
    for a, b in pairs:
        if any(a in g["ratings"] and b in g["ratings"] for g in games):
            print("  " + paired(games, a, b))
    nb = [g["nominated_best"] for g in games if "nominated_best" in g]
    if nb:
        print(f"\nShare of people who nominated the teammate who had watched most of their work: {st.mean(nb):.2f} "
              "(chance 0.33)")


if __name__ == "__main__":
    main()
