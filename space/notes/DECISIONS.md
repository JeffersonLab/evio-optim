# DECISIONS — assumptions and knobs (Phase I)

Each entry: the decision, why, and the knob that makes it cheap to change.
"(user)" = answered by the user in phase1_QUESTIONS.md; the rest are recorded defaults.

1. **No evio library.** Own naive single-thread reader in the CDAQfile spirit; evio
   6.2.0 submodule stays unused for now (user). Future phases compare readers.
2. **File format ground truth = real bytes of sro_000791** (user). Observed: EVIO4-style
   8-word block headers, little-endian, 11 events/block, each event an aggregated SRO
   frame set (0xff60). Header may be a writer mistake ("spirit is EVIO6") — reader keys
   on magic 0xc0da0100 + header_length word, not on version.
3. **Timeslice unit = one evio block** (11 frame sets). Knob: `evio6_file:sets_per_timeslice`.
4. **Parser output is flat POD vectors** (frames / fadc_hits / dcrb_hits), no per-hit
   heap objects — HDEVIO died on small-object deletion (user). Why: keeps parse+delete
   O(few allocations) per block. How: single structs-in-vectors container per block.
5. **Event finder in Phase I, bypass default** (user). Bypass: every frame → one physics
   event. Finder mode knob: ECAL charge/multiplicity per time bin, thresholds derived
   from data histograms. dac's hard-coded PCAL/ECALinner/DCRB coincidence not ported.
6. **RNTuple layout**: flat tables `frames`, `fadc_hits`, `dcrb_hits` linked by frame
   index; `events` table appears when finder mode runs. Single RNTupleWriter.
7. **Translation tables taken from sroLib as-is**, incl. rocid 84→11 hack (user:
   "must be" the same cabling). Raw roc/slot/channel columns kept, so wrong tables lose
   nothing; occupancy plots are the consistency check.
8. **Analysis focuses on ECAL** (user). DCRB parsed and stored, sanity-check only.
9. **Test scope**: file 00000 only, block-count limit knob; no full-dataset runs in
   Phase I (user: "as much as to test").
10. **Outputs** to /data/evio-optim/phase1/; plots space/plots/, reports space/reports/.
11. **Beam vs cosmics unknown** (user). Analysis must not assume beam structure;
    occupancy/timing plots interpreted accordingly.
12. **Parser dispatches on payload-map module_id** (0=FADC 1-word hits, 1=DCRB 2-word),
    not on a hardcoded ROC list. Unknown module_id: count and skip. Unknown rocids
    (29, 84): parse, store with detector=UNKNOWN, raw roc/slot/channel kept (Q11).
13. **AIS ignored** (degenerate in this data — aggregator bug); ROC banks enumerated
    directly. Empty duplicate payload banks (num=1) skipped.
14. **Time units**: timestamp tick = 1 ns (frame = 65536 ticks = 65.536 µs), FADC hit
    tick = 4 ns. Knobs in analysis config; pending Q13 confirmation.
15. **Charge = raw ADC integral**, no pedestal/gain calibration in Phase I (Q14).
16. **DCRB all-ones bitmask words treated as suspect** until quantified in M1
    (marker vs real hits) — do not trust DCRB hit counts before that.
17. **Finder threshold** (finder=ecal): default knob evio6_file:finder_min_ecal_charge;
    data-derived reference: per-frame ECAL charge q99 = 26k raw ADC (500-block run);
    25000 selects ~1.5% of frames. Bypass stays the Phase-I default.
18. **uv env**: UV_CACHE_DIR=/data/evio-optim/uv-cache required (/myhome/.cache not
    writable); MPLCONFIGDIR unset -> matplotlib warns but works.
19. **Frame-level charge selection does not find events** (measured 2026-07-25):
    the 1328 frames above q99 total-ECAL-charge have FLAT hit-time distributions
    and noise-shaped charge spectra - they are aggregate noise fluctuations, not
    time-localized showers. 65 us integrates too much noise. Phase-II event
    finding must bin hits in time within the frame (dac pass-2 style) and cut on
    per-bin coincidence, not per-frame sums. Selected-frame histograms:
    plots/phase1_selected/ (from /data/evio-optim/perf/p1-finder-full00000.root).
20. **Frame displays show real time-localized events** (2026-07-25): per-frame
    scatter (analysis/frame_display.py -> plots/frame_displays/) shows coincident
    multi-channel ECAL splashes + aligned DCRB clumps at specific times, invisible
    in aggregate histograms. rocids 29/84 render as always-on horizontal stripes
    (fixed hot channels) - more evidence they run unsuppressed. Phase-II finder:
    time-bin coincidence, and exclude 29/84 hot channels from any trigger sum.
21. **Data is NOT white noise** (quantified 2026-07-25, 500-block bypass sample):
    ECAL 32ns-bin multiplicity breaks Poisson catastrophically (28,493 bins with
    >=6 coincident hits vs ~0.004 expected); burst phases flat in frame (not
    periodic pickup); DCRB shows 6x hit excess in ECAL-burst bins (20.3 vs 3.45).
    ~5 real coincident events per frame, random in time => ~80 kHz equivalent -
    too high for cosmics, likely beam-on. Per-hit population IS noise-dominated
    (95% of bins empty, mean occupancy 0.05/bin) - which is why frame-integrated
    charge cannot separate events but 32ns-bin coincidence separates them by
    orders of magnitude.
22. **"Hot channel" stripping reveals the data character** (2026-07-25): median FADC
    channel fires 1.19 hits/frame (~18 kHz), DCRB wires ~30 kHz, rocids 29/84
    ~300 kHz/channel - thresholds were effectively in the pedestal, everything
    streams noise (expected for an SRO electronics test). Stripping channels
    >0.5 hits/frame (analysis/hot_channels.py -> hot_channels.csv, 8785 of 9223
    channels!) leaves 240 bursts / 5500 frames = ~670 Hz, 97% sector-local,
    2x charge - consistent with COSMICS, not beam. Earlier "80 kHz => beam-on"
    conclusion (decision 21) was wrong: those coincidences were correlated
    electronics noise. Displays: plots/frame_displays_clean/showcase/ (6 event_ + 6 quiet_ kept; bulk PNGs deleted, regenerate with analysis/frame_display.py).
23. **Coincidence finder parameters (THE frame filter, validated 2026-07-25)**:
    `-Pevio6_file:finder=coincidence`
    `-Pevio6_file:finder_bin_ticks=8`          (32 ns coincidence window)
    `-Pevio6_file:finder_min_hits_in_bin=6`    (clean ECAL hits in one bin)
    `-Pevio6_file:finder_hot_channels=/work/space/analysis/hot_channels.csv`
      (8785 channels with >0.5 hits/frame occupancy; regenerate with
       analysis/hot_channels.py when detector/config changes)
    Measured: selects 235/5500 = 4.3% of frames (C++ and python agree exactly);
    selected frames contain sector-local adjacent-strip U/V/W crossings (real
    events, see plots/ecal_event_displays/). This filter mimics future
    triggered-streaming runs (~4% save fraction) and is the workload for the
    component optimization loop.
    Phase II additions (2026-07-25, accepted v1-v8): the production filtered
    chain also passes
    `-Pevio6_file:lazy_parse=1` (decode ECAL ROC banks only, defer the rest
      per selected frame; defaults false so bypass/eager diagnostics behave
      as in Phase I)
    `-Pevio6_file:compression=501` (zstd-1: same speed as uncompressed,
      16 MB vs 117 MB per 500 blocks)
    `-Pevio6_file:reader=mmap` (zero-copy mapped input)
    `-Pnthreads=20`
    Full production command: see notes/PHASE2_EXPERIMENTS.md / reports/
    phase2_reports/phase2_report.md. Full file: 3.7 s hot / 5.2 s cold cache.
24. **ECAL event displays possible at strip level** (sector/io/view/strip stored
    per hit): analysis/ecal_event_display.py draws per-sector U/V/W strip lanes
    with peak-bin highlighting. True x/y shower positions need CLAS12 EC stereo
    geometry (strip -> position), NOT in dac tables - obtain from CLAS12
    geometry service if ever needed.
