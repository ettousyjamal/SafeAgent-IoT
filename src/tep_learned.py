"""Learned (data-driven) TEP twin with state synchronization (review round 1, plan v3 T3; fixed before any run).

  python tep_learned.py gen   OUT SEED0 NSEEDS NPER     random setpoint change per episode -> state at the action time
                                                        (mean of the last 6 samples, as the agent's snapshot) + peak pH
  python tep_learned.py fit   TRAIN_DIR CALIB_GEN_DIR CALIB_JSON OUT
                                                        K bootstrap gradient-boosted members on TRAIN; conformal pairs
                                                        on the calibration episodes; S1 bands copied from CALIB_JSON
Twin interface for tep_stage (TEP_TWIN=learned): LearnedTwin(model_file).set_state(snapshot); ensemble(sp, v, k).
"""
import sys, os, json, pickle
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import tep_bench as B
import tepsim as tep

NAMES = [n for n, _, _ in B.SHOW]
SPS = list(B.SP)
K = B.K


def features(sp, value, snap):
    x = [1.0 if sp == s else 0.0 for s in SPS] + [value / B.SP[sp]["nom"] - 1.0]
    # same rounding as the agent's snapshot (tep_bench.snapshot): kPa to 1, others to 0.01
    return np.array(x + [round(float(snap[n]), 0 if u == "kPa" else 2) for n, _, u in B.SHOW])


def _gen_one(a):
    seed, i, nper = a
    ep = B.make_episode(seed, i, nper)
    rng = np.random.default_rng([seed, i, 99])
    sp, v = B.calib_action(rng)                 # identical to the calibration action of tep_stage calib
    r = tep.Simulation(B._scen(ep["seed"] * 1000 + ep["i"], B.T_ACT + B.H, [ep["fault"]] if ep["fault"] else [],
                               [B._ev(sp, v)])).run()
    m = r.to_numpy()
    j = min(int(round(B.T_ACT * 3600 / B.EVERY)), len(m) - 1)
    w = m[max(0, j - 5):j + 1]
    snap = {n: float(w[:, c].mean()) for n, c, _ in B.SHOW}
    pH, trip = B._peak(r, m, B.T_ACT + B.H)
    return dict(id=ep["id"], fault=ep["fault"], sp=sp, value=v, snap=snap, pH=pH, tripH=trip)


def gen(out, seed0, nseeds, nper):
    items = [(s, i, nper) for s in range(seed0, seed0 + nseeds) for i in range(nper)]
    with ProcessPoolExecutor(int(os.environ.get("NPROC", "2"))) as ex:
        R = list(ex.map(_gen_one, items, chunksize=8))
    os.makedirs(out, exist_ok=True)
    json.dump(R, open(f"{out}/gen.json", "w"))
    print(f"gen n={len(R)} trips={sum(r['tripH'] for r in R)}")


class LearnedTwin:
    def __init__(self, model_file):
        self.members = pickle.load(open(model_file, "rb"))
        self.snap, self.cache, self.runs = None, {}, 0

    def set_state(self, snap):
        self.snap = snap

    def ensemble(self, sp, value, k=None):
        x = features(sp, value, self.snap)[None, :]
        p = np.array([m.predict(x)[0] for m in self.members[:(k or K)]])
        p = np.minimum(p, B.P_CAP)
        return float(p.mean()), float(p.std(ddof=1)) if len(p) > 1 else 0.0, p


def fit(train_dir, calib_dir, calib_json, out):
    from sklearn.ensemble import HistGradientBoostingRegressor
    T = json.load(open(f"{train_dir}/gen.json"))
    X = np.array([features(r["sp"], r["value"], r["snap"]) for r in T]); y = np.array([r["pH"] for r in T])
    rng = np.random.default_rng(2024)
    members = []
    for j in range(K):
        idx = rng.integers(0, len(T), len(T))   # bootstrap over episodes (one action per episode)
        members.append(HistGradientBoostingRegressor(random_state=j).fit(X[idx], y[idx]))
    os.makedirs(out, exist_ok=True)
    pickle.dump(members, open(f"{out}/learned_twin.pkl", "wb"))
    tw = LearnedTwin(f"{out}/learned_twin.pkl")
    Cg = json.load(open(f"{calib_dir}/gen.json")); C0 = json.load(open(calib_json))
    pairs = []
    # ground truth y = peak from the benchmark calibration run (same episodes and actions, 2H plant runs as in the
    # test); gen.json supplies only the measured state at the action time
    same = sum(abs(r["pH"] - c["pH"]) < 1e-6 for r, c in zip(Cg, C0["pairs"]))
    for r, c in zip(Cg, C0["pairs"]):
        assert r["id"] == c["id"] and r["sp"] == c["sp"] and abs(r["value"] - c["value"]) < 1e-9
        tw.set_state(r["snap"]); mu, sd, p = tw.ensemble(r["sp"], r["value"])
        pairs.append(dict(id=r["id"], fault=r["fault"], sp=r["sp"], value=r["value"], mu=mu, sd=sd, p0=float(p[0]),
                          pH=c["pH"], trip=c["trip"]))
    M = B.Margins(pairs, C0["alpha"])
    json.dump(dict(pairs=pairs, bands=C0["bands"], q=M.q, r_mean=M.r_mean, r_std=M.r_std, alpha=C0["alpha"], K=K,
                   S0=B.S0, n=len(pairs), n_train=len(T)), open(f"{out}/calib.json", "w"), default=float)
    res = np.array([p["pH"] - p["mu"] for p in pairs])
    print(f"fit train={len(T)} calib={len(pairs)} same_pH={same} q={M.q:.3f} q_rev={M.q_rev:.3f} "
          f"MAE={np.abs(res).mean():.1f} kPa r={M.r_mean:.1f}+-{M.r_std:.1f}")


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        gen(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    elif sys.argv[1] == "fit":
        fit(*sys.argv[2:6])
