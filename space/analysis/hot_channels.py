"""Identify always-on (noise) channels and characterize the coincident bursts.

Outputs analysis/hot_channels.csv (rocid,slot,channel,group,hits_per_frame) -
channels whose per-frame occupancy exceeds `hot_occupancy`. Consumed by
frame_display.py and any later trigger logic.

Also prints burst-character tests on CLEANED ECAL hits (hot channels removed):
  A. inter-burst spacing within frames  - a pulser gives a fixed spacing peak
  B. both-sector coincidence fraction   - one particle cannot hit sectors 2 AND 5
  C. burst hit charge vs non-burst      - EMI is low-charge, LED/physics is not

Run: uv run python analysis/hot_channels.py [input=... hot_occupancy=0.5]
"""
import csv
import os
import sys

import numpy as np
import uproot
from omegaconf import OmegaConf

BIN_TICKS = 8  # 32 ns
NBINS = 16384 // BIN_TICKS
BURST_MIN_HITS = 6


def main():
    cfg = OmegaConf.merge(OmegaConf.create({
        "input": "/data/evio-optim/phase1/sro791_500blocks.root",
        "out_csv": os.path.join(os.path.dirname(__file__), "hot_channels.csv"),
        "hot_occupancy": 0.5,  # hits/frame above which a channel counts as always-on
    }), OmegaConf.from_cli(sys.argv[1:]))

    f = uproot.open(cfg.input)
    fadc = f["fadc_hits"].arrays(["frame_number", "rocid", "slot", "channel", "time_ticks", "detector", "charge", "sector"], library="np")
    dcrb = f["dcrb_hits"].arrays(["frame_number", "rocid", "slot", "channel"], library="np")
    n_frames = len(np.unique(fadc["frame_number"]))
    print(f"input: {cfg.input}  frames={n_frames}")

    # --- per-channel rates; a channel is (rocid, slot, channel) ---
    def channel_rates(table):
        key = (table["rocid"].astype(np.int64) << 16) | (table["slot"].astype(np.int64) << 8) | table["channel"].astype(np.int64)
        uniq, counts = np.unique(key, return_counts=True)
        return uniq, counts / n_frames

    hot_rows = []
    for group, table in (("fadc", fadc), ("dcrb", dcrb)):
        keys, rates = channel_rates(table)
        hot = rates > cfg.hot_occupancy
        median_rate = np.median(rates)
        print(f"{group}: {len(keys)} channels, median {median_rate:.3f} hits/frame, "
              f"{hot.sum()} hot (> {cfg.hot_occupancy}/frame), removing {rates[hot].sum() / rates.sum() * 100:.1f}% of hits")
        for key, rate in zip(keys[hot], rates[hot]):
            hot_rows.append({"rocid": int(key >> 16), "slot": int((key >> 8) & 0xFF),
                             "channel": int(key & 0xFF), "group": group, "hits_per_frame": round(float(rate), 3)})

    with open(cfg.out_csv, "w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["rocid", "slot", "channel", "group", "hits_per_frame"])
        writer.writeheader()
        writer.writerows(sorted(hot_rows, key=lambda r: -r["hits_per_frame"]))
    print(f"wrote {cfg.out_csv} ({len(hot_rows)} channels)")

    # --- cleaned ECAL bursts ---
    hot_keys = {(r["rocid"], r["slot"], r["channel"]) for r in hot_rows if r["group"] == "fadc"}
    key = (fadc["rocid"].astype(np.int64) << 16) | (fadc["slot"].astype(np.int64) << 8) | fadc["channel"].astype(np.int64)
    hot_key_array = np.array([(r << 16) | (s << 8) | c for r, s, c in hot_keys], dtype=np.int64) if hot_keys else np.array([], dtype=np.int64)
    clean = ~np.isin(key, hot_key_array)
    ecal = clean & (fadc["detector"] == 0)

    frame_index = np.searchsorted(np.unique(fadc["frame_number"]), fadc["frame_number"])
    bin_key = frame_index.astype(np.int64) * NBINS + fadc["time_ticks"].astype(np.int64) // BIN_TICKS
    occ = np.bincount(bin_key[ecal], minlength=n_frames * NBINS)
    burst_bins = np.where(occ >= BURST_MIN_HITS)[0]
    print(f"\ncleaned ECAL hits: {ecal.sum()} ({100 * ecal.sum() / (fadc['detector'] == 0).sum():.1f}% kept); "
          f"bursts (>={BURST_MIN_HITS} hits/32ns): {len(burst_bins)} = {len(burst_bins) / n_frames:.2f}/frame")

    # A. inter-burst spacing inside each frame (pulser test)
    burst_frame = burst_bins // NBINS
    burst_phase = burst_bins % NBINS
    spacings = []
    for frame in np.unique(burst_frame):
        phases = np.sort(burst_phase[burst_frame == frame])
        spacings.extend(np.diff(phases) * BIN_TICKS * 4 / 1000.0)  # us
    spacings = np.array(spacings)
    if len(spacings):
        hist, edges = np.histogram(spacings, bins=64, range=(0, 65))
        top = np.argsort(hist)[::-1][:3]
        print(f"A. inter-burst spacing: n={len(spacings)} mean={spacings.mean():.1f}us std={spacings.std():.1f}us; "
              f"top bins: " + ", ".join(f"{edges[i]:.0f}-{edges[i+1]:.0f}us:{hist[i]}" for i in top)
              + "  (one sharp peak = pulser; broad = random)")

    # B. both-sector coincidence (impossible for a single particle)
    sec = fadc["sector"]
    occ_s1 = np.bincount(bin_key[ecal & (sec == 1)], minlength=n_frames * NBINS)
    occ_s4 = np.bincount(bin_key[ecal & (sec == 4)], minlength=n_frames * NBINS)
    both = ((occ_s1[burst_bins] >= 3) & (occ_s4[burst_bins] >= 3)).sum()
    print(f"B. bursts with >=3 clean ECAL hits in BOTH sector 2 and sector 5 simultaneously: "
          f"{both}/{len(burst_bins)} = {100 * both / max(len(burst_bins), 1):.0f}%  (high = not single particles)")

    # C. charge character of burst hits
    in_burst = np.isin(bin_key, burst_bins)
    q_burst = fadc["charge"][ecal & in_burst]
    q_rest = fadc["charge"][ecal & ~in_burst]
    print(f"C. clean ECAL charge: burst hits mean={q_burst.mean():.0f} median={np.median(q_burst):.0f} "
          f"| non-burst mean={q_rest.mean():.0f} median={np.median(q_rest):.0f}")


if __name__ == "__main__":
    main()
