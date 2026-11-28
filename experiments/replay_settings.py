"""Replay reviews with controlled settings on finished games (PERF_REVIEW_STUDY.md §17).

Each variant is a review system plus settings; every variant is run on every game folder given, a few at a time.
Finished outputs are skipped.

    python3 experiments/replay_settings.py --variants manager@all33 manager@talk15 --jobs 4 results/perf_review4/*_s40?

Variant names: <review>            the review with default settings
               <review>@<sees><share>   manager settings, e.g. manager@all33, forced@build33, calibrated@talk15
               calibrated+k0       peer settings: +k<percent> = how much of a teammate's building a peer must have
                                   watched to judge them (k0 = everyone judges everyone; also asks each person to
                                   nominate a reviewer); +narrow = the smaller first-hand log with no outcome
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.join(os.path.dirname(__file__), "..")


def command(folder: str, variant: str) -> tuple:
    s = int(re.search(r"_s(\d+)", os.path.basename(folder)).group(1))
    names = "Maya,Tom,Priya,Leo" if s % 2 else "Sofia,Omar,Hana,Jack"
    variant, *peer = variant.split("+")              # e.g. calibrated+k0+narrow
    review, _, setting = variant.partition("@")
    cmd = [sys.executable, "experiments/pilot_live.py", "--view", "image", "--big", "--model", "sonnet", "--names",
           names, "--seed", str(s), "--review", review, "--wide-hands", "--out", folder, "--reviews-only"]
    base = os.path.basename(folder)
    if "perf_review6" in folder:                    # stakes games: depot, no styles
        cmd += ["--depot", "--stakes"]
    elif base.startswith("runner"):
        cmd += ["--styles", "--depot", "--runner-seat", "auto"]
    else:
        cmd += ["--styles"]
    out = f"reviews_replay_{review}.json"
    if setting:
        m = re.match(r"([a-z]+)(\d+)$", setting)
        sees, share = m.group(1), int(m.group(2))
        cmd += ["--manager-sees", sees, "--manager-share", str(share / 100)]
        out = f"reviews_replay_{review}@{sees}{share}.json"
    for opt in peer:
        if opt == "narrow":
            cmd += ["--peer-log", "narrow"]
        elif opt.startswith("k"):
            cmd += ["--peer-knows", str(int(opt[1:]) / 100), "--peer-nominate"]
        out = out.replace(".json", f"+{opt}.json")
    return cmd, os.path.join(folder, out)


def run(job: tuple) -> str:
    folder, variant = job
    cmd, out = command(folder, variant)
    if os.path.exists(out):
        return ""
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    open(os.path.join(folder, f"replay_{variant}.txt"), "w").write(p.stdout + p.stderr)
    if "hit your" in p.stdout + p.stderr:
        return f"USAGE LIMIT {folder} {variant}"
    return "" if os.path.exists(out) else f"FAILED {folder} {variant}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--variants", nargs="+", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    jobs = [(f.rstrip("/"), v) for f in args.folders for v in args.variants]
    with ThreadPoolExecutor(args.jobs) as ex:
        for msg in ex.map(run, jobs):
            if msg:
                print(msg, flush=True)
    print(f"{len(jobs)} replays requested")


if __name__ == "__main__":
    main()
