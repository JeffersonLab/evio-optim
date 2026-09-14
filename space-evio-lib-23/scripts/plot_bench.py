#!/usr/bin/env python3
"""Render the benchmark baseline matrix (and, later, PHASE3 progression)
from perf/history.csv.

Usage: uv run --with matplotlib --with pandas python plot_bench.py
           [--out plots/bench_baseline.png] [--label-filter baseline]

One panel per bench: MB/s bars grouped by workload, hot vs cold hatched,
thread count annotated. PHASE3 progression: pass --progression to plot
MB/s over time per bench/workload cell, one line each.
"""

import argparse
import os

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(SPACE, "plots", "bench_baseline.png"))
    ap.add_argument("--label-filter", default="")
    ap.add_argument("--progression", action="store_true")
    a = ap.parse_args()

    df = pd.read_csv(os.path.join(SPACE, "perf", "history.csv"))
    df = df[df.digest_ok.astype(str) != "false"]
    if a.label_filter:
        df = df[df.label.str.contains(a.label_filter)]

    benches = sorted(df.bench.unique())
    fig, axes = plt.subplots(len(benches), 1, figsize=(14, 4 * len(benches)), squeeze=False)

    for ax, bench in zip(axes[:, 0], benches):
        sub = df[df.bench == bench].copy()
        if a.progression:
            for key, grp in sub.groupby(["workload", "threads", "cache_state"]):
                ax.plot(pd.to_datetime(grp.date), grp.MBps, marker="o",
                        label="/".join(map(str, key)))
            ax.set_xlabel("date")
        else:
            sub["cell"] = (sub.workload + "\nt" + sub.threads.astype(str)
                           + " " + sub.cache_state)
            sub = sub.drop_duplicates("cell", keep="last")
            bars = ax.bar(sub.cell, sub.MBps,
                          color=["#356fa8" if c == "hot" else "#7fb2e5" if c == "cold"
                                 else "#aaaaaa" for c in sub.cache_state])
            for bar, (_, row) in zip(bars, sub.iterrows()):
                ax.annotate(f"{row.MBps:.0f}\n±{row.spread*100:.0f}%",
                            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                            ha="center", va="bottom", fontsize=7)
            ax.tick_params(axis="x", labelsize=7, rotation=45)
        ax.set_title(f"{bench} — logical MB/s (see perf/README.md for the metric definition)")
        ax.set_ylabel("MB/s")
        ax.grid(axis="y", alpha=0.3)
        if a.progression:
            ax.legend(fontsize=6)

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.tight_layout()
    fig.savefig(a.out, dpi=130)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
