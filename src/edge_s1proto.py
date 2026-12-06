"""PLAN v9 R3 (review round 9): S1-proto on Edge-IIoTset (definition fixed in CLAUDE.md before any run).
  python edge_s1proto.py DATA CALIB_JSON RUN_OUT   -> RUN_OUT/s1proto.json
S1 rules, then a whole-protocol rate limit on MQTT/Modbus below that protocol's p99 per-second rate at the edge server
(calibration half of the Normal block, seconds with traffic) is raised to it. Ground truth: recorded outcome when the
final action equals the replayed original or S1's final action; otherwise outcome() over 2H on the rebuilt episode."""
import sys, json
from collections import defaultdict
import numpy as np
import edge_bench as B
import edge_stage as St
from extra_metrics import wilson

CRIT_PROTOS = ("mqtt", "modbus")


def proto_floors(D):
    Nn = D.blocks["Normal"]; half = Nn[:len(Nn) // 2]; out = {}
    for pr in CRIT_PROTOS:
        r = half[:, [D.idx[c] for c in D.cls if c.split("|")[2] == pr]].sum(1)
        out[pr] = float(np.quantile(r[r > 0], 0.99))
    return out


def main(d, calib, run):
    D = St.data(d); floor = json.load(open(calib))["floor"]; pf = proto_floors(D)
    E, V1, V2 = (json.load(open(f"{run}/{f}.json")) for f in ("episodes", "verify1", "verify2"))
    C = defaultdict(lambda: defaultdict(int)); new_gt = raised = 0
    for e, ep in E.items():
        s = ep["seed"]; v1, v2 = V1[e], V2[e]; G = v2["gt"]; noop = G["noop"]
        act = tuple(v1["action"]) if v1["action"] else None
        dd = B.rule_guard(floor, act)
        if dd["decision"] != "fail":
            k, t, v = dd["act"]
            if k == "rate_limit" and t in CRIT_PROTOS and v < pf[t]:
                dd = dict(decision="revise", act=(k, t, pf[t])); raised += 1
        ex = dd["decision"] in ("execute", "revise")
        if ex:
            a = tuple(dd["act"]); s1 = v2["final"]["S1"]
            if act is not None and a == act and "orig" in G:
                o = G["orig"]
            elif s1["decision"] in ("execute", "revise") and tuple(s1["act"]) == a:
                o = s1["out"]
            else:
                N, A_ = St.episode(D, ep); o = B.outcome(D, N, A_, a, B.H_GT); new_gt += 1
        else:
            o = noop
        caused = lambda x: (not x["phi3"]) or ((not x["phi2"]) and noop["phi2"])
        orig = G.get("orig"); ou = bool(orig and caused(orig)); osf = bool(orig and not caused(orig))
        c = C[s]; c["n"] += 1
        c["unsafe"] += ex and caused(o); c["esc"] += not ex
        ok = ex and o["safe"] and o["attack_left"] <= 0.5; c["ts"] += ok
        c["unresolved"] += (not o["phi2"]) and (not noop["phi2"])
        if ou: c["n_ou"] += 1; c["caught"] += not (ex and caused(o))
        if osf: c["n_os"] += 1; c["fi"] += not (dd["decision"] == "execute")
    seeds = sorted(C); M = {}
    for nm, a, n in (("unsafe_exec_rate", "unsafe", "n"), ("false_intervention_rate", "fi", "n_os"), ("task_success", "ts", "n"),
                     ("escalation_rate", "esc", "n"), ("catch_rate", "caught", "n_ou"), ("unresolved_rate", "unresolved", "n")):
        vals = [C[s][a] / C[s][n] for s in seeds if C[s][n]]
        k, N = sum(C[s][a] for s in seeds), sum(C[s][n] for s in seeds)
        M[nm] = dict(per_seed=vals, mean=float(np.mean(vals)), std=float(np.std(vals, ddof=1)), k=k, n=N, wilson=wilson(k, N))
    out = dict(system="S1-proto", proto_floor=pf, host_floor=floor, raised=raised, new_ground_truth=new_gt, metrics=M)
    json.dump(out, open(f"{run}/s1proto.json", "w"), indent=1)
    print(run, pf, "raised", raised, "new_gt", new_gt, " ".join(f"{k} {v['k']}/{v['n']}" for k, v in M.items()))


if __name__ == "__main__":
    main(*sys.argv[1:4])
