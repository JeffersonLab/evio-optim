"""ECAL event display from stored translated hits (sector / inner-outer / U,V,W / strip).

Per frame, one figure: 2 sector columns x 2 (inner, outer) rows; each panel shows
the three views as horizontal strip lanes (U strips 0-35, V, W stacked) with a dot
per hit - x = strip number, dot size ~ charge, color = view. A cosmic/shower is a
few adjacent strips hit in more than one view of the same sector at the same time
(hits in the title's peak time bin are drawn solid, others faded).

This is strip-level only: real x/y shower coordinates need the CLAS12 EC geometry
(U/V/W stereo crossing), which is not in the dac tables - see DECISIONS.md #24.

Run: uv run python analysis/ecal_event_display.py frames=[400,0] [input=... out_dir=...]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import uproot
from omegaconf import OmegaConf

VIEW_NAMES = ["U", "V", "W"]
VIEW_COLORS = ["tab:blue", "tab:orange", "tab:green"]
BIN_TICKS = 8  # 32 ns peak-bin definition, same as the finder


def main():
    cfg = OmegaConf.merge(OmegaConf.create({
        "input": "/data/evio-optim/phase1/sro791_500blocks.root",
        "out_dir": "/work/space/plots/ecal_event_displays",
        "hot_csv": "/work/space/analysis/hot_channels.csv",
        "frames": [400, 0],
    }), OmegaConf.from_cli(sys.argv[1:]))
    os.makedirs(cfg.out_dir, exist_ok=True)

    f = uproot.open(cfg.input)
    fadc = f["fadc_hits"].arrays(["frame_number", "rocid", "slot", "channel", "time_ticks",
                                  "detector", "charge", "sector", "io", "view", "strip"], library="np")

    hot = set()
    if cfg.hot_csv:
        import csv as csv_module
        with open(cfg.hot_csv) as hot_file:
            for row in csv_module.DictReader(hot_file):
                if row["group"] == "fadc":
                    hot.add((int(row["rocid"]), int(row["slot"]), int(row["channel"])))

    for frame_number in cfg.frames:
        mask = (fadc["frame_number"] == frame_number) & (fadc["detector"] == 0)
        keep = np.array([(r, s, c) not in hot for r, s, c in
                         zip(fadc["rocid"][mask], fadc["slot"][mask], fadc["channel"][mask])])
        idx = np.where(mask)[0][keep]
        if len(idx) == 0:
            print(f"frame {frame_number}: no clean ECAL hits, skipping")
            continue

        # the finder's peak bin: highlight its hits, fade the rest of the frame
        bins = fadc["time_ticks"][idx] // BIN_TICKS
        peak_bin = np.bincount(bins).argmax()
        in_peak = bins == peak_bin
        peak_time_us = peak_bin * BIN_TICKS * 4 / 1000.0

        sectors = sorted(set(fadc["sector"][idx]))
        fig, axes = plt.subplots(2, max(len(sectors), 1), figsize=(6 * max(len(sectors), 1), 6),
                                 squeeze=False, sharex=True)
        for col, sector in enumerate(sectors):
            for io in (0, 1):
                ax = axes[io][col]
                for view in (0, 1, 2):
                    sel = (fadc["sector"][idx] == sector) & (fadc["io"][idx] == io) & (fadc["view"][idx] == view)
                    for solid in (False, True):
                        pick = sel & (in_peak == solid)
                        if not pick.any():
                            continue
                        ax.scatter(fadc["strip"][idx][pick], np.full(pick.sum(), view),
                                   s=8 + fadc["charge"][idx][pick] / 8.0,
                                   c=VIEW_COLORS[view], alpha=0.9 if solid else 0.25, linewidths=0)
                ax.set_yticks([0, 1, 2], VIEW_NAMES)
                ax.set_ylim(-0.5, 2.5)
                ax.set_xlim(-1, 37)
                ax.set_title(f"sector {sector + 1} {'inner' if io == 0 else 'outer'}", fontsize=10)
                if io == 1:
                    ax.set_xlabel("strip")
        n_peak = int(in_peak.sum())
        fig.suptitle(f"ECAL frame {frame_number}: {len(idx)} clean hits, peak bin {n_peak} hits @ {peak_time_us:.2f} us "
                     f"(solid = peak-bin hits, faded = rest of frame; dot size ~ charge)")
        out = os.path.join(cfg.out_dir, f"ecal_frame_{frame_number:07d}.png")
        fig.savefig(out, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print(f"saved {out}  (clean hits={len(idx)}, peak-bin hits={n_peak})")


if __name__ == "__main__":
    main()
