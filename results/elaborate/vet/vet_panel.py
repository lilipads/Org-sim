"""Check the elaborateness judges on pictures of known complexity: finished games and rendered designs."""
import glob, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from concurrent.futures import ThreadPoolExecutor
from orgsim.agents.llm import CallLog
from orgsim.design_check import elaborate_panel, structure_stats
from orgsim.oracle import world_from_rows

here = os.path.dirname(__file__)
log = CallLog(os.path.join(here, "calls.jsonl"))
items = []
games = sorted(glob.glob("results/perf_review4/*_s40?") + glob.glob("results/perf_review6/*_s46?") +
               glob.glob("results/design_guide/*") + glob.glob("results/staffing_sonnet/t*_s10?"))
for g in games:
    if not os.path.exists(g + "/judge.png"):
        continue
    L = json.load(open(g + "/log.json"))
    down = {int(k) for k in (L.get("push") or {}).get("times", {})}
    w = world_from_rows(L["turns"][-1]["snapshot"])
    s = json.load(open(g + "/summary.json"))
    items.append({"name": g, "png": g + "/judge.png", "animal": s.get("team_intent"), **structure_stats(w, down)})
items = sorted(items, key=lambda x: x["fell"])
pick = items[:: max(1, len(items) // 14)][:14]
pick += [{"name": p, "png": p} for p in sorted(glob.glob("experiments/designs/whale_*.png"))]


def rate(it):
    r = elaborate_panel(it["png"], log, model="sonnet")
    return {**it, "elaborate": r["elaborate"], "scores": [x["score"] for x in r["ratings"]],
            "features": r["features"], "why": r["ratings"][0]["why"]}


with ThreadPoolExecutor(4) as ex:
    out = list(ex.map(rate, pick))
json.dump(out, open(os.path.join(here, "vet.json"), "w"), indent=1)
for o in out:
    print(f"{o['name'][-28:]:28} {str(o.get('animal')):9} fell {o.get('fell','-'):>4} ends {o.get('ends','-'):>3} "
          f"branches {o.get('branches','-'):>3}  scores {o['scores']} features {o['features']}  | {o['why'][:90]}")
