"""Plot the performance history of all measured tries (space/perf/history.csv).

Panels (shared try axis, chronological left to right):
  input MB/s        - bytes of input traversed per second: THE cross-try metric,
                      valid whatever the finder writes
  frames scanned/s  - frames examined by the unfolder per second
  frames written/s  - frames persisted per second (selection-dependent: low for
                      finder runs because few frames pass, not because slower)
Gray bars = component-isolation runs (comp*/comp2*), colored = real chain tries.

Run after each recorded try: uv run python analysis/plot_perf.py
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HISTORY = "/work/space/perf/history.csv"
OUT = "/work/space/plots/perf/throughput_tries.png"


def main():
    with open(HISTORY) as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("history.csv is empty")

    labels = [r["label"] for r in rows]
    is_isolation = [r["label"].startswith("comp") for r in rows]
    panels = [
        ("input_mb_per_s", "input MB / s"),
        ("scanned_per_s", "frames scanned / s"),
        ("frames_per_s", "frames written / s"),
    ]

    fig, axes = plt.subplots(len(panels), 1, figsize=(max(8, 1.3 * len(rows)), 9), sharex=True)
    x = range(len(rows))
    for ax, (column, title) in zip(axes, panels):
        values = [float(r.get(column, 0) or 0) for r in rows]
        colors = ["#b0b0b0" if iso else "#4878d0" for iso in is_isolation]
        bars = ax.bar(x, values, color=colors)
        ax.bar_label(bars, fmt="%.0f", fontsize=8, padding=2)
        ax.set_ylabel(title)
        ax.grid(axis="y", alpha=0.3)
        ax.set_ylim(0, max(values) * 1.2 if max(values) else 1)
    axes[-1].set_xticks(list(x))
    axes[-1].set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    axes[0].set_title("chain throughput by try - gray = component-isolation runs, blue = real tries")

    for i, r in enumerate(rows):
        if r["threads"] != "1":
            axes[0].annotate(f'{r["threads"]}T', (i, 0), textcoords="offset points",
                             xytext=(0, 4), ha="center", fontsize=8, color="white")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=120, bbox_inches="tight")
    print(f"saved {OUT}")
    for r in rows:
        print(f'{r["label"]:>28}: {r["input_mb_per_s"]:>7} MB/s  scanned {r.get("scanned_per_s", "?"):>7}/s  '
              f'written {r["frames_per_s"]:>7}/s  wall={r["wall_s"]}s')


if __name__ == "__main__":
    main()
