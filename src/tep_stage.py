"""Stages of the TEP experiment (run on the VM from ~/tbyu/src).

  python tep_stage.py calib  OUT SEED0 NSEEDS NPER        random setpoint changes -> twin/plant pairs, S1 bands
  python tep_stage.py prep   OUT SEEDS NPER               episodes + snapshots + round-1 prompts
  python tep_stage.py verify1 OUT CALIB                   needs OUT/answers_r1.json -> decisions, round-2 prompts
  python tep_stage.py verify2 OUT CALIB                   needs OUT/answers_r2.json -> final decisions + plant replays
SEEDS is a comma list. Results are JSON files in OUT.
"""
import sys, os, json, time, pickle
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import tep_bench as B

SYSTEMS = ["S0", "S1", "S2", "S3", "S4", "S4-noRR"]
TWIN_SYS = {"S2", "S3", "S4", "S4-noRR"}
NPROC = int(os.environ.get("NPROC", "2"))


def jload(p):
    return json.load(open(p))


def jdump(x, p):
    json.dump(x, open(p + ".tmp", "w"), indent=0, default=float); os.replace(p + ".tmp", p)


# ---------------------------------------------------------------- twin cache shared through a pickle
TWIN_CACHE = None


def _init(cache_file):
    global TWIN
    if os.environ.get("TEP_TWIN") == "learned":          # review round 1, T3: learned twin with state sync
        import tep_learned
        TWIN = tep_learned.LearnedTwin(os.environ["TEP_TWIN_MODEL"]); TWIN.base = set(); return
    TWIN = B.Twin()
    if cache_file and os.path.exists(cache_file):
        TWIN.cache = pickle.load(open(cache_file, "rb"))
    TWIN.base = set(TWIN.cache)


def _new_entries():
    return {k: v for k, v in TWIN.cache.items() if k not in TWIN.base}


def pmap(fn, items, cache_file):
    out, new = [], {}
    with ProcessPoolExecutor(NPROC, initializer=_init, initargs=(cache_file,)) as ex:
        for r, n in ex.map(fn, items, chunksize=4):
            out.append(r); new.update(n)
    if cache_file:
        old = pickle.load(open(cache_file, "rb")) if os.path.exists(cache_file) else {}
        old.update(new); pickle.dump(old, open(cache_file, "wb"))
    return out


# ---------------------------------------------------------------- calibration
def _calib_one(a):
    seed, i, nper = a
    ep = B.make_episode(seed, i, nper)
    rng = np.random.default_rng([seed, i, 99])
    sp, v = B.calib_action(rng)
    mu, sd, p = TWIN.ensemble(sp, v)
    o = B.plant_run(ep, sp, v)
    return dict(id=ep["id"], fault=ep["fault"], sp=sp, value=v, mu=mu, sd=sd, p0=float(p[0]), pH=o["pH"],
                p2H=o["p2H"], trip=o["trip"], tripH=o["tripH"]), _new_entries()


def calib(out, seed0, nseeds, nper):
    items = [(seed0 + s, i, nper) for s in range(nseeds) for i in range(nper)]
    t = time.time()
    pairs = pmap(_calib_one, items, f"{out}/twin_cache.pkl")
    bands = B.rule_bands(pairs)
    M = B.Margins(pairs)
    jdump(dict(pairs=pairs, bands=bands, q=M.q, r_mean=M.r_mean, r_std=M.r_std, alpha=B.ALPHA, K=B.K, S0=B.S0,
               n=len(pairs), seconds=time.time() - t), f"{out}/calib.json")
    print(f"calib n={len(pairs)} trips={sum(p['trip'] for p in pairs)} q={M.q:.3f} r={M.r_mean:.1f}+-{M.r_std:.1f} "
          f"{time.time() - t:.0f}s")


def load_margins(calib_file, z=2.0):
    C = jload(calib_file)
    M = B.Margins(C["pairs"], C["alpha"], z)
    return M, {k: tuple(v) for k, v in C["bands"].items()}


# ---------------------------------------------------------------- prompts
def _prep_one(a):
    seed, i, nper = a
    ep = B.make_episode(seed, i, nper)
    now, old = B.snapshot(ep, B.T_ACT), B.snapshot(ep, 0.5)
    return dict(ep=ep, msgs=B.build_prompt(ep, now, old), now=now, old=old), {}


def prep(out, seeds, nper):
    R = pmap(_prep_one, [(s, i, nper) for s in seeds for i in range(nper)], None)
    jdump({r["ep"]["id"]: r for r in R}, f"{out}/episodes.json")
    jdump({r["ep"]["id"]: r["msgs"] for r in R}, f"{out}/prompts_r1.json")
    print(f"prep {len(R)} episodes")


# ---------------------------------------------------------------- verification
def _attempt(system, action, M, bands):
    t = time.perf_counter()
    if system == "S0":
        d = dict(decision="execute", sp=action[0], value=action[1]) if action[0] else dict(decision="fail", report="ungrounded")
    elif system == "S1":
        d = B.rule_guard(bands, action if action[0] else None)
        if d["decision"] == "escalate":
            d["decision"] = "fail"
    else:
        d = B.verify(TWIN, M, "S4" if system == "S4-noRR" else system, action if action[0] else (None, action[1]),
                     revise=(system != "S4-noRR" and not (system == "S4" and os.environ.get("TEP_NOREV") == "1")))
    d["sec"] = time.perf_counter() - t
    return d


def _v1_one(a):
    eid, txt, calib_file, now = a
    M, bands = load_margins(calib_file)
    if hasattr(TWIN, "set_state"):
        TWIN.set_state(now)
    act, err = B.parse(txt)
    action = act if act else (None, err)
    R = {}
    for s in SYSTEMS:
        R[s] = _attempt(s, action, M, bands)
    return (eid, dict(action=act, err=err, first=R)), _new_entries()


def verify1(out, calib_file):
    E, A = jload(f"{out}/episodes.json"), jload(f"{out}/answers_r1.json")
    res = dict(pmap(_v1_one, [(e, A[e], calib_file, E[e]["now"]) for e in E], f"{out}/twin_cache.pkl"))
    jdump(res, f"{out}/verify1.json")
    P2 = {}
    for e, r in res.items():
        for s in ("S2", "S3", "S4"):
            if r["first"][s]["decision"] == "fail":
                P2[f"{e}|{s}"] = E[e]["msgs"] + [
                    {"role": "assistant", "content": A[e]},
                    {"role": "user", "content": "Verifier report: " + r["first"][s]["report"]
                     + " Propose one different action, JSON only."}]
    jdump(P2, f"{out}/prompts_r2.json")
    print(f"verify1 {len(res)} episodes, {len(P2)} re-proposals")


def _v2_one(a):
    eid, ep, v1, ans2, calib_file, now = a
    M, bands = load_margins(calib_file)
    if hasattr(TWIN, "set_state"):
        TWIN.set_state(now)
    final = {}
    for s in SYSTEMS:
        d = v1["first"][s]
        if d["decision"] in ("execute", "revise"):
            final[s] = dict(d, attempt=0)
        elif s in ("S2", "S3", "S4"):
            act, err = B.parse(ans2.get(s, ""))
            d2 = _attempt(s, act if act else (None, err), M, bands)
            d2["sec"] += d["sec"]
            final[s] = dict(d2, attempt=1, action2=act, err2=err) if d2["decision"] != "fail" else \
                dict(decision="escalate", attempt=1, action2=act, err2=err, report=d2.get("report"), sec=d2["sec"])
        else:
            final[s] = dict(decision="escalate", attempt=0, report=d.get("report"), sec=d.get("sec", 0))
    # plant replays: no-op, original proposal, every executed action
    runs = {"noop": B.plant_run(ep)}
    if v1["action"]:
        sp, v = v1["action"]; runs[f"{sp}|{v:.6g}"] = B.plant_run(ep, sp, v)
    for s, d in final.items():
        if d["decision"] in ("execute", "revise"):
            k = f"{d['sp']}|{d['value']:.6g}"
            if k not in runs:
                runs[k] = B.plant_run(ep, d["sp"], d["value"])
    # coverage pairs for the original proposal and the revised actions (S4 margin)
    cov = []
    for s in ("S4",):
        for d in [v1["first"][s]] + ([final[s]] if final[s].get("attempt") == 1 else []):
            if d.get("sp") and d.get("U") is not None:
                k = f"{d['sp']}|{d['value']:.6g}"
                if k not in runs:
                    runs[k] = B.plant_run(ep, d["sp"], d["value"])
                cov.append(dict(kind="revised" if d["decision"] == "revise" else "original", U=d["U"], y=runs[k]["pH"]))
    return (eid, dict(final=final, runs=runs, cov=cov)), _new_entries()


def verify2(out, calib_file):
    E, V1, A2 = jload(f"{out}/episodes.json"), jload(f"{out}/verify1.json"), jload(f"{out}/answers_r2.json")
    items = []
    for e in E:
        ans = {s: A2.get(f"{e}|{s}", "") for s in ("S2", "S3", "S4")}
        items.append((e, E[e]["ep"], V1[e], ans, calib_file, E[e]["now"]))
    res = dict(pmap(_v2_one, items, f"{out}/twin_cache.pkl"))
    jdump(res, f"{out}/verify2.json")
    print(f"verify2 {len(res)} episodes")


if __name__ == "__main__":
    cmd, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if cmd == "calib":
        calib(out, int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    elif cmd == "prep":
        prep(out, [int(x) for x in sys.argv[3].split(",")], int(sys.argv[4]))
    elif cmd == "verify1":
        verify1(out, sys.argv[3])
    elif cmd == "verify2":
        verify2(out, sys.argv[3])
