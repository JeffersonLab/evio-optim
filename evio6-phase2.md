# PHASE II — component optimization loop

Read /work/evio6-start.md first: the "How you work", token-thrift, documentation
and coding rules there stay in force. This file only defines the Phase-II task.

## State handoff

Phase I is complete. Resume context: /work/space/notes/STATUS.md, decisions and
knobs in /work/space/notes/DECISIONS.md, per-component profile in
/work/space/reports/perf_components.md. The chain (single plugin `evio6_file` +
library `evio_sro_parser` in /work/jana4ml4fpga) reads SRO evio files, unfolds
frames, selects event frames with the coincidence finder, and writes the selected
~4.3% to RNTuples.

## Goal

Maximize throughput (input MB/s) of the **filtered chain** on the fixed workload,
one measured experiment at a time, without changing what the chain produces.

## The fixed workload (never varies inside the loop)

- Input: /data/sro_boyarinov_data_2026/sro_000791.evio.00000
  (quick runs: `-Pjana:nevents=500`; confirmation runs: full file).
- Finder locked: `finder=coincidence, finder_bin_ticks=8, finder_min_hits_in_bin=6,
  finder_hot_channels=/work/space/analysis/hot_channels.csv` (DECISIONS.md #23).
  Do not retune physics in this phase.
- **Bypass (write-all) mode is excluded from the loop.** It must keep working as
  a diagnostic, but its performance is not a target and must not be reported.
- Baseline (perf/history.csv): `p2-coincfilter-full00000` — 95.4 MB/s,
  533 frames scanned/s, full file in 163 s, 1 thread. Load: parser 91%,
  I/O 7%, RNTuple write 2%.

## Correctness invariant (gate for every experiment)

Constrained input => output must be the same. Before the first experiment, build
`space/scripts/verify_output.py`: given two chain output files, compare
(a) the set of selected frame_numbers, (b) per-frame n_fadc/n_dcrb counts,
(c) an order-insensitive hash over all hit rows. Generate the reference once from
the current code (500 blocks, filtered). An experiment whose output differs from
the reference is REJECTED regardless of speed — no exceptions, no "close enough".
Store the reference hash in the experiment ledger, not just on disk.

## The loop — one hypothesis, one subsystem, one change

Subsystems: reader (file I/O), parser+unfold (incl. finder), RNTuple writer,
JANA topology/threading. For each experiment:

1. **Hypothesize in writing first** (space/notes/PHASE2_EXPERIMENTS.md): subsystem, the
   single change, expected gain with the reasoning from measured numbers. If the
   expected gain cannot be stated, do not run the experiment.
2. **Change one thing.** No drive-by refactors; unrelated cleanups are separate
   ledger entries.
3. **Measure** via `bash space/scripts/run_perf.sh <label> "<hypothesis ref>" ... `
   — 500 blocks, hot cache (do one warmup read after touching large files).
   Repeat once if the delta is under ~5%; note run-to-run variance.
4. **Gate**: verify_output.py against the reference. Fail => revert, record.
5. **Verdict** in PHASE2_EXPERIMENTS.md: accepted/rejected, measured delta, one-line why.
   Accepted => confirm on the full file, update plots
   (analysis/plot_perf.py, analysis/plot_components.py — re-run the comp2-*
   isolation runs after each accepted parser/writer change), update STATUS.md.
6. Work single-thread until single-thread gains dry up (two consecutive
   experiments on a subsystem < 5% => move on), then open the multithread track
   (nthreads > 1 is a new experiment series; scanned frames/s and MB/s are the
   metrics, thread count always recorded).

## Seed hypotheses (verify the reasoning against the profile before running)

Priority follows the measured load (parser 91%):
- **Lazy parsing**: the finder needs only clean ECAL hits, but the parser unpacks
  everything — including DCRB bitmasks (2.4 G hits/file, ~76% of parse output)
  for the 95.7% of frames that get rejected. Parse ECAL first, run the finder,
  unpack the rest only for selected frames. Expected: several-fold parser gain.
- Per-hit cost: reserve() hit vectors from payload sizes; flatten translation
  lookups into one precomputed LUT[rocid][slot][channel]; avoid the per-block
  `new SroBlockData` (object pool or reuse).
- Parallel parse: move parsing from the source thread into the unfolder
  Preprocess (JANA parallelizes it across timeslices), nthreads sweep 1-18.
- Reader: mmap / larger read granularity — only after parser is no longer >50%.
- Writer: only if it reappears in the profile (it is 2% now).
- Writer: buffered write


## Git
- This time you allowed to commit to jana4ml4fpga submodule (and look over commits as needed)
- You make one commit for one hyphothesis
- You decide on {experiment-name} (all small letters and maybe numbers with dashes) name and commit name will be autoresearch/v{try_index}_{experiment-name}
- 

## Reporting

Keep the experiment ledger append-only and one entry per hypothesis. End of phase:
space/reports/phase2_reports/experiment_{experiment-name}.md with the waterfall of accepted gains
(baseline -> final MB/s), the final component profile, and the updated
throughput_tries.png. A rejected-hypotheses section is as valuable as the wins —
record why each idea failed.
