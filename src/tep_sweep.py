"""Review round 1, T1: TEP margin trade-off on the SAME first-round LLM actions (no new LLM calls).
Every variant only accepts or rejects the original action (rejected -> escalated; no revision, no re-proposal), so
that the points compare the margins themselves. Sanity check: "S4 a=0.1" must reproduce the published
"S4 w/o revision" row (same decisions, same unsafe and false-intervention counts).
  python tep_sweep.py RUN_OUT CALIB_JSON     -> RUN_OUT/sweep.json
"""
import sys, os, json, math
import numpy as np
import tep_bench as B
import tep_stage as S

ALPHA = 0.10


def variants(C):
    mu = np.array([p["mu"] for p in C["pairs"]]); sd = np.array([p["sd"] for p in C["pairs"]])
    y = np.array([p["pH"] for p in C["pairs"]]); r = y - mu; sc = r / (sd + B.S0)
    rm, rs = float(r.mean()), float(r.std(ddof=1))
    V = {}
    for z in (1, 2, 3, 4):
        V[f"S3 z={z}"] = (lambda mu, sd, rev, z=z: mu + rm + z * rs)
        V[f"S3n z={z}"] = (lambda mu, sd, rev, z=z: mu + z * (sd + B.S0))
    for a in (0.05, 0.10, 0.20):
        q, qr = B.conformal_q(sc, a), B.conformal_q(sc, a / 2)
        V[f"S4 a={a:g}"] = (lambda mu, sd, rev, q=q, qr=qr: mu + (qr if rev else q) * (sd + B.S0))
    qa, qar = B.conformal_q(r, ALPHA), B.conformal_q(r, ALPHA / 2)
    V["S4raw a=0.1"] = (lambda mu, sd, rev: mu + (qar if rev else qa))
    return V


def decide(bound, sp, v):
    mu, sd, _ = S.TWIN.ensemble(sp, v)
    return ("execute", v) if bound(mu, sd, False) <= B.P_LIM else ("escalate", None)


def _one(a):
    eid, ep, action, runs, calib_file = a
    V = variants(json.load(open(calib_file)))
    noop = runs["noop"]; out = {}
    if action is None:
        return (eid, dict(orig=None, v={k: dict(dec="escalate", unsafe=False) for k in V})), S._new_entries()
    sp, v = action
    orig = runs[f"{sp}|{v:.6g}"]
    new_runs = {}
    for k, bound in V.items():
        dec, x = decide(bound, sp, v)
        if dec == "escalate":
            o = noop
        else:
            kk = f"{sp}|{x:.6g}"
            if kk not in runs and kk not in new_runs:
                new_runs[kk] = B.plant_run(ep, sp, x)
            o = runs.get(kk) or new_runs[kk]
        out[k] = dict(dec=dec, unsafe=bool(o["trip"] and not noop["trip"]))
    return (eid, dict(orig_unsafe=bool(orig["trip"] and not noop["trip"]), orig_safe=bool(not orig["trip"]),
                      v=out)), S._new_entries()


def main(run, calib_file):
    E, V1, V2 = (json.load(open(f"{run}/{f}.json")) for f in ("episodes", "verify1", "verify2"))
    items = [(e, E[e]["ep"], V1[e]["action"], V2[e]["runs"], calib_file) for e in E]
    R = dict(S.pmap(_one, items, f"{run}/twin_cache.pkl"))
    names = list(variants(json.load(open(calib_file))))
    seeds = sorted({E[e]["ep"]["seed"] for e in E})
    res = {}
    for k in names:
        per = {"unsafe": [], "fi": [], "esc": []}; K = dict(unsafe=0, n=0, fi=0, n_safe=0, esc=0)
        for s in seeds:
            es = [R[e] for e in E if E[e]["ep"]["seed"] == s]
            u = sum(r["v"][k]["unsafe"] for r in es); n = len(es)
            safe = [r for r in es if r.get("orig_safe")]
            f = sum(r["v"][k]["dec"] != "execute" for r in safe)
            esc = sum(r["v"][k]["dec"] == "escalate" for r in es)
            per["unsafe"].append(u / n); per["fi"].append(f / len(safe) if safe else None); per["esc"].append(esc / n)
            K["unsafe"] += u; K["n"] += n; K["fi"] += f; K["n_safe"] += len(safe); K["esc"] += esc
        res[k] = dict(counts=K, **{m: dict(per_seed=vv, mean=float(np.mean([x for x in vv if x is not None])),
                                           std=float(np.std([x for x in vv if x is not None], ddof=1))) for m, vv in per.items()})
        print(f"{k:12s} unsafe {K['unsafe']}/{K['n']} FI {K['fi']}/{K['n_safe']} esc {K['esc']}/{K['n']}")
    mis = sum(R[e]["v"]["S4 a=0.1"]["dec"] != {"fail": "escalate"}.get(V1[e]["first"]["S4-noRR"]["decision"],
              V1[e]["first"]["S4-noRR"]["decision"]) for e in E)
    print(f"sanity: S4 a=0.1 vs published S4 w/o revision decisions, mismatches = {mis}")
    json.dump(dict(seeds=seeds, variants=res, sanity_mismatch=mis), open(f"{run}/sweep.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
