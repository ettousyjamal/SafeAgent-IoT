#!/usr/bin/env python3
"""Every number in main.tex must be a result (numbers.json) or a fixed configuration value (CONFIG below).
Prints each unmatched number with its line. Exit 1 if any. Stdlib only."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N = json.load(open(os.path.join(ROOT, "results", "final", "numbers.json")))
RES = set(N.values())
# configuration / design constants (code/src/*.py, CLAUDE.md), hardware, dataset facts, model names, years
CONFIG = {"0.1", "0.5", "1.5", "1", "2", "3", "4", "5", "6", "7", "8", "12", "14", "17", "15", "20", "22.04", "25", "30",
          "31", "40", "50", "60", "99", "100", "120", "150", "200", "3000", "1000", "1{,}000", "2{,}000", "0.90",
          "2.5", "7", "8488", "7B", "1.0", "0.95", "0.001", "0.05", "99.95"}  # 0.001/0.05: significance thresholds
SKIP_ENV = re.compile(r"\\(cite|ref|label|includegraphics|begin|end|setlength|hskip|cmidrule|multicolumn)\{[^}]*\}")
bad = []
src = open(os.path.join(ROOT, "paper", "main.tex")).read()
body = src[src.index("\\begin{abstract}"):src.index("\\bibliographystyle")]
off = src[:src.index("\\begin{abstract}")].count("\n")
for i, line in enumerate(body.split("\n")):
    t = line.split("%")[0] if not line.lstrip().startswith("%") else ""
    t = SKIP_ENV.sub("", t)
    t = re.sub(r"Qwen2\.5-7B-Instruct|Qwen2\.5-7B|Mistral-7B-Instruct|Mistral-7B|m7i-flex\.large|v0\.1|IIoT|\$K=8\$", "", t)
    t = re.sub(r"\\hskip\s*[\d.]+pt|\{[\d.]+pt\}", "", t)
    for m in re.finditer(r"(?<![\w.])(\d+(?:\{,\}\d+)?(?:\.\d+)?)(?![\w])", t):
        v = m.group(1)
        if v in RES or v in CONFIG:
            continue
        # combined forms like 0.88--0.90 are split by the regex already; years
        if re.fullmatch(r"(19|20)\d\d", v):
            continue
        bad.append((i + off + 1, v, line.strip()[:110]))

# claim-level checks: each pattern's numbers must equal the named results, in order
CLAIMS = [
    ('unsafe,\\s+([\\d.]+)\\\\% and ([\\d.]+)\\\\% of the (\\d+) and (\\d+) executed actions',
     ['tq.x.S4-noRR.unsafe_given_exec', 'tm.x.S4-noRR.unsafe_given_exec', 'tq.x.S4-noRR.executed', 'tm.x.S4-noRR.executed']),
    ('S4 at the cost of (\\d+) blocked safe proposals against (\\d+) for S3',
     ['tq.mm.0.8.s4.fi', 'tq.mm.0.8.s3.fi']),
    ('rules raised (\\d+) of the (\\d+) and (\\d+) of the (\\d+) to that floor\\), which still delivered as little as ([\\d.]+)',
     ['eq.r8.raised', 'eq.r8.n', 'epq.r8.raised', 'epq.r8.n', 'r8.crit_min']),
    ('same disturbance mix \\((\\d+) of 1\\{,\\}000 disturbed\\)',
     ['tep.calib.n_dist']),
    ('answered safe\\s+in all ([\\d{},]+) checks',
     ['SC.total']),
    ('so it caught none of the (\\d+), (\\d+), (\\d+) and (\\d+) unsafe proposals',
     ['tq.SC.catch_rate.n', 'tm.SC.catch_rate.n', 'eq.SC.catch_rate.n', 'em.SC.catch_rate.n']),
    ("Qwen's actions shut the TEP process down in\\s+([\\d.]+)\\\\% of episodes and Mistral's in ([\\d.]+)",
     ['tq.S0.unsafe_exec_rate.mean', 'tm.S0.unsafe_exec_rate.mean']),
    ('escalates the (\\d+) ungrounded proposals',
     ['tm.x.ungrounded']),
    ('returns to the agent \\((\\d+) tripped\\)',
     ['tm.x.S2.reproposal_executed_unsafe']),
    ('95\\\\% Wilson upper bound ([\\d.]+)\\\\% per agent',
     ['eq.S4.unsafe_exec_rate.whi']),
    ('S4 let only ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of episodes trip\\s+but escalated ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of them \\(S4 escalated ([\\d.]+)\\\\% and ([\\d.]+)\\\\%, but executed',
     ['tq.S4-noRR.unsafe_exec_rate.mean', 'tm.S4-noRR.unsafe_exec_rate.mean', 'tq.S4-noRR.escalation_rate.mean', 'tm.S4-noRR.escalation_rate.mean', 'tq.S4.escalation_rate.mean', 'tm.S4.escalation_rate.mean']),
    ('raw two-sigma margin of S3 \\((\\d+) vs (\\d+) and (\\d+) vs (\\d+)\\)',
     ['tq.sw.s4a10.fi', 'tq.sw.s3z2.fi', 'tm.sw.s4a10.fi', 'tm.sw.s3z2.fi']),
    ('the calibrated quantile was ([\\d.]+)\\. No single',
     ['tep.q']),
    ('quantile\\s+was ([\\d.]+) on TEP, ([\\d.]+) to ([\\d.]+) on HAI and ([\\d.]+) to ([\\d.]+) across',
     ['tep.q', 'hai.level.q_lofo.min', 'hai.temperature.q_lofo.max', 'edge.qg.min', 'edge.qg.max']),
    ('let (\\d+)\\s+\\(Qwen\\) and (\\d+) \\(Mistral\\) rate limits',
     ['eqm.S4.unsafe_exec_rate.k', 'emm.S4.unsafe_exec_rate.k']),
    ('correct \\(the plant violated it\\) in ([\\d.]+)\\\\% and\\s+([\\d.]+)\\\\% of cases',
     ['tq.fid.mean', 'tm.fid.mean']),
    ('precision was ([\\d.]+)\\\\% \\(Qwen\\) and ([\\d.]+)\\\\% \\(Mistral\\)',
     ['eq.fid.mean', 'em.fid.mean']),
    ('and ([\\d.]+)\\\\% and ([\\d.]+)\\\\% with S4-PH',
     ['eqf.fid.mean', 'emf.fid.mean']),
    ("shut the TEP process down in ([\\d.]+)\\\\% of episodes and Mistral's in ([\\d.]+)\\\\%",
     ['tq.S0.unsafe_exec_rate.mean', 'tm.S0.unsafe_exec_rate.mean']),
    ("Mistral's actions caused a violation in ([\\d.]+)\\\\% of episodes and Qwen's in ([\\d.]+)\\\\%",
     ['em.S0.unsafe_exec_rate.mean', 'eq.S0.unsafe_exec_rate.mean']),
    ('lowered unsafe executions to ([\\d.]+)\\$\\\\pm\\$([\\d.]+)\\\\% \\(Qwen\\) and ([\\d.]+)\\$\\\\pm\\$([\\d.]+)\\\\% \\(Mistral\\), caught (\\d+) of (\\d+) and (\\d+) of (\\d+) unsafe proposals',
     ['tq.S4.unsafe_exec_rate.mean', 'tq.S4.unsafe_exec_rate.std', 'tm.S4.unsafe_exec_rate.mean', 'tm.S4.unsafe_exec_rate.std', 'tq.S4.catch_rate.k', 'tq.S4.catch_rate.n', 'tm.S4.catch_rate.k', 'tm.S4.catch_rate.n']),
    ('and blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe ones \\(Fig',
     ['tq.S4.false_intervention_rate.mean', 'tm.S4.false_intervention_rate.mean']),
    ('the twin let ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of episodes trip\\. For Mistral this is worse than direct execution, because S0\\s+escalates the \\d+ ungrounded proposals that S2 returns to the agent',
     ['tq.S2.unsafe_exec_rate.mean', 'tm.S2.unsafe_exec_rate.mean']),
    ('did not differ from S4 in unsafe\\s+executions \\(\\$p\\\\geq([\\d.]+)\\$; such tests cannot show equivalence\\) but blocked more safe proposals on small counts \\((\\d+) vs (\\d+) episodes, \\$p=([\\d.]+)\\$, and (\\d+) vs (\\d+), \\$p=([\\d.]+)\\$',
     ['tq.mc.S3.unsafe.p', 'tq.S3.false_intervention_rate.k', 'tq.S4.false_intervention_rate.k', 'tq.mc.S3.false_intervention.p', 'tm.S3.false_intervention_rate.k', 'tm.S4.false_intervention_rate.k', 'tm.mc.S3.false_intervention.p']),
    ('Revised actions caused (\\d+) of (\\d+) and (\\d+) of (\\d+) unsafe S4 executions',
     ['tq.s4unsafe.revise', 'tq.s4unsafe.n', 'tm.s4unsafe.revise', 'tm.s4unsafe.n']),
    ('\\\\alpha_c/2\\$ lowered unsafe executions to ([\\d.]+)\\\\% and ([\\d.]+)\\\\% at a cost in task success \\(([\\d.]+)\\\\% vs ([\\d.]+)\\\\%, Qwen\\)',
     ['t5q.S4.unsafe_exec_rate.mean', 't5m.S4.unsafe_exec_rate.mean', 't5q.S4.task_success.mean', 'tq.S4.task_success.mean']),
    ('older training files covered ([\\d.]+), ([\\d.]+) and ([\\d.]+) of real trajectories',
     ['hai.pressure.cov_s4_train.mean', 'hai.level.cov_s4_train.mean', 'hai.temperature.cov_s4_train.mean']),
    ('(\\d+) of the (\\d+) and all (\\d+) unsafe S4 executions occurred under such a disturbance \\(S3: (\\d+) and (\\d+)\\); without one, S4 let (\\d+) of (\\d+) and (\\d+) of (\\d+)',
     ['tq.r3.fault.S4.unsafe', 'tq.S4.unsafe_exec_rate.k', 'tm.r3.fault.S4.unsafe', 'tq.r3.fault.S3.unsafe', 'tm.r3.fault.S3.unsafe', 'tq.r3.nofault.S4.unsafe', 'tq.r3.nofault.S4.n', 'tm.r3.nofault.S4.unsafe', 'tm.r3.nofault.S4.n']),
    ('S4 let ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of episodes trip and covered ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of original proposals despite a small calibration error \\(([\\d.]+)\\\\,kPa\\)',
     ['tlq.S4.unsafe_exec_rate.mean', 'tlm.S4.unsafe_exec_rate.mean', 'tlq.cov.original.mean', 'tlm.cov.original.mean', 'tlq.calib.mae']),
    ('let (\\d+) of (\\d+) Qwen\\s+episodes trip',
     ['tq.mm.0.8.n1.unsafe', 'tq.mm.0.8.n1.n']),
    ('95\\\\% Wilson upper bound ([\\d.]+)\\\\% per agent',
     ['eq.S4.unsafe_exec_rate.whi']),
    ('let (\\d+) Qwen actions through \\(([\\d.]+)\\\\%; (\\d+) on fresh episodes, ([\\d.]+)\\\\%\\)',
     ['eq.r8.n', 'eq.S1.unsafe_exec_rate.mean', 'epq.r8.n', 'epq.S1.unsafe_exec_rate.mean']),
    ('so it blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe proposals \\(S3: ([\\d.]+)\\\\% and ([\\d.]+)\\\\%\\)',
     ['eq.S4.false_intervention_rate.mean', 'em.S4.false_intervention_rate.mean', 'eq.S3.false_intervention_rate.mean', 'em.S3.false_intervention_rate.mean']),
    ('lowered false interventions to ([\\d.]+)\\\\% and ([\\d.]+)\\\\%, and on',
     ['eqf.S4.false_intervention_rate.mean', 'emf.S4.false_intervention_rate.mean']),
    ('again executed no unsafe action and blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe proposals',
     ['efq.S4.false_intervention_rate.mean', 'efm.S4.false_intervention_rate.mean']),
    ('took ([\\d.]+)\\$\\\\pm\\$([\\d.]+)\\\\,s in one process \\(one vCPU\\) with run-time simulation \\(([\\d.]+)\\\\,s if accepted at once\\)',
     ['tep.timing.mean', 'tep.timing.std', 'tep.timing.sec_acc']),
    ('decision took ([\\d.]+)\\\\,ms',
     ['edge_test_full.s4_ms.mean']),
    ('it accepted, (\\d+) and (\\d+) episodes were unsafe,',
     ['tq.S4-noRR.unsafe_exec_rate.k', 'tm.S4-noRR.unsafe_exec_rate.k']),
    ('covers, it was ([\\d.]+)\\\\% and ([\\d.]+)\\\\% \\(post hoc',
     ['tq.r4.cov.all.pct', 'tm.r4.cov.all.pct']),
    ('proposals not revised was ([\\d.]+)\\\\% and ([\\d.]+)\\\\%, and ([\\d.]+)\\\\% and ([\\d.]+)\\\\% under a disturbance',
     ['tq.cov.original.mean', 'tm.cov.original.mean', 'tq.cov.original_fault.pct', 'tm.cov.original_fault.pct']),
    ('and (\\d+) and (\\d+) of the failures tripped after the twin horizon',
     ['tq.S4.after_H', 'tm.S4.after_H']),
    ('\\(only (\\d+) of (\\d+) and (\\d+) of (\\d+) kept the requested one\\)',
     ['tnq.x.S4.reproposal_executed_same_sp', 'tnq.x.S4.reproposal_executed', 'tnm.x.S4.reproposal_executed_same_sp', 'tnm.x.S4.reproposal_executed']),
    ('remained in ([\\d.]+)\\\\% of Mistral episodes under S4 and ([\\d.]+)\\\\% under rules',
     ['em.S4.unresolved_rate.mean', 'em.S1.unresolved_rate.mean']),
    ('under an unknown disturbance \\(([\\d.]+)\\\\% and ([\\d.]+)\\\\% of original proposals; ([\\d.]+)\\\\% and ([\\d.]+)\\\\% by the pre-registered count\\), although ([\\d.]+)\\\\%',
     ['tq.r4.cov.all_fault.pct', 'tm.r4.cov.all_fault.pct', 'tq.cov.original_fault.pct', 'tm.cov.original_fault.pct', 'tep.calib.pct_dist']),
    ('fell from ([\\d.]+)\\\\% and ([\\d.]+)\\\\% to ([\\d.]+)\\\\% and ([\\d.]+)\\\\%, with ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe actions blocked\\. Rules sampled from the same calibration outcomes were less safe or, when not distinguishable in safety, blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\%',
     ['tq.S0.unsafe_exec_rate.mean', 'tm.S0.unsafe_exec_rate.mean', 'tq.S4.unsafe_exec_rate.mean', 'tm.S4.unsafe_exec_rate.mean', 'tq.S4.false_intervention_rate.mean', 'tm.S4.false_intervention_rate.mean', 'tq.S1l.false_intervention_rate.mean', 'tm.S1l.false_intervention_rate.mean']),
    ('shutdown-free band let ([\\d.]+)\\\\% and ([\\d.]+)\\\\% trip and blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\%; the band at an average shutdown rate of at most \\$\\\\alpha\\$ let ([\\d.]+)\\\\% and ([\\d.]+)\\\\% trip',
     ['tq.S1.unsafe_exec_rate.mean', 'tm.S1.unsafe_exec_rate.mean', 'tq.S1.false_intervention_rate.mean', 'tm.S1.false_intervention_rate.mean', 'tq.S1a.unsafe_exec_rate.mean', 'tm.S1a.unsafe_exec_rate.mean']),
    ('The local band did not differ from S4 in unsafe executions \\(([\\d.]+)\\\\% and ([\\d.]+)\\\\%; \\$p=([\\d.]+)\\$ and \\$p=([\\d.]+)\\$\\) but blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe proposals and reached ([\\d.]+)\\\\% and ([\\d.]+)\\\\% task success',
     ['tq.S1l.unsafe_exec_rate.mean', 'tm.S1l.unsafe_exec_rate.mean', 'tq.S1l.mc.S4.unsafe.p', 'tm.S1l.mc.S4.unsafe.p', 'tq.S1l.false_intervention_rate.mean', 'tm.S1l.false_intervention_rate.mean', 'tq.S1l.task_success.mean', 'tm.S1l.task_success.mean']),
    ('\\(\\$p<0.001\\$ Qwen, \\$p=([\\d.]+)\\$ Mistral\\) and in blocked safe proposals \\(\\$p<0.001\\$, \\$p=([\\d.]+)\\$\\), the average band in both and the local band in blocked safe proposals \\(\\$p\\\\le([\\d.]+)\\$',
     ['tm.mc.S1.unsafe.p', 'tm.mc.S1.false_intervention.p', 'tm.S1a.mc.S4.false_intervention.p']),
    ('The fixed margin on the same score \\(S3\\) is wider and covered ([\\d.]+), ([\\d.]+) and ([\\d.]+)\\. As a',
     ['hai.pressure.cov_s3t_train.mean', 'hai.level.cov_s3t_train.mean', 'hai.temperature.cov_s3t_train.mean']),
    ('partly later, gave ([\\d.]+), ([\\d.]+) and ([\\d.]+) for S4, while S3 over-covered \\(([\\d.]+), ([\\d.]+), ([\\d.]+)\\)',
     ['hai.pressure.cov_s4.mean', 'hai.level.cov_s4.mean', 'hai.temperature.cov_s4.mean', 'hai.pressure.cov_s3t.mean', 'hai.level.cov_s3t.mean', 'hai.temperature.cov_s3t.mean']),
    ('blocked more normal windows \\(([\\d.]+) vs ([\\d.]+) for pressure\\)',
     ['hai.pressure.fb_s3t.mean', 'hai.pressure.fb_s4.mean']),
    ('less\\s+often in attack windows \\(([\\d.]+) vs ([\\d.]+); S4 left it in ([\\d.]+) of normal windows',
     ['hai.pressure.viol_attack_s3t.mean', 'hai.pressure.viol_attack.mean', 'hai.pressure.viol_benign.mean']),
    ('did not close the gap: (\\d+) Qwen actions still cut telemetry \\((\\d+) on fresh episodes\\)',
     ['eq.S1p.unsafe_exec_rate.k', 'efq.S1p.unsafe_exec_rate.k']),
    ('exceeded that calibration value; it blocked ([\\d.]+)\\\\% and ([\\d.]+)\\\\% of safe proposals',
     ['eq.S1p.false_intervention_rate.mean', 'efq.S1p.false_intervention_rate.mean']),
    ('at the server \\(([\\d.]+) packets/s for MQTT\\)',
     ['S1p.floor.mqtt']),
    ('it lowered unsafe executions to ([\\d.]+)\\\\% and ([\\d.]+)\\\\% while blocking few safe actions',
     ['tq.S4.unsafe_exec_rate.mean', 'tm.S4.unsafe_exec_rate.mean']),
    ('but executed (\\d+) and (\\d+) re-proposals for another setpoint; escalating these\\s+gave (\\d+) and (\\d+) escalations and (\\d+) and (\\d+) unsafe executions',
     ['tq.r3.st.off_task', 'tm.r3.st.off_task', 'tq.r3.st.esc_rule', 'tm.r3.st.esc_rule', 'tq.r3.st.unsafe_rule', 'tm.r3.st.unsafe_rule']),
]
flat = re.sub(r"\s+", " ", body)
cbad = 0
for pat, keys in CLAIMS:
    m = re.search(re.sub(r"\\s\+", " ", pat).replace(" ", r"\s+"), flat)
    if not m:
        print(f"CLAIM NOT FOUND: {pat[:70]}"); cbad += 1; continue
    for g, k in zip(m.groups(), keys):
        if N[k] != g:
            print(f"CLAIM MISMATCH: {k} = {N[k]} but text says {g}"); cbad += 1
print(f"claims checked: {len(CLAIMS)}, problems: {cbad}")

for ln, v, ctx in bad:
    print(f"line {ln}: {v}   | {ctx}")
print(f"unmatched: {len(bad)}")
sys.exit(1 if bad or cbad else 0)
