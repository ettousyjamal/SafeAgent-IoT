#!/usr/bin/env python3
"""Fig. 2 (full width) and Fig. 3 (column) from figdata.json (written by make_tables.py). Runs on the VM (matplotlib).
Fig. 2: (a) unsafe actions executed, (b) safe actions blocked; horizontal bars, 4 systems, one block per testbed.
Fig. 3: HAI coverage per loop vs the 0.90 target.
Usage: python make_figure02.py figdata.json   -> figure02.pdf/png, figure03.pdf/png"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 8,
                     "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 8,
                     "legend.fontsize": 8, "axes.linewidth": 0.6})
F = json.load(open(sys.argv[1]))
SYS = [("S0", "Direct (no check)", "#c4c8cd"), ("S1", "Rule guardrail", "#f47230"),
       ("S3", "Twin + fixed 2$\\sigma$ margin", "#00b894"), ("S4", "SafeAgent-IoT (ours)", "#1b64be")]
settings = list(F["bars"])

# ------------------------------------------------------------------ Fig. 2: 2 x 4 small multiples, own y-scale each
TITLES = {"TEP\nQwen": "TEP, Qwen", "TEP\nMistral": "TEP, Mistral",
          "Edge-IIoTset\nQwen": "Edge-IIoTset, Qwen", "Edge-IIoTset\nMistral": "Edge-IIoTset, Mistral"}
ROWS = [("unsafe_exec_rate", "(a) Unsafe actions\nexecuted (%)"), ("false_intervention_rate", "(b) Safe actions\nblocked (%)")]
fig, axes = plt.subplots(2, 4, figsize=(7.16, 2.25))
fig.subplots_adjust(left=0.085, right=0.995, top=0.82, bottom=0.05, wspace=0.28, hspace=0.40)
for r, (metric, ylab) in enumerate(ROWS):
    for ci, st in enumerate(settings):
        ax = axes[r, ci]
        vals = [(100 * F["bars"][st][k][metric][0], 100 * F["bars"][st][k][metric][1], c, k) for k, _, c in SYS]
        top = max(m + sd for m, sd, _, _ in vals); top = max(top, 1.0) * 1.28
        for x, (m, sd, c, k) in enumerate(vals):
            ax.bar(x, m, 0.72, color=c, edgecolor="white", linewidth=0.8)
            if sd > 0:
                ax.errorbar(x, m, yerr=sd, fmt="none", ecolor="#555555", elinewidth=0.6, capsize=1.6)
            if m == 0:
                ax.plot([x - 0.36, x + 0.36], [0, 0], color=c, lw=2.2, solid_capstyle="butt")
            ax.text(x, m + sd + 0.03 * top, "0" if m == 0 else (f"{m:.1f}"), ha="center", va="bottom", fontsize=7,
                    fontweight="bold" if k == "S4" else "normal", color="black")
        ax.set_ylim(0, top); ax.set_xlim(-0.6, 3.6); ax.set_xticks([])
        ax.spines[["top", "right"]].set_visible(False); ax.spines["bottom"].set_color("#c2c2c2")
        ax.tick_params(axis="y", labelsize=6.5, length=2)
        ax.grid(True, axis="y", lw=0.4, color="#e7e7e7"); ax.set_axisbelow(True)
        if r == 0:
            ax.set_title(TITLES[st], fontsize=8, pad=4, fontweight="bold")
        if ci == 0:
            ax.set_ylabel(ylab, fontsize=7.5)
from matplotlib.patches import Patch
fig.legend([Patch(color=c) for _, _, c in SYS], [lab for _, lab, _ in SYS], loc="upper center", ncol=4, frameon=False,
           bbox_to_anchor=(0.54, 1.0), handlelength=1.4, columnspacing=1.8, fontsize=7.5)
fig.savefig("figure02.pdf"); fig.savefig("figure02.png", dpi=600)

# ------------------------------------------------------------------ Fig. 3
fig, ax = plt.subplots(figsize=(3.45, 1.95))
fig.subplots_adjust(left=0.155, right=0.99, top=0.80, bottom=0.13)
HB = [("S4 in-period", "SafeAgent-IoT,\nin-period calibration", "#1b64be"),
      ("S4 old", "SafeAgent-IoT,\nold calibration", "#84b9f3"),
      ("S3", "Fixed 2$\\sigma$\nmargin", "#00b894")]
loops = ["pressure", "level", "temperature"]; w = 0.26
for j, (k, lab, c) in enumerate(HB):
    for gi, lp in enumerate(loops):
        m, sd = F["hai_bars"][lp][k]
        x = gi + (j - 1) * w
        ax.bar(x, m, w, color=c, edgecolor="white", linewidth=0.8, label=lab if gi == 0 else None)
        ax.errorbar(x, m, yerr=sd, fmt="none", ecolor="#333333", elinewidth=0.6, capsize=1.5)
        ax.text(x, 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=6.5, rotation=90,
                color="white" if k == "S4 in-period" else "#0b0b0b", fontweight="bold")
ax.axhline(0.9, color="black", ls="--", lw=0.8)
ax.text(2.42, 0.915, "target 0.90", ha="right", va="bottom", fontsize=7)
ax.set_xticks(range(3)); ax.set_xticklabels(["Pressure loop", "Level loop", "Temperature loop"])
ax.set_ylim(0, 1.05); ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax.set_ylabel("coverage")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3, frameon=False, fontsize=7, handlelength=1.2,
          columnspacing=1.0)
fig.savefig("figure03.pdf"); fig.savefig("figure03.png", dpi=600)
print("ok")
