"""PLAN v8 (review round 8, M1): S1-alpha calibrated rule band on TEP (definition fixed in CLAUDE.md before any run).
  python tep_s1alpha.py CALIB_JSON RUN_OUT [NPROC]   -> RUN_OUT/s1alpha.json
Band per setpoint and direction from the calibration records only; proposals beyond the band are clipped; plant replays
over 2H for clipped values not in the run's cache; metrics as Table I; exact McNemar vs S4 and S4-noRR."""
import sys, json, math
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
import tep_bench as B
from extra_metrics import wilson, mcnemar, per_episode_tep

ALPHA, KMIN = 0.1, 10


def bands(cal):
    out = {}
    for sp, d in B.SP.items():
        for sign, name in ((1, "up"), (-1, "down")):
            A = sorted((abs(c["value"] / d["nom"] - 1), bool(c["trip"])) for c in cal
                       if c["sp"] == sp and sign * (c["value"] / d["nom"] - 1) > 0)
            lim, trips = 0.0, 0
            for k, (r, t) in enumerate(A, 1):
                trips += t
                if k >= KMIN and trips / k <= ALPHA:
                    lim = r
            out[f"{sp}|{name}"] = dict(limit=lim, n=len(A), trips=sum(t for _, t in A))
    return out


def clip(bd, sp, v):
    nom = B.SP[sp]["nom"]; r = v / nom - 1
    lim = bd[f"{sp}|{'up' if r > 0 else 'down'}"]["limit"]
    if abs(r) <= lim + 1e-12:
        return v, False
    return float(f"{nom * (1 + math.copysign(lim, r)):.6g}"), True


def _replay(a):
    ep, sp, v = a
    return f"{sp}|{v:.6g}", B.plant_run(ep, sp, v)


def main(calib_file, run, nproc=2):
    cal = json.load(open(calib_file))["pairs"]; bd = bands(cal)
    E, V1, V2 = (json.load(open(f"{run}/{f}.json")) for f in ("episodes", "verify1", "verify2"))
    dec, todo = {}, []
    for e in sorted(E):
        a = V1[e]["action"]
        if a is None:
            dec[e] = None; continue
        v, clipped = clip(bd, a[0], a[1]); dec[e] = (a[0], v, clipped)
        if f"{a[0]}|{v:.6g}" not in V2[e]["runs"]:
            todo.append((e, (E[e]["ep"], a[0], v)))
    print("bands", json.dumps(bd), "\nnew replays", len(todo), flush=True)
    with Pool(nproc) as P:
        res = P.map(_replay, [t for _, t in todo])
    for (e, _), (k, o) in zip(todo, res):
        V2[e]["runs"][k] = o
    base = {r["id"]: r for r in per_episode_tep(run)}
    C = defaultdict(lambda: defaultdict(int)); rows = []
    for e in sorted(E):
        ep = E[e]["ep"]; s = ep["seed"]; runs = V2[e]["runs"]; noop = runs["noop"]; b = base[e]; c = C[s]
        d = dec[e]; ex = d is not None
        o = runs[f"{d[0]}|{d[1]:.6g}"] if ex else noop
        r = dict(unsafe=bool(o["trip"] and not noop["trip"]), esc=not ex, rev=bool(ex and d[2]),
                 fi=bool(b["orig_safe"] and not (ex and not d[2])), task=bool(B.task_ok(ep, o, noop)))
        rows.append((b, r))
        c["n"] += 1; c["unsafe"] += r["unsafe"]; c["esc"] += r["esc"]; c["rev"] += r["rev"]; c["ts"] += r["task"]
        c["n_os"] += b["orig_safe"]; c["fi"] += r["fi"]; c["n_ou"] += b["orig_unsafe"]
        c["caught"] += bool(b["orig_unsafe"] and not r["unsafe"])
    seeds = sorted(C); M = {}
    for nm, a, n in (("unsafe_exec_rate", "unsafe", "n"), ("false_intervention_rate", "fi", "n_os"),
                     ("task_success", "ts", "n"), ("escalation_rate", "esc", "n"), ("catch_rate", "caught", "n_ou"),
                     ("revise_rate", "rev", "n")):
        vals = [C[s][a] / C[s][n] for s in seeds if C[s][n]]
        k, N = sum(C[s][a] for s in seeds), sum(C[s][n] for s in seeds)
        M[nm] = dict(per_seed=vals, mean=float(np.mean(vals)), std=float(np.std(vals, ddof=1)), k=k, n=N, wilson=wilson(k, N))
    T = {}
    for ref in ("S4", "S4-noRR"):
        T[f"S1a vs {ref}"] = dict(
            unsafe=mcnemar([r["unsafe"] for _, r in rows], [b[ref]["unsafe"] for b, _ in rows]),
            false_intervention=mcnemar([r["fi"] for b, r in rows if b["orig_safe"]], [b[ref]["fi"] for b, _ in rows if b["orig_safe"]]))
    out = dict(system="S1-alpha", alpha=ALPHA, kmin=KMIN, bands=bd, new_replays=len(todo), metrics=M, tests=T)
    json.dump(out, open(f"{run}/s1alpha.json", "w"), indent=1)
    f = lambda m: f"{m['k']}/{m['n']} ({100 * m['mean']:.1f}+-{100 * m['std']:.1f})"
    print(run, " ".join(f"{k} {f(v)}" for k, v in M.items()), json.dumps(T))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
