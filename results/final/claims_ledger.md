# Claim-evidence ledger (review round 8, 2026-12-06)
Numbers: code/results/final/numbers.json (via make_tables.py); every number below is also a claim check in
code/scripts/checks/check_paper_numbers.py. PR = pre-registered (CLAUDE.md before the run); PH = post hoc; REV = defined
before it was run but added in a review round. Strength: shown / suggests / not tested.

| # | Where | Claim (short) | Evidence (key -> file) | PR/PH | Strength | Action |
|---|---|---|---|---|---|---|
| 1 | Abstract | LLM agents' wrong actions can shut the plant down or cut telemetry | tq/tm.S0.unsafe_exec_rate 35.4/33.0; em.S0 37.7 -> tep_test*/metrics.json, edge_test_mistral/metrics.json | PR | shown | keep |
| 2 | Abstract, Concl. | TEP unsafe executions 35.4/33.0 -> 3.6/5.5 | tq/tm.S0, S4 unsafe_exec_rate -> tep_test*/metrics.json | PR | shown | keep |
| 3 | Abstract, Concl., C3, Results h2 | REVISED round 9: thresholds from the plant model beat thresholds from sampled outcomes: sampled rules less safe or, when as safe, block far more | S1 8.2/10.0 (PR), S1-alpha 23.6/21.5 (REV, PLAN v8), S1-local 3.4/2.0 unsafe but FI 26.3/22.1, TS 40.4/39.5 (REV, PLAN v9 R1) -> tep_test*/s1alpha.json, s1local.json; McNemar *.S1a.mc.*, *.S1l.mc.* (S1-local vs S4 unsafe p 1 / 0.092; FI p<=2e-6) | PR + REV | shown | was "fewer than rules": now names sampled rules, with S3 parity next to it |
| 4 | C3, Results h2 | blocks far fewer safe actions than sampled rules | FI 0.7/1.2 vs 7.2/11.6 (S1), 8.1/11.8 (S1-alpha), 26.3/22.1 (S1-local); p<=0.002 | PR + REV | shown | keep |
| 5 | Abstract, Results h1 | agents' self-check caught none | SC.total 2646, *.SC.catch_rate -> */selfcheck.json | PH (plan v7) | shown | keep |
| 6 | Abstract, Results h4 | shrinking keeps task success but causes most remaining failures | tq/tm.S4.ts_drop 13.0/12.0; s4unsafe.revise 15/18, 10/11 -> metrics.json, summary.json | PR | shown | keep |
| 7 | Abstract, Results h5 | coverage dropped under unknown disturbance | tq/tm.cov.original_fault 70.1/68.8 (PR); r4.cov.all_fault 82.0/83.8 (PH) | PR | shown | keep |
| 8 | Abstract, Results h5 | coverage dropped under drift (HAI); fixed trajectory margin (S3-traj) over-covers at the cost of false blocks and attack sensitivity | hai.*.cov_s4_train 0.78/0.76/0.37; S3-traj planned 0.98/0.87/0.58, in-period 0.98/0.95/0.96, FB 0.25/0.05/0.46 vs S4 0.04/0.03/0.32, band left in attack 0.24 vs 0.43 (pressure) -> hai_s3t.json (S4 reproduces hai_results.json exactly) | PR + REV (PLAN v9 R2) | shown | pointwise S3 replaced by S3-traj (M2) |
| 9 | Abstract, Results h6, Concl. | learned state-synchronized twin failed | tlq/tlm.S4 26.6/36.5; cov 76.0/66.3 -> tep_learned*/metrics.json | REV (plan v3) | shown | keep |
| 10 | Abstract, C3, Results h9, Concl. | on network actions rules (nearly) as safe | em.S1 0.0 unsafe/0.0 FI; eq.S1 1.0, epq.S1 1.7 vs S4 0 -> edge_*/metrics.json, review8_rules.json | PR | shown | "nearly" (Qwen 1.0/1.7%) |
| 11 | Abstract, Intro, Concl. | state awareness remains open | TEP twin action-only (code: tep_bench.Twin), learned twin failed | -- | not tested | stated as open |
| 12 | C1 | conformal bound = standard normalized split CP, Bonferroni, Mondrian | method, cited | -- | n/a | wording "standard" |
| 13 | Results h3 | fixed margin about as safe, blocks more; margin type changes safe blocks, not safety (TEP) | tq.mc.S3.unsafe.p 0.25; FI 9 vs 2 (p .016), 6 vs 1 (p .062, uncorrected); 14B S3 = S4 | PR | suggests (small counts) | sentence added round 9 (M1) |
| 14 | Results h3 | twin without margin is not safe | tq/tm.S2 26.6/36.0 | PR | shown | keep |
| 15 | Results h7, Concl. | calibration chooses margin per testbed; not safer than well-chosen fixed margin | tep.q 1.04; hai q_lofo 11.3-38.2; edge.qg 1.9-85.7; sweep counts (Table III) | PR (sweep T1 plan v3) | shown | keep |
| 16 | Results h7 | under twin gain 0.8, uncalibrated fixed margins lose protection | tq.mm.0.8.n1.unsafe 177/500 -> tep_test/mismatch.json | PH (plan v5) | shown (gain error only) | "a gain error only" |
| 17 | Results h8 | Qwen actions passing rules = protocol rate limits, delivery >= 88.8%; a per-protocol p99 floor does not close the gap | eq/epq.r8.*; S1-proto 9/1000 test, 17/1000 fresh unsafe, FI 0.4/0.3% (Mistral 0/0) -> edge_*/s1proto.json; cause verified: test-half MQTT bursts above calibration p99 73.9 | PH diagnostic + REV (PLAN v9 R3) | shown | "a rule per protocol would close this gap" REMOVED (refuted) |
| 18 | Results h10 (was "Every constraint needs its own calibrated margin") | per-constraint, per-type margins cut false blocks on Edge | eqf/emf, efq/efm S4 FI 7.8/0.5, 6.2/0.5 | PH (+ fresh check) | shown on one testbed | WEAKENED: heading scoped to Edge-IIoTset, "(post hoc)" |
| 19 | Results h11 | reports cite the right constraint on TEP; usefulness untested | eq/em/tq/tm.fid | PR | shown (precision only) | keep |
| 20 | Results h11 | 16.1 s is run-time simulation cost; TEP decisions precomputable | tep.timing.*; code: decision = f(setpoint, value) | PR timing | shown | keep |
| 21 | Results h5, Table IV | near-limit acceptances too few to test target | r5.within50/100 | PH | shown | in Table IV only |
| 22 | Sec. III | A2 fails under disturbance/drift though 48.2% of calibration disturbed | tep.calib.pct_dist -> tep_calib/calib.json | PR data | shown | keep |

Removed claims (no supporting row needed any more / cut for space): Edge escalation split (m4), Edge floods sentence,
Edge S2>S0 Mistral explanation, off-task re-proposal sentence (now Table IV row), 14B sentence (Table IV rows),
leave-one-seed-out sentence (Table IV rows), "judged over H" sentence.

Round 9 (2026-12-06): rows 3, 4, 8, 13, 17 revised (PLAN v9 R1-R3). New row:

| 23 | Results h4 | deployment: S4 w/o revision where escalation is cheap, full S4 where operators are scarce | tq/tm.S4-noRR 0.6/0.5 unsafe, 38.0/53.0 esc; S4 3.6/5.5, 1.2/0.0 esc | PR | shown (trade-off) | added (minor 4) |
Removed: "rule range computed offline from the same plant model" (Scope; now shown: S2-S4 are such tables), clipping counts 193/74, conclusion sentence on calibration vs fixed margin (shortened), timing precompute sentence (shortened).
