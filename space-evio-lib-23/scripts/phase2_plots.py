#!/usr/bin/env python3
"""Render the PHASE2 report figures from perf/history.csv and
perf/ceilings.md into plots/.

Usage: uv run --with matplotlib --with pandas python phase2_plots.py

Figures:
  plots/bench_baseline.png     — full matrix (delegates to plot_bench.py logic)
  plots/ceiling_fractions.png  — each baseline cell as a fraction of its ceiling
  plots/write_scaling.png      — LZ4 write MB/s vs compression threads (EventWriter and WriterMT)
  plots/hot_cold.png           — read benches hot vs cold on the full workloads
"""

import os
import re

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLOTS = os.path.join(SPACE, "plots")
os.makedirs(PLOTS, exist_ok=True)

df = pd.read_csv(os.path.join(SPACE, "perf", "history.csv"))
base = df[(df.label == "baseline") & (df.digest_ok.astype(str) == "true")].copy()
# Write/copy cells: post-F30 rows supersede the pre-fix ones.
last_sha = base[base.bench.isin(["write", "copy"])].lib_git_sha.iloc[-1]
base = base[~base.bench.isin(["write", "copy"]) | (base.lib_git_sha == last_sha)]

CEILINGS = {"hot": 19089.0, "cold": 3025.0, "partial": 19089.0, "write": 3655.0}

# --- ceiling fractions -------------------------------------------------
reads = base[base.bench.isin(["read_raw", "read_parse"])].copy()
reads = reads[reads.threads == 1]
reads["ceiling"] = reads.cache_state.map(CEILINGS)
reads["fraction"] = reads.MBps / reads.ceiling
writes = base[(base.bench == "write") & (~base.notes.str.contains("buffer"))].copy()
writes["fraction"] = writes.MBps / CEILINGS["write"]
writes["cell"] = ("write " + writes.workload + " t" + writes.threads.astype(str)
                  + writes.notes.str.extract(r"codec=(\w+)", expand=False).radd(" "))
reads["cell"] = reads.bench + " " + reads.workload + " " + reads.cache_state

fig, ax = plt.subplots(figsize=(14, 7))
cells = pd.concat([reads[["cell", "fraction"]], writes[["cell", "fraction"]]])
cells = cells.drop_duplicates("cell", keep="last").sort_values("fraction")
ax.barh(cells.cell, cells.fraction, color="#356fa8")
ax.axvline(1.0, color="red", ls="--", lw=1, label="hardware ceiling")
ax.set_xlabel("fraction of the relevant ceiling (hot 19.1, cold 3.0, write 3.7 GB/s)")
ax.set_title("Baseline cells as fractions of their hardware ceilings")
ax.tick_params(axis="y", labelsize=7)
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "ceiling_fractions.png"), dpi=130)
plt.close(fig)

# --- LZ4 write scaling -------------------------------------------------
w = base[(base.bench == "write") & (base.notes.str.contains("codec=lz4"))].copy()
w["writer"] = w.notes.str.extract(r"writer=(\w+)", expand=False)
fig, ax = plt.subplots(figsize=(9, 5.5))
for (workload, writer), grp in w.groupby(["workload", "writer"]):
    grp = grp.sort_values("threads")
    ax.plot(grp.threads, grp.MBps, marker="o", label=f"{workload} {writer}")
ax.set_xlabel("compression threads")
ax.set_ylabel("logical MB/s (file target, through fdatasync)")
ax.set_title("LZ4 write scaling — EventWriter (ev) and WriterMT (mt)")
ax.grid(alpha=0.3)
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "write_scaling.png"), dpi=130)
plt.close(fig)

# --- hot vs cold on the full workloads --------------------------------
hc = base[(base.bench.isin(["read_raw", "read_parse", "read_compact"]))
          & (base.workload.str.contains("full")) & (base.threads == 1)].copy()
hc["cell"] = hc.bench + "\n" + hc.workload
fig, ax = plt.subplots(figsize=(13, 5.5))
states = ["hot", "partial", "cold"]
width = 0.27
labels = sorted(hc.cell.unique())
for i, st in enumerate(states):
    sub = hc[hc.cache_state == st].drop_duplicates("cell", keep="last").set_index("cell")
    vals = [sub.MBps.get(c, 0) for c in labels]
    ax.bar([x + (i - 1) * width for x in range(len(labels))], vals, width, label=st)
ax.set_xticks(range(len(labels)))
ax.set_xticklabels(labels, fontsize=7)
ax.set_ylabel("MB/s (read_compact: logical bytes spanned)")
ax.set_yscale("log")
ax.set_title("Full-workload reads: hot vs partial vs cold cache")
ax.grid(axis="y", alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "hot_cold.png"), dpi=130)
plt.close(fig)

print("wrote ceiling_fractions.png, write_scaling.png, hot_cold.png")
