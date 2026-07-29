"""Per-component load of the chain, for both operating modes:

  baseline  (bypass finder, write ALL frames)   - comp-*  rows in perf/history.csv
  filtered  (coincidence finder, write ~4.3%)   - comp2-* rows (the future-run mimic)

Component costs come from differential 500-block runs:
    startup + file I/O  = io-only run (0.65 s of it is process startup, see ledger v3)
    parse+unfold(+find) = parse-with-null-writer run - io-only
    RNTuple write       = full run - parse-with-null-writer run
Saves plots/perf/component_breakdown.png. The filtered bar is the reference load
distribution for the per-component optimization phase.

Run: uv run python analysis/plot_components.py
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HISTORY = "/work/space/perf/history.csv"
OUT = "/work/space/plots/perf/component_breakdown.png"

CONFIGS = [
    # title, io-run label, parse-run label, full-run label
    ("baseline\n(write ALL frames)", "comp-io-only", "comp-parse-null", "comp-full-rntuple"),
    ("filtered - future-run mimic\n(finder on, write 4.3%)", "comp2-io-only", "comp2-parse-finder-null", "comp2-full-filtered"),
]
COMPONENT_NAMES = ["startup + file I/O", "parse + unfold (+finder)", "RNTuple write"]
COLORS = ["#4878d0", "#ee854a", "#6acc64"]


def main():
    rows = list(csv.DictReader(open(HISTORY)))
    latest = {}
    for r in rows:
        latest[r["label"]] = r  # later rows win

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    bar_x = np.arange(len(CONFIGS))
    per_config_components = []
    scanned_frames = []
    for title, io_label, parse_label, full_label in CONFIGS:
        io_wall = float(latest[io_label]["wall_s"])
        parse_wall = float(latest[parse_label]["wall_s"])
        full_wall = float(latest[full_label]["wall_s"])
        per_config_components.append([io_wall, parse_wall - io_wall, full_wall - parse_wall])
        scanned_frames.append(int(latest[full_label]["frames_scanned"]))

    bottom = np.zeros(len(CONFIGS))
    for comp_i, (name, color) in enumerate(zip(COMPONENT_NAMES, COLORS)):
        values = np.array([c[comp_i] for c in per_config_components])
        bars = axes[0].bar(bar_x, values, bottom=bottom, label=name, color=color, width=0.55)
        for x, v, b in zip(bar_x, values, bottom):
            total = sum(per_config_components[x])
            if v > 0.02 * max(sum(c) for c in per_config_components):
                axes[0].text(x, b + v / 2, f"{v:.1f}s ({100*v/total:.0f}%)", ha="center", va="center", fontsize=9)
        bottom += values
    axes[0].set_xticks(bar_x, [c[0] for c in CONFIGS], fontsize=9)
    axes[0].set_ylabel("wall seconds (500 blocks = 5500 frames, 1 thread)")
    axes[0].legend(fontsize=9)
    axes[0].set_title("where the time goes")

    width = 0.38
    for config_i, (components, frames) in enumerate(zip(per_config_components, scanned_frames)):
        ms = [1000.0 * c / frames for c in components]
        offset = (config_i - 0.5) * width
        bars = axes[1].barh(np.arange(len(COMPONENT_NAMES)) + offset, ms, height=width,
                            color=COLORS, alpha=1.0 if config_i else 0.45,
                            label=CONFIGS[config_i][0].split("\n")[0])
        axes[1].bar_label(bars, fmt="%.2f", fontsize=8, padding=2)
    axes[1].set_yticks(range(len(COMPONENT_NAMES)), COMPONENT_NAMES, fontsize=9)
    axes[1].set_xlabel("ms per scanned frame  (faded = baseline, solid = filtered)")
    axes[1].set_title("per-frame cost by component")

    fig.suptitle("evio6_file chain: per-component load (differential 500-block runs, hot cache)")
    fig.tight_layout()
    fig.savefig(OUT, dpi=120, bbox_inches="tight")
    print(f"saved {OUT}")
    for (title, *_), components in zip(CONFIGS, per_config_components):
        total = sum(components)
        summary = ", ".join(f"{n}={v:.1f}s ({100*v/total:.0f}%)" for n, v in zip(COMPONENT_NAMES, components))
        print(f"{title.splitlines()[0]}: total={total:.1f}s  {summary}")


if __name__ == "__main__":
    main()
