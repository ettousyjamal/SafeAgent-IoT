"""Verification time of S4 with an EMPTY twin cache (python tep_timing.py OUT CALIB N -> OUT/timing.json)."""
import sys, json, time
import numpy as np
import tep_bench as B, tep_stage as S

out, cf, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
E, A = json.load(open(f"{out}/episodes.json")), json.load(open(f"{out}/answers_r1.json"))
M, _ = S.load_margins(cf)
T, R = [], []
for e in list(E)[:n]:
    act, err = B.parse(A[e])
    if not act:
        continue
    tw = B.Twin()                                   # empty cache: every member is simulated
    t = time.perf_counter(); d = B.verify(tw, M, "S4", act); T.append(time.perf_counter() - t); R.append(tw.runs)
json.dump(dict(seconds=T, twin_runs=R, mean=float(np.mean(T)), std=float(np.std(T, ddof=1)), n=len(T)), open(f"{out}/timing.json", "w"))
print(f"timing n={len(T)} {np.mean(T):.1f}+-{np.std(T, ddof=1):.1f} s, twin runs {np.mean(R):.1f}")
