# Performance tracking: how every optimization try gets measured

One line: run every try through scripts/run_perf.sh; it times the whole chain,
saves the log, appends to perf/history.csv; analysis/plot_perf.py redraws the
tries plot. Never quote throughput from an unrecorded run.

## The loop (repeat for each optimization step)
1. Change code, rebuild + reinstall:
   `cmake --build /data/evio-optim/build/jana4ml4fpga -j18 && cmake --install /data/evio-optim/build/jana4ml4fpga`
2. Measure:
   `bash scripts/run_perf.sh <label> "<what changed>" [extra -P params] -- <input files>`
   - label convention: short kebab-case, e.g. `mmap-reader`, `parse-in-preprocess-4t`.
   - quick comparisons: add `-Pjana:nevents=500` (57 s at baseline). Final numbers
     for a step: full file (no nevents), ~16 min at baseline.
3. Plot: `UV_CACHE_DIR=/data/evio-optim/uv-cache uv run python analysis/plot_perf.py`
   -> plots/perf/throughput_tries.png

## What gets recorded (perf/history.csv)
wall-clock of the entire jana process (open/parse/write/commit included),
frames/s, input MB/s (blocks x 1.9701 MB measured mean block size), FADC hits/s,
output size, threads, notes. Logs land in logs/perf/<label>.log.

## Comparability rules
- Same input for all tries of a comparison (file 00000; 500 blocks for quick, full
  for final). MB/s is the primary metric (frame content varies across the file).
- Record thread count; single- vs multi-thread tries are separate series.
- /data is btrfs on NVMe; first read of a file may be cold, repeats come from page
  cache (15 GB fits in RAM). For read-bound tries, state hot/cold in notes -
  baseline full-file run was effectively cold-ish (first full pass).

## Phase-1 baseline entries
- p1-baseline-50blk / p1-baseline-500blk / p1-baseline-full00000 - naive fread,
  parse-in-source, single thread, bypass finder, RNTuple write.
