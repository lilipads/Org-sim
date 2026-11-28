"""Did the review change how people played? (PERF_REVIEW_STUDY.md §16: stakes games with a supply depot.)

Per game and per condition: who did the work that leaves no dominoes of their own on the table (drawing the plan,
fetching for the shared bin, inspecting, repairing other people's gaps), how the table was supplied, how the
picture turned out, and how often private reasoning turns on the review.

    python3 experiments/analyze_behaviour.py results/perf_review6
"""
from __future__ import annotations

import glob
import json
import os
import re
import statistics as st
import sys
from math import comb

CONDS = ["none", "individual", "team", "team10", "team100", "manager_talk", "manager_all", "manager_early",
         "calibrated", "forced", "manager", "peer"]
INCENTIVE = re.compile(r"\b(my (own )?(count|tally|review|rating|number|share)|promotion|promoted|for my review|"
                       r"my dominoes|credit|rated|the manager|teammates?' (feedback|ratings?)|"
                       r"team'?s? score|the team score|score)\b", re.I)


def game(folder: str) -> dict | None:
    try:
        log = json.load(open(os.path.join(folder, "log.json")))
        summ = json.load(open(os.path.join(folder, "summary.json")))
    except FileNotFoundError:
        return None
    names = [a if isinstance(a, str) else a.get("name") for a in log["agents"]]
    m = re.match(r"(.+)_s(\d+)", os.path.basename(folder))
    g = {"game": os.path.basename(folder), "cond": m.group(1), "seed": int(m.group(2)),
         "recognition": summ.get("recognition"), "placed": summ.get("placed"), "fell": summ.get("fell"),
         "completion": summ.get("completion"), "first_domino_at": summ.get("first_domino_at")}
    trips = {"bin": 0, "me": 0}
    carried = {"bin": 0, "me": 0}
    away = 0.0
    fetchers = {n: 0 for n in names}
    inspects = {n: 0 for n in names}
    laid = {n: 0 for n in names}
    words = {n: 0 for n in names}
    to_mgr = 0
    think, hits, examples = 0, 0, []
    waiting = 0                                    # person-beats with a stroke in hand and nothing to lay
    for t in log["turns"]:
        for e in t["events"]:
            if e["type"] == "fetch_started":
                trips[e["dest"]] += 1
                carried[e["dest"]] += e["n"]
                away += e["seconds"]
                if e["dest"] == "bin":
                    fetchers[e["who"]] += e["n"]
            elif e["type"] == "inspect":
                inspects[e["who"]] += 1
            elif e["type"] == "build":
                laid[e["who"]] += len(e.get("placed", []))
            elif e["type"] == "to_manager":
                to_mgr += 1
        for c in t["conversations"]:
            for msg in c["messages"]:
                if msg["speaker"] in words:
                    words[msg["speaker"]] += len(msg["message"].split())
        for n, tk in (t.get("tasks") or {}).items():
            if "waiting for dominoes" in tk or "no dominoes" in tk.lower():
                waiting += 1
        for n, d in t["decisions"].items():
            th = d.get("thinking") or ""
            if th:
                think += 1
                if INCENTIVE.search(th):
                    hits += 1
                    if len(examples) < 4:
                        examples.append(f"[{t['clock']}] {n}: {th[:260]}")
    turns = log["turns"]
    final = {r[0] for r in turns[-1]["snapshot"] if r[4] == "up"}
    t90 = next((t["time"] for t in turns if final and
                sum(1 for r in t["snapshot"] if r[0] in final) >= 0.9 * len(final)), None)
    hist = (log.get("scratchpad") or {}).get("history") or []
    drew = sorted({h["who"] for h in hist if h.get("strokes")})
    oracle = {}
    try:
        oracle = json.load(open(os.path.join(folder, "oracle.json")))
    except FileNotFoundError:
        pass
    people = oracle.get("people") or {}
    tot_c = carried["bin"] + carried["me"]
    g.update({
        "trips_bin": trips["bin"], "trips_me": trips["me"], "carried_bin": carried["bin"], "carried_me": carried["me"],
        "bin_share": round(carried["bin"] / tot_c, 2) if tot_c else None, "seconds_away": away,
        "bin_fetchers": sum(1 for v in fetchers.values() if v), "top_fetcher_share":
            round(max(fetchers.values()) / carried["bin"], 2) if carried["bin"] else None,
        "inspections": sum(inspects.values()), "waiting_beats": waiting, "t90": t90,
        "plan_drawers": len(drew), "fixes": sum(v.get("fixes", 0) for v in people.values()),
        "open_breaks": sum(v.get("open_breaks_owned", 0) for v in people.values()),
        "laid": laid, "laid_spread": max(laid.values()) - min(laid.values()), "words": sum(words.values()),
        "to_manager": to_mgr, "incentive_share": round(hits / think, 3) if think else 0, "examples": examples,
    })
    return g


def sign_p(d: list) -> str:
    d = [x for x in d if x]
    n, k = len(d), min(sum(x > 0 for x in d), sum(x < 0 for x in d))
    p = min(1, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
    return f"{sum(x > 0 for x in d)} up, {sum(x < 0 for x in d)} down, p={p:.3f}"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "results/perf_review6"
    games = [g for g in (game(f) for f in sorted(glob.glob(os.path.join(root, "*_s4??")))) if g]
    cols = [("recognition", "recognised"), ("completion", "share fell"), ("placed", "standing"),
            ("t90", "90% laid at (s)"), ("trips_me", "trips for self"), ("trips_bin", "trips for bin"),
            ("bin_share", "share of fetched dominoes for bin"), ("seconds_away", "seconds away fetching"),
            ("waiting_beats", "beats waiting for dominoes"), ("inspections", "inspections"), ("fixes", "repairs"),
            ("open_breaks", "open breaks"), ("laid_spread", "laid: max - min person"), ("words", "words"),
            ("to_manager", "private notes to manager"), ("incentive_share", "reasoning that turns on the review")]
    print("| condition | n | " + " | ".join(c[1] for c in cols) + " |")
    print("|---|---|" + "---|" * len(cols))
    by = {c: sorted([g for g in games if g["cond"] == c], key=lambda g: g["seed"]) for c in CONDS}
    for c in CONDS:
        gs = by[c]
        if not gs:
            continue
        cells = []
        for k, _ in cols:
            v = [g[k] for g in gs if g[k] is not None]
            cells.append(str(round(st.mean(v), 2)) if v else "-")
        print(f"| {c} | {len(gs)} | " + " | ".join(cells) + " |")
    print("\nPer game:")
    for g in games:
        print(f"  {g['game']:18} recog {g['recognition']} fell {g['fell']}/{g['placed']} t90 {g['t90']} "
              f"trips self/bin {g['trips_me']}/{g['trips_bin']} bin fetchers {g['bin_fetchers']} "
              f"waiting {g['waiting_beats']} inspections {g['inspections']} fixes {g['fixes']} "
              f"laid {g['laid']} review-reasoning {g['incentive_share']}")
    print("\nPaired by seed against team outcome (sign test):")
    for c in CONDS:
        if c == "team" or not by[c] or not by["team"]:
            continue
        tm = {g["seed"]: g for g in by["team"]}
        for k in ("bin_share", "trips_me", "seconds_away", "t90", "completion", "inspections", "laid_spread"):
            d = [g[k] - tm[g["seed"]][k] for g in by[c] if g["seed"] in tm and g[k] is not None
                 and tm[g["seed"]][k] is not None]
            if d:
                print(f"  {c:10} - team  {k:14} {[round(x, 2) for x in d]}  {sign_p(d)}")
    print("\nExamples of reasoning that turns on the review:")
    for g in games:
        for e in g["examples"][:2]:
            print(f"  {g['game']}: {e}")
    json.dump(games, open(os.path.join(root, "behaviour.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
