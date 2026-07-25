# Phase I report: SRO evio chain — read, parse, store, analyze

Date: 2026-07-24. Data: `/data/sro_boyarinov_data_2026/sro_000791.evio.00000`
(CLAS12 ECAL + PCAL + DC test-stand streaming data, beam-or-cosmics unknown).

## Result

The chain **evio file → parser → JANA2 timeslice/event topology → RNTuple → python
analysis** works end to end, and the analysis shows clear calorimeter structure
(the Phase-I success criterion). All components are intentionally naive and
single-threaded: this is the baseline that optimization phases must beat.

## Components

| Component | Location | Role |
|---|---|---|
| `evio_sro_parser` | `jana4ml4fpga/src/libraries/evio_sro_parser` | Naive block reader + frame-set parser to flat POD vectors; no JANA/ROOT deps |
| `sro_dump` | same (executable) | Standalone decoder check tool |
| `evio6_file` plugin | `jana4ml4fpga/src/plugins/evio6_file` | Timeslice source (1 timeslice = 1 evio block) → `JEventUnfolder` (1 frame = 1 event; bypass or `ecal` finder) → RNTuple writer |
| analysis | `space/analysis/phase1_ecal.py` + `config.yaml` | OmegaConf/YAML-configured plots + printed validation numbers |

Run commands: see `space/notes/m2-plugin-chain.md`.

## Validation

- **Bit-exact decode**: sample FADC hits reconstructed from decoded fields match the
  raw file words at the expected byte positions (`space/notes/m1-parser-validation.md`).
- **Zero structure errors** over 500 blocks / 5500 frames / 48.2M FADC hits;
  `sum(frames.n_fadc_hits)` equals the hit-table row count exactly.
- **Timing closes**: ECAL hit times span 0–65.53 µs, exactly the measured
  65.536 µs frame (65536 × 1 ns timestamp ticks; FADC ticks 4 ns).
- **Cabling consistent**: every ECAL/PCAL channel translates (0 untranslated);
  U/V/W hit counts balance within ~30% per sector.

## Findings

- **Calorimeter structure is visible** (`plots/phase1/ecal_occupancy.png`):
  smooth strip-occupancy shapes that differ by view (U peaks at low strips, V/W
  rise toward high strips) and repeat between sectors 1 and 4 — geometry, not noise.
- **Frames are never empty at hit level**: ~420 ECAL hits/frame noise floor;
  per-frame summed ECAL charge is a continuous distribution
  (q05=12.5k, q50=16.6k, q95=22.7k, q99=26.1k raw ADC). "Empty frames" in this
  data means "no signal above noise", nothing less.
- **Event finder works**: `evio6_file:finder=ecal` with threshold 25000 (≈q99)
  selects 16 of 1100 frames (1.5%) — the high-charge candidate frames.
  Bypass mode remains the default and stores everything.
- **rocids 29 and 84 are 91% of all FADC data** (43.9M of 48.2M hits) and their
  charge spectrum has a different shape (broad shoulder at 1000–2000 ADC) than
  ECAL/PCAL (`plots/phase1/charge_spectra.png`). They are NOT configured like the
  known ECAL crates. Stored as detector=UNKNOWN with raw roc/slot/channel kept.
- **DCRB false alarm resolved**: only 16 of 2.2M bitmask word-pairs are all-ones;
  drift-chamber counts are usable. Region-1 rocids (44/53) are 4–5× noisier than
  regions 2–3.

## Baseline performance (the number to beat)

Single thread, naive fread, parse-in-source, RNTuple write: **~90 frames/s
≈ 8 blocks/s ≈ 16 MB/s** input throughput (50-block smoke run, `run_smoke50.log`).

## Recommended next steps

1. Identify rocids 29/84 (ask Boyarinov; occupancy-correlation study can test the
   "second ECAL crate" hypothesis from `phase1_QUESTIONS.md` Q11).
2. Phase-II event finding: sub-frame time windows (the current finder selects whole
   frames); derive thresholds per detector from the recorded charge distributions.
3. Optimization loop (the program goal): reader variants (mmap, evio-6.2 library,
   io_uring), parallel parse via unfolder `Preprocess`, multithreaded RNTuple write —
   each measured against this baseline.
