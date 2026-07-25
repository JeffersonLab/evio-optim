"""Phase-I analysis: show calorimeter data in the RNTuples written by evio6_file.

Reads the frames/fadc_hits/dcrb_hits tables, prints validation numbers, and saves:
  ecal_occupancy.png      - ECAL hits per (sector, inner/outer, view, strip)
  charge_spectra.png      - charge spectra: ECAL vs PCAL vs UNKNOWN rocids 29/84
  hit_time_in_frame.png   - FADC hit time inside the 65.5 us frame
  frame_activity.png      - per-frame ECAL summed charge + hits/frame (finder basis)
  dcrb_sanity.png         - DCRB hits per sector/superlayer (sanity only)

Run: uv run python analysis/phase1_ecal.py [input=... plots_dir=...]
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


def load_config():
    base = OmegaConf.load(os.path.join(os.path.dirname(__file__), "config.yaml"))
    return OmegaConf.merge(base, OmegaConf.from_cli(sys.argv[1:]))


def save_fig(fig, plots_dir, name):
    path = os.path.join(plots_dir, name)
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"saved {path}")


def main():
    cfg = load_config()
    os.makedirs(cfg.plots_dir, exist_ok=True)

    f = uproot.open(cfg.input)
    frames = f["frames"].arrays(library="np")
    fadc = f["fadc_hits"].arrays(library="np")

    n_frames = len(frames["frame_number"])
    print(f"input: {cfg.input}")
    print(f"frames={n_frames} fadc_hits={len(fadc['frame_number'])}")

    det = fadc["detector"]
    is_ecal = det == 0
    is_pcal = det == 1
    is_unknown = det == -1
    print(f"fadc hits: ECAL={is_ecal.sum()} PCAL={is_pcal.sum()} UNKNOWN(roc 29/84)={is_unknown.sum()}")

    # --- ECAL occupancy: sectors x (inner,outer) rows, views as line colors ---
    sectors = sorted(set(fadc["sector"][is_ecal]))
    fig, axes = plt.subplots(len(sectors), 2, figsize=(12, 3.2 * len(sectors)), squeeze=False)
    for row, sector in enumerate(sectors):
        for io in (0, 1):
            ax = axes[row][io]
            for view in (0, 1, 2):
                mask = is_ecal & (fadc["sector"] == sector) & (fadc["io"] == io) & (fadc["view"] == view)
                strips = fadc["strip"][mask]
                if len(strips) == 0:
                    continue
                counts = np.bincount(strips, minlength=36)
                ax.step(np.arange(len(counts)), counts, where="mid", label=f"view {VIEW_NAMES[view]}")
            ax.set_title(f"ECAL sector {sector} ({'inner' if io == 0 else 'outer'})")
            ax.set_xlabel("strip")
            ax.set_ylabel("hits")
            ax.legend(fontsize=8)
    fig.suptitle(f"ECAL occupancy, {n_frames} frames")
    save_fig(fig, cfg.plots_dir, "ecal_occupancy.png")

    # --- charge spectra: the UNKNOWN rocids are the Q11 evidence ---
    fig, ax = plt.subplots(figsize=(8, 5))
    bins = np.linspace(0, cfg.charge_max, 150)
    for mask, label in ((is_ecal, "ECAL (roc 7,25)"), (is_pcal, "PCAL (roc 9,27)"), (is_unknown, "UNKNOWN (roc 29,84)")):
        ax.hist(np.clip(fadc["charge"][mask], 0, cfg.charge_max), bins=bins, histtype="step", label=label)
    ax.set_yscale("log")
    ax.set_xlabel("raw ADC integral (no pedestal subtraction)")
    ax.set_ylabel("hits")
    ax.legend()
    ax.set_title("FADC charge spectra by detector group")
    save_fig(fig, cfg.plots_dir, "charge_spectra.png")

    # --- hit time inside the frame ---
    fig, ax = plt.subplots(figsize=(8, 4))
    t_us = fadc["time_ticks"][is_ecal] * cfg.fadc_tick_ns / 1000.0
    ax.hist(t_us, bins=128, histtype="step")
    ax.set_xlabel("ECAL hit time in frame [us]")
    ax.set_ylabel("hits")
    ax.set_title(f"frame length = {cfg.frame_length_ns / 1000.0:.1f} us")
    save_fig(fig, cfg.plots_dir, "hit_time_in_frame.png")
    print(f"ECAL hit time: min={t_us.min():.2f}us max={t_us.max():.2f}us (frame {cfg.frame_length_ns/1000.0:.2f}us)")

    # --- per-frame activity: basis for the 'ecal' finder threshold ---
    order = np.argsort(fadc["frame_number"], kind="stable")
    ecal_charge_by_frame = {}
    fn_sorted = fadc["frame_number"][order]
    q_sorted = np.where(is_ecal[order], fadc["charge"][order], 0)
    ecal_q = np.zeros(n_frames)
    frame_lookup = {fn: i for i, fn in enumerate(frames["frame_number"])}
    np.add.at(ecal_q, [frame_lookup[fn] for fn in fn_sorted], q_sorted)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].hist(ecal_q, bins=100, histtype="step")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("summed ECAL charge per frame [raw ADC]")
    axes[0].set_ylabel("frames")
    axes[1].hist(frames["n_fadc_hits"], bins=60, histtype="step", label="FADC")
    axes[1].hist(frames["n_dcrb_hits"], bins=60, histtype="step", label="DCRB")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("hits per frame")
    axes[1].set_ylabel("frames")
    axes[1].legend()
    fig.suptitle("per-frame activity")
    save_fig(fig, cfg.plots_dir, "frame_activity.png")
    for quantile in (0.05, 0.5, 0.95, 0.99):
        print(f"per-frame ECAL charge q{int(quantile*100):02d} = {np.quantile(ecal_q, quantile):.0f}")

    # --- DCRB sanity ---
    dcrb = f["dcrb_hits"].arrays(["sector", "superlayer"], library="np")
    fig, ax = plt.subplots(figsize=(7, 4))
    for sector in sorted(set(dcrb["sector"])):
        mask = dcrb["sector"] == sector
        counts = np.bincount(dcrb["superlayer"][mask], minlength=6)
        ax.plot(range(6), counts, marker="o", label=f"sector {sector}")
    ax.set_xlabel("superlayer")
    ax.set_ylabel("hits")
    ax.set_yscale("log")
    ax.legend()
    ax.set_title("DCRB hits per sector/superlayer (sanity check)")
    save_fig(fig, cfg.plots_dir, "dcrb_sanity.png")

    # printed validation: U/V/W balance per ECAL sector (a consistent cabling gives
    # comparable counts per view)
    for sector in sectors:
        view_counts = [int((is_ecal & (fadc["sector"] == sector) & (fadc["view"] == v)).sum()) for v in (0, 1, 2)]
        print(f"ECAL sector {sector} hits U/V/W = {view_counts}")


if __name__ == "__main__":
    main()
