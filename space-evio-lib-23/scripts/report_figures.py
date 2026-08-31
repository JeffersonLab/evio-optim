#!/usr/bin/env python3
"""Human-readable report figures.

Renders three figures into plots/ with plain-language labels and the
numbers printed on the chart (no legend-hunting, no internal cell
names):

  optimization_gains.png — before/after dumbbells for the headline
      cells, paired-measurement numbers.
  optimization_waterfall.png — the headline path step by step
      (baseline -> v1 -> v5), hot and cold.
  baseline_overview.png — what the library could do before the loop,
      one bar per readable scenario, ceiling lines drawn in.

Usage: uv run --with matplotlib python report_figures.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLOTS = os.path.join(SPACE, "plots")
os.makedirs(PLOTS, exist_ok=True)

plt.rcParams.update({"font.size": 13, "axes.titlesize": 16, "axes.labelsize": 13})

BLUE, ORANGE, GREY = "#2a6fbb", "#e8781f", "#9aa0a6"

# Paired-measurement numbers (control vs experiment, same hour) from
# notes/PHASE3_EXPERIMENTS.md — the accepted-science values.
GAINS = [
    # label, before MB/s, after MB/s
    ("Parse LZ4 file (15.5 GB SRO), cold disk",        755, 1369),
    ("Parse LZ4 file (15.5 GB SRO), cached",          1046, 1456),
    ("Parse uncompressed file (15.5 GB), cached",     1132, 1404),
    ("Parse LZ4 quick set (small events), cached",     997, 1153),
    ("Raw event reading, uncompressed 15.5 GB, cached", 9523, 14042),
    ("Read+rewrite pipeline (copy), 15.5 GB",          483,  672),
]

fig, ax = plt.subplots(figsize=(13, 6.5))
ypos = range(len(GAINS))[::-1]
for y, (label, before, after) in zip(ypos, GAINS):
    ax.plot([before, after], [y, y], color=GREY, lw=3, zorder=1)
    ax.scatter([before], [y], s=130, color=GREY, zorder=2, label="before" if y == ypos[0] else "")
    ax.scatter([after], [y], s=130, color=BLUE, zorder=2, label="after" if y == ypos[0] else "")
    pct = (after - before) / before * 100
    ax.annotate(f"+{pct:.0f}%", (after, y), textcoords="offset points",
                xytext=(12, -4), fontsize=14, fontweight="bold", color=BLUE)
    ax.annotate(f"{before:,.0f}", (before, y), textcoords="offset points",
                xytext=(-8, 10), fontsize=10, color=GREY, ha="right")
    ax.annotate(f"{after:,.0f}", (after, y), textcoords="offset points",
                xytext=(10, 10), fontsize=10, color=BLUE)
ax.set_yticks(list(ypos))
ax.set_yticklabels([g[0] for g in GAINS])
hi = max(a for _, _, a in GAINS)
ax.set_xlim(0, hi * 1.15)
ax.set_xlabel("throughput, MB/s")
ax.set_title("evio C++ library: measured optimization gains (paired runs)")
ax.legend(loc="lower right", fontsize=12)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "optimization_gains.png"), dpi=140)
plt.close(fig)

# --- waterfall: the headline path, step by step -----------------------
STEPS_HOT = [("baseline", 970), ("+ v1\nsingle-copy parse", 1087), ("+ v5\ndecode-ahead", 1461)]
STEPS_COLD = [("baseline", 705), ("+ v1\nsingle-copy parse", 755), ("+ v5\ndecode-ahead", 1369)]

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
for ax, steps, title in ((axes[0], STEPS_HOT, "file cached in RAM"),
                         (axes[1], STEPS_COLD, "cold read from disk")):
    xs = range(len(steps))
    vals = [v for _, v in steps]
    bars = ax.bar(xs, vals, color=[GREY, BLUE, ORANGE], width=0.55)
    for x, v in zip(xs, vals):
        ax.annotate(f"{v:,}", (x, v), ha="center", va="bottom", fontsize=13, fontweight="bold")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([s for s, _ in steps], fontsize=12)
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.3)
axes[0].set_ylabel("MB/s")
total_hot = (STEPS_HOT[-1][1] / STEPS_HOT[0][1] - 1) * 100
total_cold = (STEPS_COLD[-1][1] / STEPS_COLD[0][1] - 1) * 100
fig.suptitle(f"Headline path: full parse of the LZ4-compressed 15.5 GB SRO file "
             f"(+{total_hot:.0f}% cached, +{total_cold:.0f}% cold)", fontsize=15)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "optimization_waterfall.png"), dpi=140)
plt.close(fig)

# --- baseline overview: what the library did before the loop ----------
BASE = [
    ("Raw event reading, cached",        7277, 19089, "of RAM bandwidth ceiling"),
    ("Raw event reading, cold disk",     1542,  3025, "of disk ceiling"),
    ("Full parse to object tree, cached",1187, 19089, "of RAM bandwidth ceiling"),
    ("Full parse, LZ4-compressed, cached", 970, 19089, "of RAM bandwidth ceiling"),
    ("Write uncompressed to disk",       3426,  3655, "of disk write ceiling"),
    ("Write LZ4, 1 thread",               605,  3655, "of disk write ceiling"),
    ("Write LZ4, 4 threads",             1958,  3655, "of disk write ceiling"),
]
fig, ax = plt.subplots(figsize=(13, 6))
ypos = range(len(BASE))[::-1]
for y, (label, val, ceil, note) in zip(ypos, BASE):
    ax.barh(y, val, color=BLUE, height=0.55)
    frac = val / ceil * 100
    ax.annotate(f"{val:,} MB/s  ({frac:.0f}% {note})", (val, y),
                textcoords="offset points", xytext=(8, -5), fontsize=12)
ax.set_yticks(list(ypos))
ax.set_yticklabels([b[0] for b in BASE])
ax.set_xlim(0, 21000)
ax.set_xlabel("throughput, MB/s — 15.5 GB SRO workload, single thread unless noted")
ax.set_title("Where the library started: PHASE2 baseline vs hardware ceilings")
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "baseline_overview.png"), dpi=140)
plt.close(fig)

# --- end-to-end: the real files, before the program vs now ------------
E2E = [
    ("Full parse, real SRO file 15.5 GB, cold disk",          629, 1358),
    ("Full parse, same file LZ4-compressed, cold disk",       674, 1343),
    ("Full parse, LZ4, file partly cached",                   580, 1364),
    ("Full parse, small-event file 4 GB LZ4, cold disk",      619, 1224),
    ("Raw event streaming, LZ4, cold disk",                  1385, 1533),
    ("Raw event streaming, uncompressed, cold disk",         1476, 1427),
]
fig, ax = plt.subplots(figsize=(13, 6.5))
ypos = range(len(E2E))[::-1]
for y, (label, before, after) in zip(ypos, E2E):
    ax.plot([before, after], [y, y], color=GREY, lw=3, zorder=1)
    ax.scatter([before], [y], s=130, color=GREY, zorder=2, label="before optimizations" if y == ypos[0] else "")
    ax.scatter([after], [y], s=130, color=ORANGE, zorder=2, label="now" if y == ypos[0] else "")
    pct = (after - before) / before * 100
    ax.annotate(f"{pct:+.0f}%", (max(before, after), y), textcoords="offset points",
                xytext=(12, -4), fontsize=14, fontweight="bold",
                color=ORANGE if pct > 5 else GREY)
    ax.annotate(f"{before:,}", (before, y), textcoords="offset points",
                xytext=(-8, 10), fontsize=10, color=GREY, ha="right")
    ax.annotate(f"{after:,}", (after, y), textcoords="offset points",
                xytext=(10, 10), fontsize=10, color=ORANGE)
ax.set_yticks(list(ypos))
ax.set_yticklabels([e[0] for e in E2E])
ax.set_xlim(0, 1900)
ax.set_xlabel("throughput, MB/s — one library call sequence, single thread, paired same-session runs")
ax.set_title("Real data files, end to end: parsing a cold file is now as fast as reading it")
ax.legend(loc="lower right", fontsize=12)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "end_to_end.png"), dpi=140)
plt.close(fig)

print("wrote optimization_gains.png, optimization_waterfall.png, baseline_overview.png, end_to_end.png")

# --- PHASE4: the maximum-capacity targets, before vs after ------------
# Quiet-night fair rerun 2026-08-31 (labels p4night-x / p4night-ctl,
# same-hour ceilings; the scan row's "before" is the PHASE3 code from
# its own paired screen — that fix has no disable knob).
P4 = [
    # label, PHASE3 machinery MB/s, PHASE4 tip MB/s
    ("Cold read, 15.5 GB SRO file (T1)",                 1506,  4274),
    ("Cold read, same file LZ4-compressed (T2)",         1587,  4281),
    ("Cold read, owned-copy API (unchanged callers)",    1519,  4221),
    ("In-memory view streaming (T3)",                    1831, 12891),
    ("Full parse, 1 worker to 4 workers (T4)",           1563,  5850),
    ("Scan all events, decode every 10th",                106,  2057),
]
CEILINGS_P4 = [("kernel cold read", 3068), ("memcpy", 12427)]

fig, ax = plt.subplots(figsize=(13, 6.5))
ypos = range(len(P4))[::-1]
for y, (label, before, after) in zip(ypos, P4):
    ax.plot([before, after], [y, y], color=GREY, lw=3, zorder=1)
    ax.scatter([before], [y], s=130, color=GREY, zorder=2,
               label="PHASE3 machinery" if y == ypos[0] else "")
    ax.scatter([after], [y], s=130, color=ORANGE, zorder=2,
               label="PHASE4" if y == ypos[0] else "")
    ratio = after / before
    ax.annotate(f"x{ratio:.1f}", (after, y), textcoords="offset points",
                xytext=(12, -4), fontsize=14, fontweight="bold", color=ORANGE)
    ax.annotate(f"{before:,}", (before, y), textcoords="offset points",
                xytext=(-8, 10), fontsize=10, color=GREY, ha="right")
    ax.annotate(f"{after:,}", (after, y), textcoords="offset points",
                xytext=(10, 10), fontsize=10, color=ORANGE)
ax.set_ylim(-0.85, len(P4) - 0.5)
for name, val in CEILINGS_P4:
    ax.axvline(val, color=BLUE, ls="--", lw=1.2, alpha=0.6)
    ax.annotate(f" {name}", (val, -0.78), fontsize=10, color=BLUE,
                ha="left", va="bottom")
ax.set_yticks(list(ypos))
ax.set_yticklabels([p[0] for p in P4])
ax.set_xlim(0, 14400)
ax.set_xlabel("throughput, MB/s — paired same-hour runs, real 15.5 GB SRO data")
ax.set_title("PHASE4: reading at device speed with zero API breaks")
ax.legend(loc="upper right", fontsize=12)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "phase4_targets.png"), dpi=140)
plt.close(fig)

print("wrote phase4_targets.png")
