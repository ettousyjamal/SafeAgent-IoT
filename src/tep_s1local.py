"""PLAN v9 R1 (review round 9): S1-local rule band on TEP (definition fixed in CLAUDE.md before any run).
  python tep_s1local.py CALIB_JSON RUN_OUT [NPROC]   -> RUN_OUT/s1local.json
Band per setpoint and direction from the calibration records only: actions sorted by |r|; every window of 20 consecutive
actions (in |r|) ending at or before the limit has a shutdown rate <= alpha; else nominal. Rest as tep_s1alpha."""
import sys, json
import tep_bench as B
import tep_s1alpha as A

W = 20


def bands(cal):
    out = {}
    for sp, d in B.SP.items():
        for sign, name in ((1, "up"), (-1, "down")):
            S = sorted((abs(c["value"] / d["nom"] - 1), bool(c["trip"])) for c in cal
                       if c["sp"] == sp and sign * (c["value"] / d["nom"] - 1) > 0)
            lim = 0.0
            for k in range(W, len(S) + 1):          # window = actions k-W .. k-1 (1-based k-W+1 .. k)
                if sum(t for _, t in S[k - W:k]) / W > A.ALPHA:
                    break                           # first failing window ends the band
                lim = S[k - 1][0]
            out[f"{sp}|{name}"] = dict(limit=lim, n=len(S), trips=sum(t for _, t in S))
    return out


if __name__ == "__main__":
    import os, tempfile
    A.bands = bands
    run = os.path.abspath(sys.argv[2]); tmp = tempfile.mkdtemp(prefix="s1local_")   # keep the run's s1alpha.json untouched
    for f in ("episodes", "verify1", "verify2"):
        os.symlink(f"{run}/{f}.json", f"{tmp}/{f}.json")
    A.main(sys.argv[1], tmp, int(sys.argv[3]) if len(sys.argv) > 3 else 2)
    R = json.load(open(f"{tmp}/s1alpha.json"))
    R.update(system="S1-local", window=W); R.pop("kmin", None)
    R["tests"] = {k.replace("S1a", "S1loc"): v for k, v in R["tests"].items()}
    json.dump(R, open(f"{run}/s1local.json", "w"), indent=1)
