"""What should a fully rational player do as the company gets bigger? A small model, no AI players.

Four identical people at a table split their ten minutes between BUILDING (laying dominoes), GLUE (fetching for the
shared bin, checking, repairing: work that raises everyone's building rate) and LEISURE. We solve for the
allocation nobody wants to deviate from (symmetric Nash equilibrium), for a company of N tables, under four
payoff structures that add one thing at a time:

  A  equity + leisure      take-home = 100 x company score (average over N tables) + leisure points
  B  + skills carry over   there is a second game with the same team; what you practised got faster, what you
                           didn't went rusty; the second game pays the same way
  C  + skills are yours    skill also has a value outside the company (career), building more than glue because
                           it is easier to show
  D  + individual rating   part of the take-home is your own count of dominoes

Numbers taken from the simulator: four people finish a picture in about 55% of the ten minutes (stakes games,
team outcome); without shared supply a builder is about 68% as productive (scripted depot check: 5.4 vs 3.2 minutes to
finish); resting all game is worth 10 points (as in the leisure games). The shape of the
leisure and practice curves, the outside value of skill and the size of the individual component are assumptions, listed in PARAMS and
written to the output.

    python3 experiments/rational_model.py        -> results/model/rational_model.json, writeup/img/rational_model.png
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

PARAMS = {
    "people": 4,
    "work_to_finish": 2.2,      # person-games of building for a 95% picture (4 people x 55% of the game)
    "p0": 0.68,                 # building productivity with no shared glue work
    "glue_needed": 0.6,         # person-games of glue that give 95% of the possible gain (4 people x 15%)
    "leisure": 10.0,            # points for resting the whole game; the first minutes of rest are worth the most
    "leisure_curve": 0.6,       # (half of the value comes from the first ~40% of the game rested)
    "skill_rusty": 0.8, "skill_peak": 1.2,   # skill next game if you didn't practise at all / practised all game
    "skill_time": 0.3,          # practice has diminishing returns: most of the gain comes in the first 30%
    "career_build": 20.0,       # outside value of one unit of building skill (C, D)
    "career_glue": 20.0 / 3,    # ... of glue skill: harder to show, so worth a third (assumption)
    "rating": 20.0,             # D: points for laying a full share of the picture yourself
    "discount": 1.0,            # weight on the second game
}
SIZES = [1, 2, 3, 4, 6, 10, 20, 50, 100, 300, 1000]
STEP = 0.025


def grid() -> np.ndarray:
    k = int(round(1 / STEP))
    return np.array([(b * STEP, g * STEP, 1 - (b + g) * STEP) for b in range(k + 1) for g in range(k + 1 - b)])


G = grid()                       # every way one person can split their time: columns build, glue, leisure
Q0 = PARAMS["work_to_finish"] / math.log(20)
G0 = PARAMS["glue_needed"] / math.log(20)


def score(q):
    return 1 - np.exp(-q / Q0)


def mult(glue):
    return PARAMS["p0"] + (1 - PARAMS["p0"]) * (1 - np.exp(-glue / G0))


def rest(l):
    c = PARAMS["leisure_curve"]
    return PARAMS["leisure"] * (1 - np.exp(-l / c)) / (1 - math.exp(-1 / c))


def skill(t):
    lo, hi, tau = PARAMS["skill_rusty"], PARAMS["skill_peak"], PARAMS["skill_time"]
    return lo + (hi - lo) * (1 - np.exp(-t / tau)) / (1 - math.exp(-1 / tau))


def game_payoff(own, others, n_tables, sb=1.0, sg=1.0, rating=0.0):
    """Take-home of one person for every own split in `own` (rows), when each of the other three plays `others`
    (skills 1). Equity in the other tables is a constant and left out."""
    k = PARAMS["people"] - 1
    glue = sg * own[:, 1] + k * others[1]
    m = mult(glue)
    q = m * (sb * own[:, 0] + k * others[0])
    pay = 100 * score(q) / n_tables + rest(own[:, 2])
    if rating:
        pay = pay + rating * (sb * own[:, 0] * m) / (PARAMS["work_to_finish"] / PARAMS["people"])
    return pay


def equilibrium(payoff_fn) -> np.ndarray:
    """Symmetric Nash by damped best response: payoff_fn(others) -> payoff of every own split."""
    x = np.array([0.5, 0.2, 0.3])
    for i in range(600):
        br = G[int(np.argmax(payoff_fn(x)))]
        x = x + (br - x) * (0.3 if i < 300 else 0.05)
    return x


def solve(n_tables: int, scenario: str) -> dict:
    rating = PARAMS["rating"] if scenario == "D" else 0.0
    last = equilibrium(lambda o: game_payoff(G, o, n_tables, rating=rating))        # the last game: nothing after it
    if scenario == "A":
        first = last
    else:
        career = scenario in ("C", "D")
        sb, sg = skill(G[:, 0]), skill(G[:, 1])                                      # own skills after game one
        # value of game two for each skill pair: own best reply to the others' last-game play
        cont = np.array([game_payoff(G, last, n_tables, b, g, rating).max() for b, g in zip(sb, sg)])
        if career:
            cont = cont + PARAMS["career_build"] * sb + PARAMS["career_glue"] * sg
        first = equilibrium(lambda o: game_payoff(G, o, n_tables, rating=rating) + PARAMS["discount"] * cont)
    k = PARAMS["people"]
    s = float(score(mult(k * first[1]) * k * first[0]))
    return {"tables": n_tables, "scenario": scenario, "build": round(float(first[0]), 3),
            "glue": round(float(first[1]), 3), "leisure": round(float(first[2]), 3), "table_score": round(s, 3)}


TITLES = {"A": "A. Equity + leisure", "B": "B. + skills carry to the next game",
          "C": "C. + skills are worth something outside", "D": "D. + an individual count in the pay"}


def figure(rows: list, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, gridc = "#191919", "#666666", "#e6e6e6"
    col = {"build": "#257de0", "glue": "#f47230", "leisure": "#00b894"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": gridc,
                         "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2})
    xs = SIZES
    fig, axes = plt.subplots(1, 5, figsize=(19, 3.9), sharey=True)

    def end_labels(ax, items, bold=False):
        """Direct labels at the right end, pushed apart so they never sit on top of each other."""
        placed = []
        for y, text in sorted(items):
            y_lab = y if not placed or y - placed[-1] >= 7 else placed[-1] + 7
            placed.append(y_lab)
            ax.annotate(text, (xs[-1], y), xytext=(xs[-1] * 1.25, y_lab), textcoords="data", va="center",
                        color=ink, fontsize=9, fontweight="bold" if bold else "normal")

    for ax, sc in zip(axes[:4], "ABCD"):
        rs = [r for r in rows if r["scenario"] == sc]
        ends = []
        for key in ("build", "glue", "leisure"):
            ys = [100 * r[key] for r in rs]
            ax.plot(xs, ys, color=col[key], linewidth=2, marker="o", markersize=4, label=key)
            ends.append((ys[-1], key))
        end_labels(ax, ends)
        ax.set_title(TITLES[sc], fontsize=10.5, fontweight="bold", color=ink, loc="left")
    ax = axes[4]
    ends = []
    for sc, ls in zip("ABCD", ["-", "--", "-.", ":"]):
        ys = [100 * r["table_score"] for r in rows if r["scenario"] == sc]
        ax.plot(xs, ys, color=ink2, linewidth=2, linestyle=ls)
        ends.append((ys[-1] + (0.01 if sc == "B" else 0), sc))
    end_labels(ax, ends, bold=True)
    ax.set_title("Table score (0-100) by pay structure", fontsize=10.5, fontweight="bold", color=ink, loc="left")
    for ax in axes:
        ax.set_xscale("log")
        ax.set_xticks([1, 10, 100, 1000])
        ax.set_xticklabels(["1", "10", "100", "1000"])
        ax.set_xlim(0.9, 4000)
        ax.set_ylim(-3, 106)
        ax.grid(axis="y", color=gridc, linewidth=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(length=0)
        ax.set_xlabel("tables in the company")
    axes[0].set_ylabel("% of the ten minutes")
    fig.suptitle("What a fully rational player does as the company grows (model, not played games)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=200, facecolor="white")


def main():
    rows = [solve(n, sc) for sc in "ABCD" for n in SIZES]
    for sc in "ABCD":
        print(TITLES[sc])
        print("  tables   build  glue  leisure  table score")
        for r in rows:
            if r["scenario"] == sc:
                print(f"  {r['tables']:6}   {r['build']:.2f}   {r['glue']:.2f}  {r['leisure']:.2f}     {r['table_score']:.2f}")
    root = os.path.join(os.path.dirname(__file__), "..")
    json.dump({"params": PARAMS, "rows": rows}, open(os.path.join(root, "results/model/rational_model.json"), "w"), indent=1)
    figure(rows, os.path.join(root, "writeup/img/rational_model.png"))


if __name__ == "__main__":
    main()
