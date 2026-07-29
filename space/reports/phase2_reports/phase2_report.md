# Phase II report — component optimization of the filtered evio6 chain

Date: 2026-07-25. Task: /work/evio6-phase2.md. Ledger (all hypotheses, gates,
verdicts): notes/PHASE2_EXPERIMENTS.md. History: perf/history.csv. Plots:
plots/perf/phase2_progression.png, throughput_tries.png.

## Done criterion & result

SSD (xfs on nvme1n1p1): 4.4 GB/s O_DIRECT sequential read, 3.7 GB/s write,
3.0 GB/s cold buffered read (the kernel readahead path), measured with dd.

Final chain on the full 15.5 GB file (same output as the phase-1 baseline
under the correctness gate, 3890 selected frames):

| cache state | wall | throughput | vs ceiling |
|---|---|---|---|
| cold (fadvise DONTNEED) | 5.2 s | **3.0 GB/s** | 100% of the buffered-read path, 68% of O_DIRECT |
| hot page cache | 3.7 s | **4.2 GB/s** | 96% of the O_DIRECT read ceiling |

31x (cold) / 44x (hot) over the 95.4 MB/s phase-1 filtered baseline. Cold runs
are I/O-bound (identical to cold dd), hot runs compute-bound at 20 threads.

## Production configuration

/data/evio-optim/build/install/bin/jana4ml4fpga -Pplugins=evio6_file \
  -Pnthreads=20 -Pevio6_file:reader=mmap -Pevio6_file:lazy_parse=1 \
  -Pevio6_file:compression=501 -Pevio6_file:finder=coincidence \
  -Pevio6_file:finder_bin_ticks=8 -Pevio6_file:finder_min_hits_in_bin=6 \
  -Pevio6_file:finder_hot_channels=/work/space/analysis/hot_channels.csv \
  -Pevio6_file:output_file=<out.root> <input.evio.NNNNN>

## Accepted experiments (waterfall, full-file MB/s)

| # | change | MB/s | wall |
|---|---|---|---|
| baseline | eager parse, serial writer, 1 thread | 95 | 163 s |
| v1 lazy-parse | decode only ECAL up front; defer non-ECAL ROC banks, decode per selected frame | 343 | 45 s |
| v2 writer-compression | expose evio6_file:compression; zstd-1 | 417 | 37 s |
| v4 pipeline-overlap | nthreads=4 (no code change): writer tap overlaps source | 580 | 27 s |
| v5 parallel-writer | RNTupleParallelWriter, per-thread fill contexts, commits under file mutex | 1658 | 9.4 s |
| v6 parallel-parse | lazy parse moved to unfolder Preprocess (parallel map arrow) | 1752 | 8.9 s |
| v7 parallel-deferred-decode | EnsureDecoded in the consuming processor (parallel), Unfold = finder only | 2412 | 6.4 s |
| v8 mmap-reader | zero-copy mapped input; blocks pin the mapping via shared_ptr | 4206 hot / 2983 cold | 3.7 / 5.2 s |

## Rejected hypotheses (as valuable as the wins)

- **v3 mmap-reader (first attempt)**: no gain — exposed that the measured
  "I/O 0.7 s" component was actually ~0.65 s of process startup (JANA + ROOT
  dlopen); hot-cache fread costs ~0.03 s / 500 blocks. Methodology fixed
  (component plots relabeled "startup + file I/O"); the same code, resurrected
  as v8 after v5-v7 made the source the true wall, was the biggest reader win.
  Lesson: a rejected change can be right later - the premise, not the code,
  was wrong.

## Final load distribution (arrow table, v8 hot, nthreads=16 run)

- TimesliceSource (mmap header walk): 0.1 s busy - negligible.
- TimesliceMap1 (parallel lazy parse): 4.6 s busy across threads.
- TimesliceUnfold (sequential finder + bookkeeping): 2.6 s - the remaining
  serial component, ~40% headroom before it walls at ~6 GB/s.
- PhysicsEventMap2 (parallel deferred decode + RNTuple fill): 48 s busy
  across threads - the compute bulk, scales with cores.

## Correctness

Every experiment gated with scripts/verify_output.py against the phase-start
reference (235 frames / 2 064 003 fadc / 6 530 147 dcrb hits, 500 blocks):
selected frame set, per-frame counts, order-insensitive hit hash - all
IDENTICAL at every accepted step. Full-file runs additionally matched the
eager baseline's 3890 frames and exact hit totals.

## Open

- phase2_QUESTIONS.md Q1 (vector-column schema) - likely unnecessary now:
  the writer scales across threads and cold runs are disk-bound.
- Cold-cache gap to O_DIRECT (3.0 vs 4.4 GB/s) is kernel readahead policy;
  closing it would need O_DIRECT + own double-buffering in the reader.
  Only worth it if the test stand must exceed 3 GB/s per file stream.
- rocids 29/84 identity still unknown (from Phase I).
