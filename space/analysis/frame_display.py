"""Per-frame event displays: X = hit time in frame, Y = crate/slot/channel index.

Every ROC gets a horizontal band on Y; inside a band y = (slot-3)*channels + channel,
so a physical module is a thin horizontal stripe. Time-coincident activity shows up
as a vertical splash of dots. One PNG per frame, named frame_<frame_number>.png.

Colors: ECAL blue, PCAL orange, UNKNOWN(roc 29/84) green, DCRB red.

Run: uv run python analysis/frame_display.py [input=... out_dir=... n_frames=300]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import uproot
from omegaconf import OmegaConf

FADC_TICK_US = 0.004   # 4 ns
DCRB_TICK_US = 0.032   # 32 ns
FADC_SLOT_CHANNELS = 16
DCRB_SLOT_CHANNELS = 96
FIRST_SLOT = 3         # lowest used VME slot; y inside a band starts there
FADC_BAND = 18 * FADC_SLOT_CHANNELS   # slots 3-20
DCRB_BAND = 18 * DCRB_SLOT_CHANNELS

# fixed Y order: calorimeter crates first (small bands), then drift chambers
FADC_ROC_ORDER = [7, 9, 25, 27, 29, 84]
DCRB_ROC_ORDER = [44, 45, 46, 53, 54, 55]

DETECTOR_COLORS = {0: "tab:blue", 1: "tab:orange", -1: "tab:green"}  # ECAL, PCAL, UNKNOWN
DCRB_COLOR = "tab:red"


def build_bands():
    """rocid -> (y_start, band_height); plus label positions for the axis."""
    bands = {}
    y = 0
    for rocid in FADC_ROC_ORDER:
        bands[rocid] = (y, FADC_BAND)
        y += FADC_BAND
    for rocid in DCRB_ROC_ORDER:
        bands[rocid] = (y, DCRB_BAND)
        y += DCRB_BAND
    return bands, y


def main():
    cfg = OmegaConf.merge(OmegaConf.create({
        "input": "/data/evio-optim/perf/p1-finder-full00000.root",
        "out_dir": "/work/space/plots/frame_displays",
        "n_frames": 300,
        "dot_size": 2.0,
        # channels above analysis/hot_channels.py occupancy cut are dropped; "" = keep all
        "hot_csv": "",
        # classify=true: split frames into event (has a >=6-hit clean-ECAL 32ns bin)
        # vs quiet (no bin above 2), render half of n_frames from each, prefix filenames
        "classify": False,
    }), OmegaConf.from_cli(sys.argv[1:]))
    os.makedirs(cfg.out_dir, exist_ok=True)

    f = uproot.open(cfg.input)
    frames = f["frames"].arrays(library="np")
    fadc = f["fadc_hits"].arrays(["frame_number", "rocid", "slot", "channel", "time_ticks", "detector", "charge"], library="np")
    dcrb = f["dcrb_hits"].arrays(["frame_number", "rocid", "slot", "channel", "time_ticks"], library="np")

    if cfg.hot_csv:
        import csv as csv_module
        hot = {"fadc": set(), "dcrb": set()}
        with open(cfg.hot_csv) as hot_file:
            for row in csv_module.DictReader(hot_file):
                hot[row["group"]].add((int(row["rocid"]), int(row["slot"]), int(row["channel"])))
        def keep_mask(table, group):
            keys = list(zip(table["rocid"].astype(int), table["slot"].astype(int), table["channel"].astype(int)))
            return np.array([k not in hot[group] for k in keys])
        fadc_keep = keep_mask(fadc, "fadc")
        dcrb_keep = keep_mask(dcrb, "dcrb")
        print(f"hot-channel strip: fadc {fadc_keep.sum()}/{len(fadc_keep)} hits kept, dcrb {dcrb_keep.sum()}/{len(dcrb_keep)} kept")
        fadc = {name: column[fadc_keep] for name, column in fadc.items()}
        dcrb = {name: column[dcrb_keep] for name, column in dcrb.items()}

    bands, y_total = build_bands()

    def fadc_y(rocid, slot, channel):
        y0 = bands[int(rocid)][0]  # int(): columns come out of uproot as uint8/16 and overflow
        return y0 + (int(slot) - FIRST_SLOT) * FADC_SLOT_CHANNELS + int(channel)

    def dcrb_y(rocid, slot, channel):
        y0 = bands[int(rocid)][0]
        return y0 + (int(slot) - FIRST_SLOT) * DCRB_SLOT_CHANNELS + int(channel)

    if cfg.classify:
        # per-frame max clean-ECAL 32ns-bin multiplicity decides event vs quiet
        bin_ticks = 8
        nbins = 16384 // bin_ticks
        ecal_mask = fadc["detector"] == 0
        frame_order = frames["frame_number"]
        frame_pos = {fn: i for i, fn in enumerate(frame_order)}
        pos = np.array([frame_pos[fn] for fn in fadc["frame_number"][ecal_mask]], dtype=np.int64)
        occ = np.bincount(pos * nbins + fadc["time_ticks"][ecal_mask].astype(np.int64) // bin_ticks,
                          minlength=len(frame_order) * nbins)
        max_bin = occ.reshape(len(frame_order), nbins).max(axis=1)
        event_frames = frame_order[max_bin >= 6]
        quiet_frames = frame_order[max_bin <= 2]
        half = int(cfg.n_frames) // 2
        print(f"classified: {len(event_frames)} event frames, {len(quiet_frames)} quiet frames "
              f"of {len(frame_order)}; rendering {min(half, len(event_frames))} + {min(half, len(quiet_frames))}")
        render_list = [(fn, "event_") for fn in event_frames[:half]] + [(fn, "quiet_") for fn in quiet_frames[:half]]
    else:
        render_list = [(fn, "") for fn in frames["frame_number"][:int(cfg.n_frames)]]

    n = len(render_list)
    for frame_i in range(n):
        frame_number, name_prefix = render_list[frame_i]
        fadc_mask = fadc["frame_number"] == frame_number
        dcrb_mask = dcrb["frame_number"] == frame_number

        # two panels, shared time axis: calorimeter crates get their own canvas so
        # splashes there are not squeezed by the much taller DCRB bands
        fig, (ax_cal, ax_dc) = plt.subplots(2, 1, figsize=(12, 9), sharex=True,
                                            height_ratios=[1.0, 1.4], gridspec_kw={"hspace": 0.06})

        for detector, color in DETECTOR_COLORS.items():
            mask = fadc_mask & (fadc["detector"] == detector)
            if not mask.any():
                continue
            y = np.array([fadc_y(r, s, c) for r, s, c in
                          zip(fadc["rocid"][mask], fadc["slot"][mask], fadc["channel"][mask])])
            ax_cal.scatter(fadc["time_ticks"][mask] * FADC_TICK_US, y, s=cfg.dot_size, c=color, linewidths=0)

        if dcrb_mask.any():
            y = np.array([dcrb_y(r, s, c) for r, s, c in
                          zip(dcrb["rocid"][dcrb_mask], dcrb["slot"][dcrb_mask], dcrb["channel"][dcrb_mask])])
            y -= bands[DCRB_ROC_ORDER[0]][0]  # DCRB panel has its own origin
            ax_dc.scatter(dcrb["time_ticks"][dcrb_mask] * DCRB_TICK_US, y, s=cfg.dot_size, c=DCRB_COLOR, linewidths=0)

        dcrb_origin = bands[DCRB_ROC_ORDER[0]][0]
        for rocid, (y0, height) in bands.items():
            if rocid in DCRB_ROC_ORDER:
                ax_dc.axhline(y0 - dcrb_origin, color="gray", lw=0.4, alpha=0.5)
                ax_dc.text(-1.5, y0 - dcrb_origin + height / 2, f"roc{rocid}", fontsize=7, va="center", ha="right")
            else:
                ax_cal.axhline(y0, color="gray", lw=0.4, alpha=0.5)
                ax_cal.text(-1.5, y0 + height / 2, f"roc{rocid}", fontsize=7, va="center", ha="right")

        n_fadc = int(fadc_mask.sum())
        n_dcrb = int(dcrb_mask.sum())
        ecal_charge = int(fadc["charge"][fadc_mask & (fadc["detector"] == 0)].sum())
        ax_cal.set_xlim(-4, 66)
        ax_cal.set_ylim(0, dcrb_origin)
        ax_dc.set_ylim(0, y_total - dcrb_origin)
        ax_dc.set_xlabel("time in frame [us]")
        ax_cal.set_ylabel("calorimeter slot/channel")
        ax_dc.set_ylabel("DCRB slot/channel")
        ax_cal.set_title(f"frame {frame_number}: {n_fadc} FADC + {n_dcrb} DCRB hits, ECAL charge {ecal_charge}  "
                         f"(ECAL blue, PCAL orange, UNKNOWN green, DCRB red)", fontsize=10)
        fig.savefig(os.path.join(cfg.out_dir, f"{name_prefix}frame_{frame_number:07d}.png"), dpi=100, bbox_inches="tight")
        plt.close(fig)
        if (frame_i + 1) % 50 == 0:
            print(f"{frame_i + 1}/{n} frames rendered")

    print(f"done: {n} frame displays in {cfg.out_dir}")


if __name__ == "__main__":
    main()
