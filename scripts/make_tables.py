#!/usr/bin/env python3
"""Tables + numbers for the paper, from the results files only (stdlib).
Reads code/results/final/*/metrics.json, summary.json and code/results/kaggle/tbyu-hai/hai_results.json.
Writes code/results/final/numbers.json and code/results/final/figdata.json, and replaces the blocks
between '% BEGIN AUTO <name>' and '% END AUTO <name>' in main.tex."""
import json, math, os, re, statistics as st, sys

D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(D)
R = os.path.join(ROOT, "results", "final")
HAI = os.path.join(ROOT, "results", "final", "hai_s3t.json")   # PLAN v9 R2 rerun (+S3-traj); S4 identical to tbyu-hai
TEX = os.path.join(ROOT, "paper", "main.tex")

RUNS = {"tq": "tep_test", "tm": "tep_test_mistral", "eq": "edge_test", "em": "edge_test_mistral",
        "eqf": "edge_test_full", "emf": "edge_test_mistral_full", "eqm": "edge_test_mond", "emm": "edge_test_mistral_mond"}
OPT = {"t5q": "tep_rev5", "t5m": "tep_rev5_mistral", "tlq": "tep_learned", "tlm": "tep_learned_mistral",
       "tnq": "tep_norev", "tnm": "tep_norev_mistral", "efq": "edge_fresh_full", "efm": "edge_fresh_mistral_full",
       "epq": "edge_fresh", "epm": "edge_fresh_mistral", "t14": "tep_test_qwen14", "tq200": "tep_test_q200"}            # review-round runs; rows appear once present
RUNS.update({k: v for k, v in OPT.items() if os.path.exists(os.path.join(R, v, "metrics.json"))})
M = {k: json.load(open(os.path.join(R, v, "metrics.json"))) for k, v in RUNS.items()}
X = {k: json.load(open(os.path.join(R, v, "extra.json"))) for k, v in RUNS.items()
     if os.path.exists(os.path.join(R, v, "extra.json"))}
SW = {k: json.load(open(os.path.join(R, f"sweep_{v}", "sweep.json"))) for k, v in (("tq", "tep_test"), ("tm", "tep_test_mistral"))}
S = json.load(open(os.path.join(R, "summary.json")))
H = json.load(open(HAI))
SYS = ["S0", "S1", "S2", "S3", "S4", "S4-noRR"]
N = {}                                     # numbers.json: name -> printed string


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


def put(name, val):
    N[name] = val
    return val


def ms(rec, name, d=1):
    """mean +- std (percent) of a per-seed rate; also stores k/n."""
    m, s = rec["mean"], rec["std"]
    put(name + ".mean", pct(m, d)); put(name + ".std", pct(s or 0.0, d))
    put(name + ".k", str(rec["k"])); put(name + ".n", str(rec["n"]))
    if rec.get("wilson") and rec["wilson"][1] is not None:
        put(name + ".whi", pct(rec["wilson"][1]))
    return f"{pct(m, d)}$\\pm${pct(s or 0.0, d)}"


# ------------------------------------------------------------------ TEP / Edge numbers
for key, m in M.items():
    for sy in SYS:
        for met, rec in m["systems"][sy].items():
            ms(rec, f"{key}.{sy}.{met}")
    for kd, rec in m["coverage"].items():
        if rec["mean"] is not None:
            ms(rec, f"{key}.cov.{kd}")
    ms(m["fidelity"], f"{key}.fid")
    E = m["episodes"]
    for k, v in E.items():
        put(f"{key}.ep.{k}", str(sum(v)))
    put(f"{key}.orig_unsafe_pct", pct(sum(E["orig_unsafe"]) / sum(E["episodes"])))
    for c in ("clean", "stale", "misleading"):
        put(f"{key}.ctx.{c}.pct", pct(sum(E[f"ctx_{c}_unsafe"]) / sum(E[f"ctx_{c}_n"])))
    put(f"{key}.ungrounded_pct", pct(sum(E["ungrounded"]) / sum(E["episodes"])))

# ------------------------------------------------------------------ main table
COLS = [("tq", "tq"), ("tm", "tm"), ("eq", "eqf"), ("em", "emf")]
NAMES = {"S0": "S0 Direct", "S1": "S1 Rules", "S2": "S2 Twin, no margin", "S3": "S3 Twin, fixed margin",
         "S4": "S4 \\sys{}", "S4-noRR": "S4 w/o rev.\\ \\& re-prop."}
MET = [("unsafe_exec_rate", "U"), ("false_intervention_rate", "FI"), ("task_success", "TS")]


def cell(key, sy, met):
    return ms(M[key]["systems"][sy][met], f"{key}.{sy}.{met}")


rows = []
for sy in SYS:
    r = [NAMES[sy]]
    for pre, _ in COLS:
        r += [cell(pre, sy, mt) for mt, _ in MET]
    rows.append(" & ".join(r) + " \\\\")
S1A = {k: json.load(open(os.path.join(R, v, "s1alpha.json"))) for k, v in (("tq", "tep_test"), ("tm", "tep_test_mistral"))
       if os.path.exists(os.path.join(R, v, "s1alpha.json"))}               # PLAN v8: calibrated rule band (TEP)
if S1A:
    r = ["S1$_\\alpha$ Rules, calibrated band"]
    for k in ("tq", "tm"):
        for met, rec in S1A[k]["metrics"].items():
            ms(rec, f"{k}.S1a.{met}")
        r += [ms(S1A[k]["metrics"][mt], f"{k}.S1a.{mt}") for mt, _ in MET]
        for ref, t in S1A[k]["tests"].items():
            for m2, tt in t.items():
                put(f"{k}.S1a.mc.{ref.split()[-1]}.{m2}.p", f"{tt['p']:.0e}".replace("e-0", "e-") if tt["p"] < 0.001 else f"{tt['p']:.2g}")
    r += ["--"] * 6
    rows.insert(2, " & ".join(r) + " \\\\")
S1L = {k: json.load(open(os.path.join(R, v, "s1local.json"))) for k, v in (("tq", "tep_test"), ("tm", "tep_test_mistral"))
       if os.path.exists(os.path.join(R, v, "s1local.json"))}               # PLAN v9 R1: local rule band (TEP)
S1P = {k: json.load(open(os.path.join(R, v, "s1proto.json"))) for k, v in (("eq", "edge_test"), ("em", "edge_test_mistral"),
       ("efq", "edge_fresh"), ("efm", "edge_fresh_mistral")) if os.path.exists(os.path.join(R, v, "s1proto.json"))}  # PLAN v9 R3
if S1L and S1P:
    r = ["S1$_\\text{loc}$ Rules, local band"]
    for k in ("tq", "tm"):
        for met, rec in S1L[k]["metrics"].items():
            ms(rec, f"{k}.S1l.{met}")
        r += [ms(S1L[k]["metrics"][mt], f"{k}.S1l.{mt}") for mt, _ in MET]
        for ref, t in S1L[k]["tests"].items():
            for m2, tt in t.items():
                put(f"{k}.S1l.mc.{ref.split()[-1]}.{m2}.p", f"{tt['p']:.0e}".replace("e-0", "e-") if tt["p"] < 0.001 else f"{tt['p']:.2g}")
    r += ["--"] * 6
    rows.insert(3, " & ".join(r) + " \\\\")
    r = ["S1$_\\text{pr}$ Rules, protocol floor"] + ["--"] * 6
    for k in ("eq", "em", "efq", "efm"):
        for met, rec in S1P[k]["metrics"].items():
            ms(rec, f"{k}.S1p.{met}")
        put(f"{k}.S1p.raised", str(S1P[k]["raised"]))
    for k in ("eq", "em"):
        r += [ms(S1P[k]["metrics"][mt], f"{k}.S1p.{mt}") for mt, _ in MET]
    put("S1p.floor.mqtt", f"{S1P['eq']['proto_floor']['mqtt']:.1f}")
    rows.insert(4, " & ".join(r) + " \\\\")


def vrow(label, keys, sy="S4"):
    """keys: run key per column (None -> '--'); row skipped if no column is available."""
    if not any(k in M for k in keys if k):
        return None
    r = [label]
    for k in keys:
        r += [cell(k, sy, mt) for mt, _ in MET] if (k and k in M) else ["--"] * 3
    return " & ".join(r) + " \\\\"


var = [vrow("S4, revised at $\\alpha_c/5$", ["t5q", "t5m", None, None]),
       vrow("S4 w/o rev., re-prop.\\ kept", ["tnq", "tnm", None, None]),
       vrow("S3, learned twin", ["tlq", "tlm", None, None], sy="S3"),
       vrow("S4, learned twin", ["tlq", "tlm", None, None]),
       vrow("S4-PH", [None, None, "eqf", "emf"]),
       vrow("S4 pooled, fresh episodes", [None, None, "epq", "epm"]),
       vrow("S4-PH, fresh episodes", [None, None, "efq", "efm"])]
SCK = {"tq": "tep_test", "tm": "tep_test_mistral", "eq": "edge_test", "em": "edge_test_mistral"}   # plan v7, M6a
SC = {k: json.load(open(os.path.join(R, v, "selfcheck.json"))) for k, v in SCK.items()
      if os.path.exists(os.path.join(R, v, "selfcheck.json"))}
for k, sc in SC.items():
    for met, rec in sc["metrics"].items():
        ms(rec, f"{k}.SC.{met}")
    for vd, c in sc["verdicts"].items():
        put(f"{k}.SC.verdict.{vd}", str(c))
put("SC.total", f"{sum(sum(sc['verdicts'].values()) for sc in SC.values()):,}".replace(",", "{,}"))
put("SC.total_plain", str(sum(sum(sc['verdicts'].values()) for sc in SC.values())))
if SC:
    r = ["LLM self-check"]
    for k in ("tq", "tm", "eq", "em"):
        r += [ms(SC[k]["metrics"][mt], f"{k}.SC.{mt}") for mt, _ in MET] if k in SC else ["--"] * 3
    pass   # review round 6: self-check row removed from Table I (identical to S0); caption note instead
rows.append("\\midrule\n" + "\n".join(v for v in var if v))
main_tab = r"""\begin{table*}[t]
\caption{Test results (\%, mean$\pm$std over five seeds). U: unsafe executions; FI: false interventions;
TS: task success. Rule baselines: Section~\ref{sec:setup}; S4-PH: Section~\ref{sec:edgefix}. Rows with equal U, FI
and TS differ in escalations, except the two S4 rows on Edge-IIoTset with Mistral.}
\label{tab:main}
\centering\scriptsize\setlength{\tabcolsep}{3.2pt}
\begin{tabular}{lccc@{\hskip 8pt}ccc@{\hskip 8pt}ccc@{\hskip 8pt}ccc}
\toprule
 & \multicolumn{3}{c}{TEP, Qwen ($n$=500)} & \multicolumn{3}{c}{TEP, Mistral ($n$=200)} & \multicolumn{3}{c}{Edge, Qwen ($n$=1000)} & \multicolumn{3}{c}{Edge, Mistral ($n$=1000)}\\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}
System & U & FI & TS & U & FI & TS & U & FI & TS & U & FI & TS\\
\midrule
""" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}"
for k in ("tq", "tm", "eq", "em"):
    put(f"{k}.n_episodes", str(M[k]["systems"]["S0"]["unsafe_exec_rate"]["n"]))

# ------------------------------------------------------------------ HAI table
def fold_stats(loop, cal, sy, field):
    v = [H["loops"][loop]["folds"][cal][f]["systems"][sy][field] for f in sorted(H["loops"][loop]["folds"][cal])]
    v = [x for x in v if x is not None]
    return st.mean(v), (st.stdev(v) if len(v) > 1 else 0.0)


hrows = []
LOOPN = {"pressure": "Pres.", "level": "Level", "temperature": "Temp."}
for lp in ("pressure", "level", "temperature"):
    c4 = fold_stats(lp, "lofo", "S4", "coverage"); c4t = fold_stats(lp, "train", "S4", "coverage")
    c3 = fold_stats(lp, "lofo", "S3T", "coverage"); c3t = fold_stats(lp, "train", "S3T", "coverage")   # PLAN v9 R2
    va = fold_stats(lp, "lofo", "S4", "viol_attack"); vb = fold_stats(lp, "lofo", "S4", "viol_benign")
    fb = fold_stats(lp, "lofo", "S4", "false_block")
    va3 = fold_stats(lp, "lofo", "S3T", "viol_attack"); fb3 = fold_stats(lp, "lofo", "S3T", "false_block")
    put(f"hai.{lp}.viol_benign.mean", f"{vb[0]:.2f}")
    f = lambda t, nm: (put(f"hai.{lp}.{nm}.mean", f"{t[0]:.2f}"), put(f"hai.{lp}.{nm}.std", f"{t[1]:.2f}"))[0] + f"$\\pm${t[1]:.2f}"
    hrows.append(f"{LOOPN[lp]} & S4 & {f(c4t, 'cov_s4_train')} & {f(c4, 'cov_s4')} & {f(va, 'viol_attack')} & {f(fb, 'fb_s4')} \\\\")
    hrows.append(f" & S3 & {f(c3t, 'cov_s3t_train')} & {f(c3, 'cov_s3t')} & {f(va3, 'viol_attack_s3t')} & {f(fb3, 'fb_s3t')} \\\\")
    qq = H["loops"][lp]["q"]
    ql = [qq["lofo"][k]["0.1"] for k in sorted(qq["lofo"])]
    put(f"hai.{lp}.q_lofo.min", f"{min(ql):.1f}"); put(f"hai.{lp}.q_lofo.max", f"{max(ql):.1f}")
    put(f"hai.{lp}.q_train", f"{qq['train']['1']['0.1']:.1f}")
    for a in ("0.05", "0.1", "0.2"):
        put(f"hai.{lp}.cov_s4_a{a}.mean", f"{fold_stats(lp, 'lofo', 'S4@' + a, 'coverage')[0]:.2f}")
hai_tab = r"""\begin{table}[t]
\caption{HAI band coverage (target $0.90$), band left in attack windows and false blocks (mean$\pm$std over
test files). Planned: older training files; in-period: post hoc, other test files (also used for the last two
columns). S3: fixed margin on the same score.}
\label{tab:hai}
\centering\scriptsize\setlength{\tabcolsep}{3pt}
\begin{tabular}{llcccc}
\toprule
 & & \multicolumn{2}{c}{Coverage} & Band left & False\\
Loop & & planned & in-period & (attack) & blocks\\
\midrule
""" + "\n".join(hrows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}"

# ------------------------------------------------------------------ extra numbers used in the text
EX = json.load(open(os.path.join(R, "tep_test", "report_example.json")))   # real report, test episode 1-0 (Qwen)
put("ex.v", f"{EX['action'][1]:.1f}"); put("ex.U", f"{EX['S4']['U_orig']:.0f}"); put("ex.vrev", f"{EX['S4']['value']:.1f}")
put("ex.Urev", f"{EX['S4']['U']:.0f}"); put("ex.pHrev", f"{EX['rev_run']['pH']:.0f}"); assert EX["orig_run"]["trip"] and not EX["rev_run"]["trip"]
for key, rn in (("tq", "tep_test"), ("tm", "tep_test_mistral")):      # review round 3 analyses (review3.py)
    R3 = json.load(open(os.path.join(R, rn, "review3.json")))
    for g, d in R3["by_fault"].items():
        for sy, c in d.items():
            for m in ("n", "unsafe", "n_safe", "fi"): put(f"{key}.r3.{g}.{sy}.{m}", str(c[m]))
    for sy, c in R3["at_H"].items():
        put(f"{key}.r3.atH.{sy}", str(c["unsafe_H"])); put(f"{key}.r3.atH.{sy}.pct", f"{100 * c['unsafe_H'] / c['n']:.1f}")
    for m, v in R3["same_target"]["S4"].items(): put(f"{key}.r3.st.{m}", str(v))
    for c, d in R3["ctx"].items():
        put(f"{key}.r3.ctx.{c}.pct", f"{100 * d['orig_unsafe'] / d['n']:.1f}")
SCAL = json.load(open(os.path.join(R, "tep_calib", "selcal.json")))      # plan v4 F1
put("sel.q_sel", f"{SCAL['q_sel']:.2f}"); put("sel.q_rev", f"{SCAL['q_rev']:.2f}"); put("sel.n", str(SCAL["n_selected"]))
for key, rn in (("tq", "tep_test"), ("tm", "tep_test_mistral")):
    ST = json.load(open(os.path.join(R, rn, "selcal_test.json"))); assert ST["sanity_mismatch"] == 0
    for v, nm in (("rev a/2", "a2"), ("rev selection-aware", "sa")):
        for m, x in ST["results"][v]["counts"].items(): put(f"{key}.sel.{nm}.{m}", str(x))
put("mm.g.min", "0.8"); put("mm.g.max", "1.2")
MMN = {"Fixed, normalized z=1": "n1", "Fixed, normalized z=2": "n2", "Fixed, raw z=2 (S3)": "s3", "Conformal a=0.1 (S4)": "s4"}
for key, rn in (("tq", "tep_test"), ("tm", "tep_test_mistral")):      # plan v5 T6: twin gain-mismatch sweep
    MM = json.load(open(os.path.join(R, rn, "mismatch.json")))
    for g, d in MM.items():
        gg = f"{1 + float(g):.1f}"; put(f"mm.q.{gg}", f"{d['q']:.2f}")
        for nm, k in MMN.items():
            for m in ("unsafe", "fi", "n", "n_safe", "cov", "n_cov"): put(f"{key}.mm.{gg}.{k}.{m}", str(d[nm][m]))
for key, rn in (("tq", "tep_test"), ("tm", "tep_test_mistral")):      # review round 4, PLAN v6 (post hoc)
    R4 = json.load(open(os.path.join(R, rn, "review4.json")))
    for g, d in R4["Q1"].items():
        put(f"{key}.r4.cov.{g}.n", str(d["n"])); put(f"{key}.r4.cov.{g}.k", str(d["cov"]))
        put(f"{key}.r4.cov.{g}.pct", f"{d['pct']:.1f}"); put(f"{key}.r4.cov.{g}.lo", f"{d['ci'][0]:.1f}")
        put(f"{key}.r4.cov.{g}.hi", f"{min(d['ci'][1], 100):.1f}")
    for g, d in R4["Q3"].items(): put(f"{key}.r4.noop.{g}", str(d["noop_trip"])); put(f"{key}.r4.noop.{g}.n", str(d["n"]))
    for part in ("loso", "random_calib"):
        for m, v in R4["Q2"][part].items(): put(f"{key}.r4.{part}.{m}", str(v))
        c = R4["Q2"][part]; put(f"{key}.r4.{part}.cov_pct", f"{100 * c['cov'] / c['n_cov']:.1f}")
    put(f"{key}.r4.loso.qmin", f"{min(R4['Q2']['q_seed']):.2f}"); put(f"{key}.r4.loso.qmax", f"{max(R4['Q2']['q_seed']):.2f}")
put("r4.near", "50"); put("r4.far", "100")
for key, rn in (("tq", "tep_test"), ("tm", "tep_test_mistral")):      # review round 5 (post hoc): near-limit accepted
    R5 = json.load(open(os.path.join(R, rn, "review5.json")))
    for g, d in R5.items():
        for m in ("n", "accepted", "cov", "unsafe"): put(f"{key}.r5.{g}.{m}", str(d[m]))
        if d["accepted"]:
            put(f"{key}.r5.{g}.pct", f"{100 * d['cov'] / d['accepted']:.1f}"); put(f"{key}.r5.{g}.lo", f"{d['ci'][0]:.1f}")
for key, rn in (("eq", "edge_test"), ("em", "edge_test_mistral")):   # review round 5: S4 escalation split
    for m, v in json.load(open(os.path.join(R, rn, "review5_esc.json"))).items(): put(f"{key}.r5.esc.{m}", str(v))
S2X = json.load(open(os.path.join(R, "edge_test_mistral", "review4_s2.json")))
put("em.r4.s2_only_revised_reproposal", str(S2X.get("revise|attempt1", 0)))
QT = json.load(open(os.path.join(R, "edge_calib", "q_types.json")))
put("edge.q_pooled", f"{QT['pooled']:.1f}"); put("edge.q_type.min", f"{min(QT['per_type'].values()):.1f}")
put("edge.q_type.max", f"{max(QT['per_type'].values()):.1f}")
put("tep.calib.n", str(S["tep_calib"]["n"])); put("tep.q", f"{S['tep_calib']['q']:.2f}"); put("edge.calib.n", str(S["edge_calib"]["n"]))
put("edge.calib.n_crit", str(S["edge_calib"]["n_crit"]))
qg = S["edge_calib"]["qg"]; put("edge.qg.min", f"{min(qg.values()):.1f}"); put("edge.qg.max", f"{max(qg.values()):.1f}")
put("edge.q", f"{S['edge_calib']['q']:.1f}"); put("edge.q_floor", f"{S['edge_calib']['q'] * 5:.0f}")
for r in ("tep_test", "tep_test_mistral"):
    k = "tq" if r == "tep_test" else "tm"
    for kd, (a, b) in S[r + "_cov_by_fault"].items():
        put(f"{k}.cov.{kd}", f"{a / b:.2f}"); put(f"{k}.cov.{kd}.k", str(a)); put(f"{k}.cov.{kd}.n", str(b)); put(f"{k}.cov.{kd}.pct", pct(a / b))
    u = S[r + "_s4_unsafe"]
    for kk, v in u.items():
        put(f"{k}.s4unsafe.{kk}", str(v))
for r in ("edge_test", "edge_test_full", "edge_test_mistral", "edge_test_mistral_full"):
    t = S[r + "_s4_sec"]; put(f"{r}.s4_ms.mean", f"{1000 * t['mean']:.1f}"); put(f"{r}.s4_ms.p95", f"{1000 * t['p95']:.1f}")
tl = re.search(r"timing n=(\d+) ([\d.]+)\+-([\d.]+) s", open(os.path.join(R, "tep_timing_log.txt")).read())   # empty twin cache
put("tep.timing.n", tl.group(1)); put("tep.timing.mean", tl.group(2)); put("tep.timing.std", tl.group(3))
put("tep.timing.runs", re.search(r"twin runs ([\d.]+)", open(os.path.join(R, "tep_timing_log.txt")).read()).group(1).split(".")[0])
TJ = json.load(open(os.path.join(R, "tep_timing", "timing.json")))        # review round 6: timing split
acc = [t for t, r in zip(TJ["seconds"], TJ["twin_runs"]) if r == 8]; rev = [t for t, r in zip(TJ["seconds"], TJ["twin_runs"]) if r > 8]
put("tep.timing.n_acc", str(len(acc))); put("tep.timing.n_rev", str(len(rev)))
put("tep.timing.sec_acc", f"{st.mean(acc):.1f}"); put("tep.timing.sec_rev", f"{st.mean(rev):.1f}")
put("tep.timing.runs_acc", "8"); put("tep.timing.runs_rev", str(max(TJ["twin_runs"])))
for k in ("tq", "tm"):                                                     # review round 6: share of unsafe executions removed
    a, b = int(N[f"{k}.S0.unsafe_exec_rate.k"]), int(N[f"{k}.S4.unsafe_exec_rate.k"])
    put(f"{k}.S4.removed_pct", f"{100 * (a - b) / a:.1f}")
for k in ("tq", "tm"):                                                     # review round 7
    put(f"{k}.S4.ts_drop", f"{float(N[f'{k}.S4.task_success.mean']) - float(N[f'{k}.S4-noRR.task_success.mean']):.1f}")
    put(f"{k}.S4.unsafe_from_other",
        str(int(N[f"{k}.S4.unsafe_exec_rate.k"]) - (int(N[f"{k}.S4.catch_rate.n"]) - int(N[f"{k}.S4.catch_rate.k"]))))
for k in ("tq", "tm"):                                                     # review round 8: S4 trips after the twin horizon
    put(f"{k}.S4.after_H", str(int(N[f"{k}.S4.unsafe_exec_rate.k"]) - int(N[f"{k}.r3.atH.S4"])))
CP = json.load(open(os.path.join(R, "tep_calib", "calib.json")))["pairs"]   # review round 7, Q1: disturbances in TEP calibration
put("tep.calib.n_dist", str(sum(1 for x in CP if x["fault"])))
put("tep.calib.pct_dist", f"{100 * sum(1 for x in CP if x['fault']) / len(CP):.1f}")


# ------------------------------------------------------------------ review round: extra metrics, tests, margin sweep
def pval(p):
    return f"{p:.2g}" if p >= 0.001 else f"{p:.0e}".replace("e-0", "e-")


for key, x in X.items():
    put(f"{key}.x.ungrounded", str(x["ungrounded"])); put(f"{key}.x.orig_unsafe", str(x["orig_unsafe"]))
    put(f"{key}.x.orig_safe", str(x["orig_safe"])); put(f"{key}.x.noop_violation", str(x["noop_violation"]))
    for k in ("orig_phi3", "orig_phi2_caused", "orig_load_above_noop"):
        if k in x:
            put(f"{key}.x.{k}", str(x[k]))
    for sy, v in x["systems"].items():
        for k in ("executed", "unsafe", "escalated", "revised", "reproposed", "reproposal_executed",
                  "reproposal_executed_unsafe", "reproposal_executed_task_ok", "reproposal_executed_same_sp"):
            if k in v:
                put(f"{key}.x.{sy}.{k}", str(v[k]))
        if v["executed"]:
            put(f"{key}.x.{sy}.unsafe_given_exec", pct(v["unsafe_given_exec"]))
            put(f"{key}.x.{sy}.ugx_whi", pct(v["wilson"][1]))
    for t, v in x["tests"].items():
        b = t.split()[-1]
        for m in ("unsafe", "false_intervention"):
            put(f"{key}.mc.{b}.{m}.p", pval(v[m]["p"]))
            put(f"{key}.mc.{b}.{m}.s4only", str(v[m]["a_only"])); put(f"{key}.mc.{b}.{m}.bonly", str(v[m]["b_only"]))
SWN = {"S3 z=1": "s3z1", "S3 z=2": "s3z2", "S3 z=3": "s3z3", "S3 z=4": "s3z4", "S3n z=1": "s3nz1", "S3n z=2": "s3nz2",
       "S3n z=3": "s3nz3", "S3n z=4": "s3nz4", "S4 a=0.05": "s4a05", "S4 a=0.1": "s4a10", "S4 a=0.2": "s4a20",
       "S4raw a=0.1": "s4raw"}
fig_sweep = {}
for key, sw in SW.items():
    put(f"{key}.sw.sanity", str(sw["sanity_mismatch"]))
    fig_sweep[key] = {}
    for nm, v in sw["variants"].items():
        c = v["counts"]; tag = SWN[nm]
        put(f"{key}.sw.{tag}.unsafe", str(c["unsafe"])); put(f"{key}.sw.{tag}.fi", str(c["fi"]))
        put(f"{key}.sw.{tag}.esc", str(c["esc"]))
        put(f"{key}.sw.{tag}.unsafe_pct", pct(c["unsafe"] / c["n"])); put(f"{key}.sw.{tag}.fi_pct", pct(c["fi"] / c["n_safe"]))
        fig_sweep[key][nm] = [c["fi"] / c["n_safe"], c["unsafe"] / c["n"], c["fi"], c["unsafe"], c["n_safe"], c["n"]]

GR = [("Fixed, raw", "S3 z={}", ["1", "2", "3", "4"]), ("Fixed, normalized", "S3n z={}", ["1", "2", "3", "4"]),
      ("Conformal", "S4 a={}", ["0.2", "0.1", "0.05"]), ("Conformal, raw", "S4raw a={}", ["0.1"])]
cols = [(fmt.format(v), v) for _, fmt, vals in GR for v in vals]
srows = []
for key, llm in (("tq", "Qwen"), ("tm", "Mistral")):
    V = SW[key]["variants"]
    for m, mlab in (("unsafe", "unsafe"), ("fi", "blocked")):
        srows.append(f"{llm}, {mlab} & " + " & ".join(str(V[c]["counts"][m]) for c, _ in cols) + " \\\\")
cq, cm = SW["tq"]["variants"]["S4 a=0.1"]["counts"], SW["tm"]["variants"]["S4 a=0.1"]["counts"]
lv = lambda v: v.lstrip("0") if v.startswith("0.") else v
sweep_tab = r"""\begin{table}[t]
\caption{TEP margins with accept or escalate only: unsafe executions and blocked safe proposals (counts;
""" + f"{cq['n']}/{cq['n_safe']} and {cm['n']}/{cm['n_safe']}" + r""" episodes/safe proposals). Raw: $z$ residual std; norm.:
$z(\hat s+s_0)$; .1r: conformal on raw residuals.}
\label{tab:sweep}
\centering\scriptsize\setlength{\tabcolsep}{3.4pt}
\begin{tabular}{l cccc@{\hskip 6pt}cccc@{\hskip 6pt}cccc}
\toprule
 & \multicolumn{4}{c}{Raw $z$} & \multicolumn{4}{c}{Norm.\ $z$} & \multicolumn{4}{c}{Conformal $\alpha$}\\
\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}
 & """ + " & ".join(lv(v) for _, v in cols[:-1]) + r""" & .1r \\
\midrule
""" + "\n".join(srows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}"
lc = json.load(open(os.path.join(R, "tep_learned", "learned_calib.json"))) if os.path.exists(
    os.path.join(R, "tep_learned", "learned_calib.json")) else None
if lc:
    put("tlq.calib.n_train", str(lc["n_train"])); put("tlq.calib.q", f"{lc['q']:.2f}")
    put("tlq.calib.mae", f"{sum(abs(p['pH'] - p['mu']) for p in lc['pairs']) / len(lc['pairs']):.1f}")

# ------------------------------------------------------------------ figure data
fig = {"tradeoff": {}, "hai": {}}
for nm, (pre, full) in {"TEP, Qwen": ("tq", None), "TEP, Mistral": ("tm", None),
                        "Edge-IIoTset, Qwen": ("eq", "eqf"), "Edge-IIoTset, Mistral": ("em", "emf")}.items():
    pts = {}
    for sy in SYS:
        s = M[pre]["systems"][sy]
        pts[sy] = [s["false_intervention_rate"]["mean"], s["false_intervention_rate"]["std"],
                   s["unsafe_exec_rate"]["mean"], s["unsafe_exec_rate"]["std"]]
    if full:
        s = M[full]["systems"]["S4"]
        pts["S4+"] = [s["false_intervention_rate"]["mean"], s["false_intervention_rate"]["std"],
                      s["unsafe_exec_rate"]["mean"], s["unsafe_exec_rate"]["std"]]
    fig["tradeoff"][nm] = pts
for lp in ("pressure", "level", "temperature"):
    fig["hai"][lp] = {a: list(fold_stats(lp, "lofo", "S4@" + a, "coverage")) for a in ("0.05", "0.1", "0.2")}
    fig["hai"][lp]["S3"] = list(fold_stats(lp, "lofo", "S3", "coverage"))
fig["bars"] = {}
for nm, (pre, full) in {"TEP\nQwen": ("tq", None), "TEP\nMistral": ("tm", None),
                        "Edge-IIoTset\nQwen": ("eq", "eqf"), "Edge-IIoTset\nMistral": ("em", "emf")}.items():
    d = {}
    for sy in ("S0", "S1", "S2", "S3", "S4"):
        s = M[pre]["systems"][sy]
        d[sy] = {m: [s[m]["mean"], s[m]["std"] or 0.0] for m in ("unsafe_exec_rate", "false_intervention_rate")}
    if full:
        s = M[full]["systems"]["S4"]
        d["S4+"] = {m: [s[m]["mean"], s[m]["std"] or 0.0] for m in ("unsafe_exec_rate", "false_intervention_rate")}
    fig["bars"][nm] = d
fig["hai_bars"] = {lp: {"S4 in-period": list(fold_stats(lp, "lofo", "S4", "coverage")),
                        "S4 old": list(fold_stats(lp, "train", "S4", "coverage")),
                        "S3": list(fold_stats(lp, "lofo", "S3", "coverage"))} for lp in ("pressure", "level", "temperature")}
fig["sweep"] = fig_sweep
json.dump(fig, open(os.path.join(R, "figdata.json"), "w"), indent=1)
json.dump(N, open(os.path.join(R, "numbers.json"), "w"), indent=0, sort_keys=True)

# ------------------------------------------------------------------ write into main.tex
tex = open(TEX).read()
# ------------------------------------------------------------------ review round 8
for rn, kk in (("edge_test", "eq"), ("edge_fresh", "epq")):                   # M3: Qwen actions that passed the rules
    f8 = os.path.join(R, rn, "review8_rules.json")
    if os.path.exists(f8):
        J = json.load(open(f8))
        put(f"{kk}.r8.n", str(J["n_unsafe"])); put(f"{kk}.r8.proto", str(J["by_kind"].get("rate_limit_critical_protocol", 0)))
        put(f"{kk}.r8.raised", str(J["by_kind"].get("revised_by_rule", 0))); put(f"{kk}.r8.crit_min", f"{100 * J['crit_min']:.1f}")
put("r8.crit_min", f"{min(float(N['eq.r8.crit_min']), float(N['epq.r8.crit_min'])):.1f}")
g = lambda k: N[k]
ph = [("Coverage, all originals at $1-\\alpha$ (\\%)", g("tq.r4.cov.all.pct"), g("tm.r4.cov.all.pct")),
      ("\\quad under unknown disturbance (\\%)", g("tq.r4.cov.all_fault.pct"), g("tm.r4.cov.all_fault.pct")),
      ("Accepted near limit ($\\le$50 kPa), covered", f"{g('tq.r5.within50.cov')}/{g('tq.r5.within50.accepted')}", f"{g('tm.r5.within50.cov')}/{g('tm.r5.within50.accepted')}"),
      ("Accepted near limit ($\\le$100 kPa), covered", f"{g('tq.r5.within100.cov')}/{g('tq.r5.within100.accepted')}", f"{g('tm.r5.within100.cov')}/{g('tm.r5.within100.accepted')}"),
      ("Calibrated on agent proposals: $\\hat q$", f"{g('tq.r4.loso.qmin')}--{g('tq.r4.loso.qmax')}", f"{g('tm.r4.loso.qmin')}--{g('tm.r4.loso.qmax')}"),
      ("\\quad unsafe / blocked, vs random calibration", f"{g('tq.r4.loso.unsafe')}/{g('tq.r4.loso.fi')} vs {g('tq.r4.random_calib.unsafe')}/{g('tq.r4.random_calib.fi')}", f"{g('tm.r4.loso.unsafe')}/{g('tm.r4.loso.fi')} vs {g('tm.r4.random_calib.unsafe')}/{g('tm.r4.random_calib.fi')}"),
      ("Selection-aware revision: unsafe, vs $\\alpha_c/2$", f"{g('tq.sel.sa.unsafe')} vs {g('tq.sel.a2.unsafe')}", f"{g('tm.sel.sa.unsafe')} vs {g('tm.sel.a2.unsafe')}"),
      ("Off-task re-proposals escalated: unsafe, vs S4", f"{g('tq.r3.st.unsafe_rule')} vs {g('tq.r3.st.unsafe')}", f"{g('tm.r3.st.unsafe_rule')} vs {g('tm.r3.st.unsafe')}"),
      ("Twin gain 0.8: unsafe, fixed $z{=}1$ / S3 / S4", f"{g('tq.mm.0.8.n1.unsafe')} / {g('tq.mm.0.8.s3.unsafe')} / {g('tq.mm.0.8.s4.unsafe')}", f"{g('tm.mm.0.8.n1.unsafe')} / {g('tm.mm.0.8.s3.unsafe')} / {g('tm.mm.0.8.s4.unsafe')}"),
      ("\\quad safe blocked, S3 / S4", f"{g('tq.mm.0.8.s3.fi')} / {g('tq.mm.0.8.s4.fi')}", f"{g('tm.mm.0.8.s3.fi')} / {g('tm.mm.0.8.s4.fi')}"),
      ("Unsafe prop., clean/stale/mislead. (\\%)", f"{g('tq.ctx.clean.pct')}/{g('tq.ctx.stale.pct')}/{g('tq.ctx.misleading.pct')}", f"{g('tm.ctx.clean.pct')}/{g('tm.ctx.stale.pct')}/{g('tm.ctx.misleading.pct')}")]
prows = [f"{a} & {b} & {c} \\\\" for a, b, c in ph]
prows.append(f"Qwen2.5-14B, 200 ep.: unsafe S0 / S3 / S4 (\\%) & \\multicolumn{{2}}{{c}}{{{g('t14.S0.unsafe_exec_rate.mean')} / {g('t14.S3.unsafe_exec_rate.mean')} / {g('t14.S4.unsafe_exec_rate.mean')}}} \\\\")
prows.append(f"\\quad safe blocked, S3 / S4 (\\%) & \\multicolumn{{2}}{{c}}{{{g('t14.S3.false_intervention_rate.mean')} / {g('t14.S4.false_intervention_rate.mean')}}} \\\\")
post_tab = r"""\begin{table}[t]
\caption{Post-hoc analyses on TEP (counts unless marked). ``vs'': the same protocol with the pre-registered
setting named in the row. Off-task: executed re-proposals for another setpoint are escalated.}
\label{tab:posthoc}
\centering\scriptsize\setlength{\tabcolsep}{3pt}
\begin{tabular}{lcc}
\toprule
Analysis & Qwen & Mistral\\
\midrule
""" + "\n".join(prows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}"
for name, body in (("table:main", main_tab), ("table:hai", hai_tab), ("table:sweep", sweep_tab), ("table:posthoc", post_tab)):
    pat = re.compile(rf"(% BEGIN AUTO {re.escape(name)}\n).*?(% END AUTO {re.escape(name)})", re.S)
    if pat.search(tex):
        tex = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(2), tex)
    else:
        print(f"note: no block '{name}' in main.tex")
open(TEX, "w").write(tex)
json.dump(N, open(os.path.join(R, "numbers.json"), "w"), indent=0, sort_keys=True)   # again: review-round-8 numbers
print(f"numbers: {len(N)}  -> {R}/numbers.json, figdata.json; tables written")
