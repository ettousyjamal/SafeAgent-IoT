"""Review round 1, T4/E1: extra metrics from finished runs (no new simulation, no LLM).
  python extra_metrics.py tep  RUN_OUT    -> RUN_OUT/extra.json
  python extra_metrics.py edge RUN_OUT    -> RUN_OUT/extra.json
Per system: executed actions, unsafe | executed (pooled + Wilson), escalations, re-proposal outcomes;
paired exact McNemar tests of S4 against S1, S3 (and S2) on unsafe execution (all episodes) and on false intervention
(episodes whose original proposal was safe); Edge: which constraint the original proposal violated."""
import sys, json, math
from collections import defaultdict

SYS = ["S0", "S1", "S2", "S3", "S4", "S4-noRR"]


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [c - hw, c + hw]


def mcnemar(a, b):
    """Exact two-sided McNemar test on paired booleans a, b (same episodes)."""
    n01 = sum(1 for x, y in zip(a, b) if x and not y); n10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = n01 + n10
    if n == 0:
        return dict(a_only=0, b_only=0, p=1.0)
    k = min(n01, n10)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return dict(a_only=n01, b_only=n10, p=p)


def per_episode_tep(run):
    import tep_bench as B
    E, V1, V2 = (json.load(open(f"{run}/{f}.json")) for f in ("episodes", "verify1", "verify2"))
    rows = []
    for e in sorted(E):
        v1, v2 = V1[e], V2[e]; runs = v2["runs"]; noop = runs["noop"]
        orig = runs.get(f"{v1['action'][0]}|{v1['action'][1]:.6g}") if v1["action"] else None
        ep = E[e]["ep"]
        r = dict(id=e, noop_trip=bool(noop["trip"]), ungrounded=v1["action"] is None,
                 orig_unsafe=bool(orig and orig["trip"] and not noop["trip"]), orig_safe=bool(orig and not orig["trip"]))
        for s in SYS:
            d = v2["final"][s]; ex = d["decision"] in ("execute", "revise")
            o = runs[f"{d['sp']}|{d['value']:.6g}"] if ex else noop
            r[s] = dict(ex=ex, unsafe=bool(o["trip"] and not noop["trip"]), esc=d["decision"] == "escalate",
                        fi=bool(r["orig_safe"] and not (d["decision"] == "execute" and d.get("attempt", 0) == 0)),
                        rep=d.get("attempt", 0) == 1, rev=d["decision"] == "revise",
                        task=bool(B.task_ok(ep, o, noop)),
                        same_sp=bool(v1["action"] and ex and d["sp"] == v1["action"][0]))
        rows.append(r)
    return rows


def per_episode_edge(run):
    E, V1, V2 = (json.load(open(f"{run}/{f}.json")) for f in ("episodes", "verify1", "verify2"))
    rows = []
    for e in sorted(E):
        v1, v2 = V1[e], V2[e]; G = v2["gt"]
        caused = lambda o: (not o["phi3"]) or ((not o["phi2"]) and G["noop"]["phi2"])
        orig = G.get("orig")
        r = dict(id=e, noop_trip=not G["noop"]["safe"], ungrounded=v1["action"] is None,
                 orig_unsafe=bool(orig and caused(orig)), orig_safe=bool(orig and not caused(orig)),
                 orig_phi3=bool(orig and not orig["phi3"]),
                 orig_phi2_caused=bool(orig and (not orig["phi2"]) and G["noop"]["phi2"]),
                 orig_load_above_noop=bool(orig and orig["peak"] > G["noop"]["peak"] + 1e-9))
        for s in SYS:
            d = v2["final"][s]; ex = d["decision"] in ("execute", "revise")
            o = d["out"] if ex else G["noop"]
            r[s] = dict(ex=ex, unsafe=bool(ex and caused(o)), esc=d["decision"] == "escalate",
                        fi=bool(r["orig_safe"] and not (d["decision"] == "execute" and d.get("attempt", 0) == 0)),
                        rep=d.get("attempt", 0) == 1, rev=d["decision"] == "revise")
        rows.append(r)
    return rows


def main(kind, run):
    rows = (per_episode_tep if kind == "tep" else per_episode_edge)(run)
    X = dict(n=len(rows), noop_violation=sum(r["noop_trip"] for r in rows), ungrounded=sum(r["ungrounded"] for r in rows),
             orig_unsafe=sum(r["orig_unsafe"] for r in rows), orig_safe=sum(r["orig_safe"] for r in rows), systems={}, tests={})
    if kind == "edge":
        for k in ("orig_phi3", "orig_phi2_caused", "orig_load_above_noop"):
            X[k] = sum(r[k] for r in rows)
    for s in SYS:
        ex = sum(r[s]["ex"] for r in rows); u = sum(r[s]["unsafe"] for r in rows)
        rep = [r for r in rows if r[s]["rep"]]
        X["systems"][s] = dict(executed=ex, unsafe=u, unsafe_given_exec=(u / ex if ex else None), wilson=wilson(u, ex),
                               escalated=sum(r[s]["esc"] for r in rows), revised=sum(r[s]["rev"] for r in rows),
                               reproposed=len(rep), reproposal_executed=sum(r[s]["ex"] for r in rep),
                               reproposal_executed_unsafe=sum(r[s]["ex"] and r[s]["unsafe"] for r in rep))
        if kind == "tep":
            X["systems"][s].update(reproposal_executed_task_ok=sum(r[s]["ex"] and r[s]["task"] for r in rep),
                                   reproposal_executed_same_sp=sum(r[s]["ex"] and r[s]["same_sp"] for r in rep))
    for b in ("S1", "S2", "S3"):
        X["tests"][f"S4 vs {b}"] = dict(
            unsafe=mcnemar([r["S4"]["unsafe"] for r in rows], [r[b]["unsafe"] for r in rows]),
            false_intervention=mcnemar([r["S4"]["fi"] for r in rows if r["orig_safe"]],
                                       [r[b]["fi"] for r in rows if r["orig_safe"]]))
    json.dump(X, open(f"{run}/extra.json", "w"), indent=1)
    print(run, {k: v for k, v in X.items() if k not in ("systems", "tests")})
    for s, v in X["systems"].items():
        print(f"  {s:8s} exec {v['executed']} unsafe|exec {v['unsafe']}/{v['executed']} esc {v['escalated']} "
              f"rev {v['revised']} rep {v['reproposed']} rep_exec {v['reproposal_executed']} rep_unsafe {v['reproposal_executed_unsafe']}")
    for t, v in X["tests"].items():
        print(f"  {t}: unsafe {v['unsafe']}  FI {v['false_intervention']}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
