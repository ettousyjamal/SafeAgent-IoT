"""POST-HOC variant of the Edge experiment (EDGE_SCORE=mondrian: conformal margin on the Mondrian conformal, one quantile per alert type).
Runs in a separate OUT dir; reuses the round-1 answers and every round-2 answer whose prompt is unchanged.
  EDGE_SCORE=mondrian python edge_abs.py setup  SRC NEW     copy episodes/prompts_r1/answers_r1
  EDGE_SCORE=mondrian python edge_abs.py split  SRC NEW     after verify1: answers_r2 for unchanged prompts, rest -> prompts_r3.json
  EDGE_SCORE=mondrian python edge_abs.py merge  NEW         answers_r3 + reused -> answers_r2.json
"""
import sys, os, json, shutil
assert os.environ.get("EDGE_SCORE") in ("mondrian", "full")
cmd = sys.argv[1]
if cmd == "setup":
    src, new = sys.argv[2], sys.argv[3]; os.makedirs(new, exist_ok=True)
    for f in ("episodes.json", "prompts_r1.json", "answers_r1.json"): shutil.copy(f"{src}/{f}", f"{new}/{f}")
elif cmd == "split":
    srcs, new = sys.argv[2].split(","), sys.argv[3]          # SRC may be a comma list of earlier runs
    Pn = json.load(open(f"{new}/prompts_r2.json")); reuse = {}
    for src in srcs:
        Po, Ao = json.load(open(f"{src}/prompts_r2.json")), json.load(open(f"{src}/answers_r2.json"))
        reuse.update({k: Ao[k] for k, v in Pn.items() if k not in reuse and k in Po and Po[k] == v and k in Ao})
    rest = {k: v for k, v in Pn.items() if k not in reuse}
    json.dump(reuse, open(f"{new}/answers_r2_reused.json", "w")); json.dump(rest, open(f"{new}/prompts_r3.json", "w"))
    print(f"round 2: {len(Pn)} prompts, {len(reuse)} reused, {len(rest)} new")
elif cmd == "merge":
    new = sys.argv[2]; A = json.load(open(f"{new}/answers_r2_reused.json"))
    if os.path.exists(f"{new}/answers_r3.json"): A.update(json.load(open(f"{new}/answers_r3.json")))
    json.dump(A, open(f"{new}/answers_r2.json", "w")); print(f"answers_r2 {len(A)}")
