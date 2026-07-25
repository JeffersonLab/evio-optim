# STATUS — evio-optim

**State: PHASE I COMPLETE + perf baseline + component profile** (2026-07-25).
Report: space/reports/phase1_report.md. Full-file baseline run recorded in
perf/history.csv; tries plot: plots/perf/throughput_tries.png.

## Performance loop (every optimization step from now on)
Run tries via `bash scripts/run_perf.sh <label> "<notes>" [params] -- <inputs>`;
plot via `uv run python analysis/plot_perf.py`. Process doc: notes/perf-tracking.md.
Phase-1 logs archived in logs/phase1/; per-try logs in logs/perf/.

## What exists
- `evio_sro_parser` lib + `sro_dump` tool (jana4ml4fpga/src/libraries/evio_sro_parser):
  naive reader + frame-set parser, flat POD vectors, validated bit-exact
  (notes/m1-parser-validation.md). Format spec: notes/data-format-observed.md.
- `evio6_file` plugin (src/plugins/evio6_file): Timeslice source (1 ts = 1 block) →
  JEventUnfolder (1 frame = 1 event; finder=bypass|ecal) → RNTuple writer
  (frames/fadc_hits/dcrb_hits keyed on frame_number). Run recipe + env gotchas:
  notes/m2-plugin-chain.md. Baseline: ~90 frames/s single-thread.
- Analysis: space/analysis/phase1_ecal.py (uv project in /work/space; OmegaConf).
  Data: /data/evio-optim/phase1/sro791_500blocks.root (500 blocks, 5500 frames).
  Plots in space/plots/phase1/. Build dir: /data/evio-optim/build (JANA2 preinstalled
  in image at /app; cmake found everything, no extra system packages needed).

## Key open items
- rocids 29/84 = 91% of FADC hits, unknown identity, stored detector=-1 (Q11).
- Finder is frame-granular; sub-frame windows = Phase II.
- DCRB wire-level translation not ported (sanity-only in Phase I).

## Next action on resume
Phase II prompt ready: /work/evio6-phase2.md (optimization loop, one hypothesis
per experiment, filtered chain only, output-equivalence gate). Start there when
the user says go. Bypass write-all mode is EXCLUDED from optimization.

## Perf findings (2026-07-25, reports/perf_components.md)
Full file: 98.5 frames/s, 17.6 MB/s (881 s). Breakdown: RNTuple write 80%,
parse+unfold 18%, file I/O 1% (hot cache). Optimize write path first, then parser.
janarate plugin unusable (25x overhead). Truncated tail block handled (1 per file).

## Data understanding + THE filter (2026-07-25, DECISIONS #21-24)
Data = cosmics (~650 Hz) over unthresholded streaming noise (median channel 18 kHz).
Validated coincidence finder (params in DECISIONS #23: 32ns bin, >=6 clean ECAL
hits, hot_channels.csv) saves 4.5% of frames = the future-run-mimicking workload:
`p2-coincfilter-full00000`: full file in 163 s, 95.4 MB/s, 3890 frames, 248 MB out.
This filtered chain is the reference workload for the component optimization loop.
Event displays: analysis/frame_display.py (crate view), ecal_event_display.py
(strip view, U/V/W); hot list: analysis/hot_channels.py.
