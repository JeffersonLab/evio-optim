"""Phase-II progression: full-file throughput after each accepted experiment.

Reads perf/history.csv, keeps the designated full-file milestone runs (the
baseline + one confirmation run per accepted experiment), and draws the
waterfall of input MB/s with the SSD read ceiling for scale.

Run after each accepted experiment: uv run python analysis/plot_progression.py
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HISTORY = "/work/space/perf/history.csv"
OUT = "/work/space/plots/perf/phase2_progression.png"
SSD_READ_MB_S = 4400.0  # dd O_DIRECT 4 MiB blocks, ledger "SSD ceiling"

# label in history.csv -> short display name (chronological)
MILESTONES = [
    ("p2-coincfilter-full00000", "phase-1\nbaseline"),
    ("v1-lazy-parse-full00000", "v1 lazy\nparse"),
    ("v2-comp-zstd1-full00000", "v2 zstd-1\nwriter"),
    ("v4-nthreads4-full00000", "v4 pipeline\n4 threads"),
    ("v5-parwriter-full00000", "v5 parallel\nwriter"),
    ("v6-parparse-full00000", "v6 parallel\nparse"),
    ("v7-pardecode-full00000", "v7 parallel\ndecode"),
    ("v8-mmap-nt20-cold-full00000", "v8 mmap\nCOLD cache"),
    ("v8-mmap-nt20-full00000", "v8 mmap\nhot cache"),
]


def main():
    rows = {r["label"]: r for r in csv.DictReader(open(HISTORY))}
    labels, values, walls = [], [], []
    for label, display in MILESTONES:
        if label not in rows:
            continue
        labels.append(display)
        values.append(float(rows[label]["input_mb_per_s"]))
        walls.append(float(rows[label]["wall_s"]))

    fig, ax = plt.subplots(figsize=(1.6 * len(labels) + 2, 5))
    bars = ax.bar(range(len(labels)), values, color="#4878d0")
    for x, (v, w) in enumerate(zip(values, walls)):
        ax.text(x, v, f"{v:.0f} MB/s\n{w:.0f} s", ha="center", va="bottom", fontsize=9)
    ax.axhline(SSD_READ_MB_S, color="#d65f5f", linestyle="--", linewidth=1.2)
    ax.text(len(labels) - 0.5, SSD_READ_MB_S, " SSD read 4.4 GB/s", color="#d65f5f",
            va="bottom", ha="right", fontsize=9)
    ax.set_xticks(range(len(labels)), labels, fontsize=9)
    ax.set_ylabel("input MB / s (full 15.5 GB file)")
    ax.set_ylim(0, SSD_READ_MB_S * 1.12)
    ax.set_title("evio6 filtered chain - Phase II accepted experiments")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT, dpi=120, bbox_inches="tight")
    print(f"saved {OUT}")
    for name, v, w in zip(labels, values, walls):
        print(f'{name.replace(chr(10), " "):>22}: {v:7.1f} MB/s  wall={w:.1f}s')


if __name__ == "__main__":
    main()
