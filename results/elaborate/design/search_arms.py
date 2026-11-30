"""Random search over the octopus's arm settings for a layout that passes every spacing rule."""
import json, os, random, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
best = None
rng = random.Random(0)
for trial in range(4000):
    arms = []
    for idx, (lo, hi), (l0, l1) in zip((5, 11, 17), ((10, 28), (32, 52), (56, 76)), ((3.0, 4.6), (3.0, 4.2), (2.2, 3.4))):
        arms.append([idx + rng.choice((-1, 0, 1)), rng.uniform(lo, hi), rng.uniform(l0, l1),
                     1, rng.choice((100, 120, 140))])
    json.dump(arms, open(os.path.join(HERE, "octopus_arms.json"), "w"))
    g = runpy.run_path(os.path.join(HERE, "octopus.py"), run_name="search")
    probs = g["check"](g["strokes"])
    total = sum(a[2] for a in arms)                       # prefer long arms: more picture
    score = (len(probs), -total)
    if best is None or score < best[0]:
        best = (score, arms, probs)
        if not probs:
            print(trial, "clean, total arm length", round(total, 1))
json.dump(best[1], open(os.path.join(HERE, "octopus_arms.json"), "w"))
print("best:", best[0], best[1], best[2])
