"""Pause each running game at its first saved log (2:00 of game time), render the sketch on the pad and the table,
and leave the game paused for a look. Resume with: kill -CONT <pid>; abandon with: kill <pid>.

    python3 results/elaborate/sketch_gate.py results/elaborate/t4m10_s501 ...
"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from orgsim.design_check import ideal_png
from orgsim.oracle import world_from_rows
from orgsim.render import picture_png


def pid_of(folder):
    out = subprocess.run(["pgrep", "-f", f"pilot_live.py.*--out {folder}$"], capture_output=True, text=True).stdout
    return [int(p) for p in out.split()]


def pad_now(log):
    cur = []
    for h in (log.get("scratchpad") or {}).get("history") or []:
        cur = ([] if h.get("cleared") else cur) + list(h.get("strokes") or [])
    return cur[-60:]


todo = [f.rstrip("/") for f in sys.argv[1:]]
done = set()
while len(done) < len(todo):
    for f in todo:
        if f in done:
            continue
        p = os.path.join(f, "log.json")
        if os.path.exists(os.path.join(f, "summary.json")):
            done.add(f)
            print(f"{f}: already finished", flush=True)
            continue
        if not os.path.exists(p):
            continue
        pids = pid_of(f)
        for q in pids:
            os.kill(q, 19)                                    # SIGSTOP: game time stands still
        time.sleep(1)
        log = json.load(open(p))
        strokes = pad_now(log)
        ideal_png(strokes, os.path.join(f, "gate_sketch.png"))
        rows = log["turns"][-1]["snapshot"]
        picture_png(world_from_rows(rows), os.path.join(f, "gate_table.png"), scale=28)
        hist = log["scratchpad"]["history"]
        print(f"{f}: paused pids {pids} at {log['turns'][-1]['clock']}; {len(strokes)} strokes on the pad, "
              f"{len(hist)} pad edits (last at {hist[-1]['t'] if hist else '-'} s by {hist[-1]['who'] if hist else '-'}); "
              f"{sum(1 for r in rows if r[4] == 'up')} dominoes standing", flush=True)
        done.add(f)
    time.sleep(5)
