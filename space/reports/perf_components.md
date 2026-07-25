# Per-component performance of the evio6_file chain (Phase-I baseline)

Date: 2026-07-25. Method: three differential 500-block runs on hot page cache
(scripts/run_component_analysis.sh) cross-checked against JANA2's built-in
per-arrow profiler tables (scripts/arrow_stats.py). History: perf/history.csv.
Plots: plots/perf/component_breakdown.png, plots/perf/throughput_tries.png.

## Full-file baseline (the reference number)

`p1-baseline-full00000`: 7892 blocks, 86792 frames, 15.5 GB in 881 s —
**98.5 frames/s, 17.6 MB/s**, single thread, bypass finder, zero structure errors.
One truncated tail block dropped (expected: DAQ writer cut off mid-block; see
notes/truncated-tail-block.md).

## Where the time goes (500 blocks, 1 thread)

| component | wall | share | ms/frame | evidence |
|---|---|---|---|---|
| file I/O (fread) | 0.7 s | 1.2% | 0.13 | comp-io-only (hot cache: 1.5 GB/s) |
| parse + unfold | 10.5 s | 18.4% | 1.91 | comp-parse-null − comp-io-only |
| RNTuple write | 45.8 s | 80.4% | 8.33 | comp-full-rntuple − comp-parse-null |

JANA per-arrow cross-check (comp-full-rntuple): `PhysicsEventTap` (the RNTuple
processor) is 84.8% of busy time at 8.67 ms/frame; `TimesliceSource` (read+parse)
15.2% at 17.1 ms/block; unfold/fold arrows are negligible (µs). The two methods
agree within a few percent.

**Conclusion: RNTuple writing dominates (~80%).** The chain writes ~88k rows per
frame one `Fill()` at a time into three ntuples on one thread. Read+parse alone
sustains 88 MB/s (5× the full chain); pure reading from cache 1.5 GB/s.

## Optimization order implied (Phase-II/optimization loop)

1. **RNTuple write path**: batch fills / RNTupleFillContext, larger clusters,
   cheaper compression (zstd level / none for tests), parallel writer contexts —
   biggest single lever (up to ~5× if write cost vanishes).
2. **Parse (1.9 ms/frame)**: second target; becomes the bottleneck once writing
   is fixed (upper bound then ~490 frames/s ≈ 88 MB/s single-thread).
3. **File I/O**: not a bottleneck on hot cache; measure cold-cache separately
   before optimizing the reader (first-read of 15 GB was part of the full-file
   baseline and did not change its rate vs the hot 500-block runs: 17.6 vs 17.3 MB/s).

## Profiler infrastructure notes

- JANA2's per-arrow table is printed at the end of EVERY run log - free
  per-component profiling; extract with `python3 scripts/arrow_stats.py <log>`.
- `janarate` plugin: **do not use for this chain** - it slowed processing 25×
  (3.9 Hz vs 96 Hz), so its rate-vs-time data measures itself, not the chain.
  Killed; measurement discarded.
- `jana-plot-utilization.py` (worker timeline) needs `-Pjana:loglevel=debug
  -Pjana:log:show_threadstamp=1`; useful later for multi-thread tries.
- Writer isolation knobs live in the plugin: `evio6_file:writer=null` (checksum
  walk, no output) and `evio6_file:parse=0` (pure I/O).

## Filtered chain — the reference load for the optimization phase (2026-07-25)

Same differential method, but with the chain in its production configuration:
coincidence finder on, RNTuple receiving only the selected ~4.3% of frames
(comp2-* rows in perf/history.csv; 500 blocks, hot cache, 1 thread).

| component | baseline (write all) | filtered (write 4.3%) |
|---|---|---|
| file I/O (fread) | 0.7 s (1%) | 0.7 s (7%) |
| parse + unfold (+finder) | 10.5 s (18%) | 9.5 s (**91%**) |
| RNTuple write | 45.8 s (80%) | 0.2 s (2%) |
| total (500 blocks) | 57.0 s | 10.4 s |

- The coincidence finder costs nothing measurable: parse+unfold+finder with a
  null writer (10.2 s) is within run-to-run variance of parse+unfold without the
  finder (11.2 s).
- Full-file filtered run: 15.5 GB in 163 s = 95.4 MB/s, 533 frames scanned/s.
- **Conclusion: in the realistic (filtered) chain the parser is 91% of the load.**
  The optimization phase attacks, in order: (1) the parser/unfold path
  (translation lookups, per-hit push_back, hit-struct fill), (2) parallelism
  (parse per block is embarrassingly parallel across timeslices), (3) reader
  variants - I/O only matters once parse is ~10x faster.
- Metrics note: perf/history.csv now records frames_scanned (chain speed) and
  frames written (selection-dependent) separately; input MB/s is the cross-try
  headline metric. Gray bars in throughput_tries.png = isolation runs.
