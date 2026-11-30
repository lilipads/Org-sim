"""Is a design buildable? Scripted builders (no AI) trace every stroke with ordinary hand error and no time
pressure, the start is pushed, and we report how much of each stroke falls and how long the build took.

    python3 results/elaborate/design/feasible.py results/elaborate/design/octopus.json [--seeds 4]
"""
import argparse, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from orgsim.dominoes import Physics
from orgsim.game import table_world
from orgsim.live import Decision, LiveAgentBase, LiveConfig, LiveGame


class Tracer(LiveAgentBase):
    def __init__(self, name, jobs, sketcher, strokes):
        super().__init__(name, "table")
        self.jobs, self.sketcher, self.k, self.strokes = list(jobs), sketcher, 0, strokes

    def act(self, obs):
        self.k += 1
        if self.sketcher and self.k == 1:
            return Decision(pad="take", eagerness=9)
        if self.sketcher and self.k == 2:
            return Decision(sketch=self.strokes, pad="put_down")
        if "nothing" in obs["pad_status"].lower():
            return Decision()
        if obs["task"].startswith("Building") and "waiting for the run" not in obs["task"]:
            return Decision(do="continue")
        # a sensible builder starts a stroke whose beginning already has dominoes to grow from
        ready = [j for j in self.jobs if self.ready(j)]
        if ready:
            self.jobs.remove(ready[0])
            return Decision(do="build", strokes=[{"type": "trace", "stroke": ready[0]}])
        if "waiting for the run" in obs["task"]:
            return Decision(do="continue")
        return Decision()

    def ready(self, j):
        if j == 1:
            return True
        x, y = self.strokes[j - 1]["points"][0]
        return any(d.state == "up" for d in self.game.world.near(x, y, 1.4))


def run(strokes, seed, builders=4, bumps=True, big=True):
    rng = random.Random(seed)
    order = list(range(1, len(strokes) + 1))
    rest = order[1:]
    rng.shuffle(rest)
    order = [1] + rest
    names = [chr(65 + i) for i in range(builders)]
    agents = [Tracer(n, order[i::builders], i == 0, strokes) for i, n in enumerate(names)]
    if big:                                   # the settings pilot_live.py uses with --big
        w = table_world("table", 30, 20, 10 ** 6, Physics(pos_sigma=0.025, bump_radius=3.0,
                                                           **({} if bumps else {"bump_chance": 0.0})))
    else:                                     # ... and without it: a 60 x 40 table
        w = table_world("table", 60, 40, 10 ** 6, Physics(**({} if bumps else {"bump_chance": 0.0})))
    cfg = LiveConfig(duration=3600, seed=seed, seconds_per_domino=3.0, freehand_sigma=0.15 if big else 0.3,
                     scratchpad_until=3600, announce_at=(), idle_quiet=15, max_quiet=15)
    g = LiveGame(w, agents, cfg)
    for a in agents:
        a.game = g
    g.run()
    pw = g.pushed_world
    fell = {i for i, d in pw.dominoes.items() if d.state == "down"}
    per = {}
    for k, ids in g.traced.items():
        ids = [i for i in ids if i in pw.dominoes]
        per[k] = (sum(1 for i in ids if i in fell) / len(ids)) if ids else 0.0
    last = max((t["time"] for t in g.log["turns"] if any(e["type"] == "build" and e.get("placed")
                                                         for e in t["events"])), default=0)
    return per, len(fell), sum(1 for d in pw.dominoes.values()), last, g


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sketch")
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--no-bumps", action="store_true")
    ap.add_argument("--table", choices=["big", "large"], default="big",
                    help="big: 30 x 20 (pilot_live --big); large: 60 x 40 (pilot_live without --big)")
    a = ap.parse_args()
    strokes = json.load(open(a.sketch))
    allper = {}
    for s in range(a.seeds):
        per, fell, placed, last, _ = run(strokes, s, bumps=not a.no_bumps, big=a.table == "big")
        for k, v in per.items():
            allper.setdefault(k, []).append(v)
        print(f"seed {s}: fell {fell}/{placed}, last domino laid at {last / 60:.1f} min of building by 4 scripted hands")
    print("mean share of each stroke that falls:",
          {k: round(sum(v) / len(v), 2) for k, v in sorted(allper.items())})
