"""Figures for writeup/02-performance-review.md and writeup/02-linkedin.md.

    python3 experiments/judges.py && python3 experiments/writeup_figures2.py
"""
from __future__ import annotations

import glob
import itertools
import json
import math
import os
import statistics as st
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from analyze_perf import spearman  # noqa: E402
from analyze_settings import view  # noqa: E402
from judges import JUDGES, LABEL  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "writeup", "img")
INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
PEOPLE = ["#257de0", "#f47230", "#00b894", "#f2a600"]
BLUE = "#257de0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
J = json.load(open(os.path.join(ROOT, "results/model/judges.json")))
GAMES = {os.path.normpath(g["game"]): g for g in J["games"]}


def clean(ax):
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(length=0)


def rho(a, b, names):
    return spearman([a[n] for n in names], [b[n] for n in names]) or 0.0


# ---- 1. one game, six judges ----------------------------------------------------
def draw_table(ax, folder, names):
    log = json.load(open(os.path.join(ROOT, folder, "log.json")))
    rows = log["turns"][-1]["snapshot"]
    down = {int(k) for k in (log.get("push") or {}).get("times", {})}
    col = dict(zip(names, PEOPLE))
    for r in rows:
        if r[4] != "up" or r[5] not in col:
            continue
        a = math.radians(r[3] + 90)
        dx, dy = 0.42 * math.cos(a), 0.42 * math.sin(a)
        fell = r[0] in down
        ax.plot([r[1] - dx, r[1] + dx], [r[2] - dy, r[2] + dy], color=col[r[5]], linewidth=3.4 if fell else 1.3,
                alpha=1.0 if fell else 0.45, solid_capstyle="round")
        if len(r) > 6 and r[6]:
            ax.annotate("start", (r[1], r[2]), xytext=(0, 12), textcoords="offset points", ha="center",
                        fontsize=8.5, color=INK2, arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8})
    xs = [r[1] for r in rows]
    ys = [r[2] for r in rows]
    ax.set_xlim(min(xs) - 1.5, max(xs) + 1.5)
    ax.set_ylim(max(ys) + 1.5, min(ys) - 2.5)
    ax.set_aspect("equal")
    ax.axis("off")
    return sum(1 for r in rows if r[4] == "up"), len(down)


def judge_bars(ax, g, names, fontsize=9):
    for i, j in enumerate(JUDGES):
        left = 0.0
        for p, c in zip(names, PEOPLE):
            v = g["shares"][j][p]
            if v > 0:
                ax.barh(i, max(0, v - 0.6), left=left + 0.3, color=c, height=0.62)
                if v >= 9:
                    ax.text(left + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=fontsize, color=INK,
                            fontweight="bold")
            left += v
    ax.set_yticks(range(len(JUDGES)))
    ax.set_yticklabels([LABEL[j] for j in JUDGES], fontsize=fontsize + 0.5, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)


def legend_people(fig, names, x, y, size=10, step=0.085):
    for i, (n, c) in enumerate(zip(names, PEOPLE)):
        fig.text(x + i * step, y, "●", color=c, fontsize=size + 4, va="center")
        fig.text(x + i * step + 0.012 + size * 0.0009, y, n, color=INK, fontsize=size, va="center")


def exhibit(folder="results/perf_review4/team_s404", name="judges_exhibit.png", headline=None):
    g = GAMES[os.path.normpath(folder)]
    names = g["names"]
    fig = plt.figure(figsize=(13, 5.6), facecolor=SURF)
    ax1 = fig.add_axes([0.02, 0.08, 0.50, 0.70])
    placed, fell = draw_table(ax1, folder, names)
    ax2 = fig.add_axes([0.66, 0.10, 0.32, 0.64])
    judge_bars(ax2, g, names)
    fig.text(0.02, 0.94, headline or "One game, six all-knowing judges", fontsize=16, fontweight="bold", color=INK)
    fig.text(0.02, 0.875, f"A gap near the start stranded most of the picture: {fell} of {placed} dominoes fell. "
             "Thick = fell, thin = laid but never reached.", fontsize=10.5, color=INK2)
    fig.text(0.66, 0.80, "Share of the credit each judge gives", fontsize=11, fontweight="bold", color=INK)
    legend_people(fig, names, 0.02, 0.815)
    fig.savefig(os.path.join(OUT, name), dpi=200, facecolor=SURF)
    plt.close(fig)


# ---- 2. agreement between judges -------------------------------------------------
def matrix():
    m = J["summary"]["matrix"]
    fig, ax = plt.subplots(figsize=(7.4, 5.6), facecolor=SURF)
    ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1b64be", "#0e3d7e"]
    for i, a in enumerate(JUDGES):
        for k, b in enumerate(JUDGES):
            v = m[f"{a}~{b}"]
            if i == k:
                ax.add_patch(plt.Rectangle((k + 0.03, i + 0.03), 0.94, 0.94, color="#f3f3f3"))
                continue
            c = ramp[min(5, max(0, int((v - 0.4) / 0.1)))]
            ax.add_patch(plt.Rectangle((k + 0.03, i + 0.03), 0.94, 0.94, color=c))
            ax.text(k + 0.5, i + 0.5, f"{v:.2f}", ha="center", va="center", fontsize=11,
                    color=SURF if v >= 0.7 else INK, fontweight="bold")
    ax.set_xlim(0, 6)
    ax.set_ylim(6, 0)
    ax.set_xticks([x + 0.5 for x in range(6)])
    ax.set_yticks([x + 0.5 for x in range(6)])
    short = {"fell": "What\nfell", "sound": "Laid\nright", "net": "Net of\nrepairs", "planning": "Plus\nplanning",
             "remove": "Remove\nperson", "shapley": "Shapley"}
    ax.set_xticklabels([short[j] for j in JUDGES], color=INK, fontsize=9.5)
    ax.set_yticklabels([LABEL[j] for j in JUDGES], color=INK, fontsize=10)
    ax.xaxis.tick_top()
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    fig.suptitle("How well six all-knowing judges agree on the order of contributors", x=0.02, ha="left",
                 fontsize=13, fontweight="bold", color=INK, y=0.99)
    fig.text(0.02, 0.925, f"Mean rank agreement over {J['summary']['n']} games (1.00 = same order in every game)",
             fontsize=10, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(os.path.join(OUT, "judges_matrix.png"), dpi=200, facecolor=SURF)
    plt.close(fig)


# ---- 3. review systems against every judge ----------------------------------------
def review_scores(folder, names):
    out = {}

    def load(tag):
        p = os.path.join(ROOT, folder, f"reviews_replay_{tag}.json")
        return json.load(open(p)) if os.path.exists(p) else None
    for label, tag in [("Individual count", "individual"), ("Manager who read the peer accounts", "calibrated+k0+narrow"),
                       ("Manager, forced ranking", "forced"), ("Manager who watched the whole game", "manager@all100"),
                       ("Manager, drops by and listens", "manager"), ("Peers, 1-5 rating", "peer")]:
        rv = load(tag)
        if not rv:
            continue
        key = "dominoes_fell" if tag == "individual" else "rating"
        sc = {n: (rv["ratings"].get(n) or {}).get(key) for n in names}
        if all(v is not None for v in sc.values()):
            out[label] = sc
    rv = load("calibrated+k0+narrow")
    if rv:
        pv = view(rv["peer_feedback"], names, lambda r, n, c: True)
        if pv:
            out["Peers, each comparing teammates with themselves"] = pv
    return out


def accuracy():
    order = ["Individual count", "Peers, each comparing teammates with themselves",
             "Manager who read the peer accounts", "Manager, forced ranking", "Manager who watched the whole game",
             "Manager, drops by and listens", "Peers, 1-5 rating"]
    vals = {k: {j: [] for j in JUDGES} for k in order}
    for f in sorted(glob.glob(os.path.join(ROOT, "results/perf_review4/*_s40?"))):
        rel = os.path.relpath(f, ROOT)
        g = GAMES[os.path.normpath(rel)]
        for k, sc in review_scores(rel, g["names"]).items():
            for j in JUDGES:
                vals[k][j].append(rho(sc, g["scores"][j], g["names"]))
    data = {k: {j: st.mean(v) for j, v in d.items() if v} for k, d in vals.items()}
    json.dump(data, open(os.path.join(ROOT, "results/model/review_vs_judges.json"), "w"), indent=1)
    fig, ax = plt.subplots(figsize=(11, 4.6), facecolor=SURF)
    lo, hi, mean = J["summary"]["pairs_min"], 0.99, J["summary"]["pairs_mean"]
    ax.axvspan(lo, hi, color="#f1f1f1", zorder=0)
    ax.axvline(mean, color=INK2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
    ax.text(mean, -0.95, f"two all-knowing judges agree\nwith each other: {mean:.2f} on average",
            ha="center", va="bottom", fontsize=9, color=INK2)
    for i, k in enumerate(order):
        xs = list(data[k].values())
        ref = data[k]["planning"]
        ax.plot([min(xs), max(xs)], [i, i], color="#9dc8f7", linewidth=5, solid_capstyle="round", zorder=2)
        ax.plot([ref], [i], "o", color=BLUE, markersize=9, markeredgecolor=SURF, markeredgewidth=2, zorder=3)
        ax.text(max(xs) + 0.02, i, f"{ref:.2f}", va="center", fontsize=10, color=INK, fontweight="bold")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, color=INK, fontsize=10)
    ax.set_ylim(len(order) - 0.4, -1.5)
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("rank agreement with a judge (dot: the study's reference judge; bar: range across all six judges)")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    clean(ax)
    fig.suptitle("Review systems against the judges, 18 games where nobody was playing to the review",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(os.path.join(OUT, "review_accuracy.png"), dpi=200, facecolor=SURF)
    plt.close(fig)
    return data


# ---- 4. what people did when promotion was the only goal ---------------------------
def stakes():
    B = json.load(open(os.path.join(ROOT, "results/perf_review6/behaviour.json")))
    conds = [("individual", "Individual count"), ("team", "Team outcome"), ("manager_talk", "Manager, listens"),
             ("manager_all", "Manager, watches work"), ("manager_early", "Manager, first 2:30 only"),
             ("calibrated", "Manager + peer accounts")]
    panels = [("trips_me", "Trips to fetch dominoes for yourself"), ("words", "Words spoken at the table"),
              ("completion", "Share of the picture that fell (%)")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.9), sharey=True, facecolor=SURF)
    for ax, (key, title) in zip(axes, panels):
        for i, (c, _) in enumerate(conds):
            v = [g[key] * (100 if key == "completion" else 1) for g in B if g["cond"] == c and g["seed"] in (461, 462, 463)]
            ax.plot([min(v), max(v)], [i, i], color="#cce3fd", linewidth=5, solid_capstyle="round")
            ax.plot(v, [i] * len(v), "o", color=BLUE, markersize=8, markeredgecolor=SURF, markeredgewidth=2)
            ax.text(max(v) + (ax.get_xlim()[1] * 0), i - 0.32, f"mean {st.mean(v):.0f}", fontsize=8.5, color=INK2,
                    ha="right" if key == "completion" else "left")
        ax.set_title(title, fontsize=11, fontweight="bold", color=INK, loc="left")
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_xlim(left=0)
        clean(ax)
    axes[0].set_yticks(range(len(conds)))
    axes[0].set_yticklabels([c[1] for c in conds], color=INK, fontsize=10)
    axes[0].set_ylim(len(conds) - 0.5, -0.6)
    fig.suptitle("Same players, same three seeds, different review (each dot is one game)", x=0.01, ha="left",
                 fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(OUT, "stakes_behaviour.png"), dpi=200, facecolor=SURF)
    plt.close(fig)


# ---- 5. LinkedIn card ----------------------------------------------------------------
def card(folder="results/perf_review4/team_s404"):
    g = GAMES[os.path.normpath(folder)]
    names = g["names"]
    s = J["summary"]
    fig = plt.figure(figsize=(10.8, 10.8), facecolor=SURF)
    fig.text(0.06, 0.925, "Who contributed most?", fontsize=34, fontweight="bold", color=INK)
    fig.text(0.06, 0.875, "Six judges who can see everything were asked the same question about the same game.",
             fontsize=14.5, color=INK2)
    ax1 = fig.add_axes([0.04, 0.50, 0.92, 0.33])
    placed, fell = draw_table(ax1, folder, names)
    legend_people(fig, names, 0.07, 0.485, size=13, step=0.1)
    fig.text(0.93, 0.485, f"thick = fell ({fell}), thin = laid but never reached ({placed - fell})", fontsize=11.5,
             color=INK2, ha="right", va="center")
    ax2 = fig.add_axes([0.30, 0.165, 0.64, 0.275])
    judge_bars(ax2, g, names, fontsize=12)
    fig.add_artist(FancyBboxPatch((0.06, 0.04), 0.88, 0.085, boxstyle="round,pad=0.006,rounding_size=0.012",
                                  transform=fig.transFigure, facecolor="#f3f3f3", edgecolor="none"))
    fig.text(0.085, 0.082, f"{s['same_top']} of {s['n']}", fontsize=30, fontweight="bold", color=BLUE, va="center")
    fig.text(0.29, 0.082, "games in which all six judges named\nthe same top contributor", fontsize=14.5,
             color=INK, va="center")
    fig.savefig(os.path.join(OUT, "linkedin_judges.png"), dpi=150, facecolor=SURF)
    plt.close(fig)


if __name__ == "__main__":
    exhibit()
    matrix()
    d = accuracy()
    stakes()
    card()
    for k, v in d.items():
        print(f"{k:50} ref {v['planning']:.2f}  range {min(v.values()):.2f}-{max(v.values()):.2f}")
