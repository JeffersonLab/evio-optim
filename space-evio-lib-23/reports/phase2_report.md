# PHASE2 report — the performance framework and its baselines

One-line summary: the instrument exists and is frozen (8 workloads with
cross-validated flavor digests, five benches, a cell runner with cache
and residency protocol, FREEZE enforcement, --accept mode), the full
baseline matrix is in history.csv with per-class noise bands, and the
experiment iteration loop is measured at ~3 minutes — under the
10-minute directive (D22) with room to spare. One high-severity library
bug fell out of the baselines and was fixed (F30).

## Step 0

- Build pinned: `-DCMAKE_BUILD_TYPE=RelWithDebInfo` everywhere (the
  evio CMakeLists sets no default; ENVIRONMENT.md records the configure
  lines). history.csv carries a build_flags column; every row also
  names lib_git_sha and a dirty_sha of any uncommitted diff.
- Ceilings (perf/ceilings.md, 8 GiB probes, quiet machine):
  O_DIRECT read 4.2 GB/s @ 4 MiB blocks; buffered write through
  fdatasync 3.7 GB/s; cold buffered read 3.0 GB/s; hot page-cache read
  19.1 GB/s; memcpy 12.7 GB/s. Re-measured at PHASE3 Step 0.
- Profiling: perf is unavailable in this container (Q11); valgrind is
  present and callgrind on quick sets is the working fallback — used
  for this phase's orientation profile.
- Correctness gate at this tip: --full GREEN (289 entries), --selftest
  7/7 red, --tsan-mt 0 signatures on the empty baseline.

## Workloads (frozen; perf/workload_manifest.yaml)

| name | size | events | note |
|---|---|---|---|
| w-sro-full(+lz4) | 15.5 GB / 12.0 GB | 86 794 | frozen PHASE0 corpus file 00000 |
| w-sro-quick(+lz4) | 537 MB / 413 MB | 3 000 | prefix via make_prefix |
| w-small-full(+lz4) | 4.0 GB / 3.7 GB | ~2.3 M | gen_small, seed 20260830, 1-4 KB events, composite admixture, dictionary |
| w-small-quick(+lz4) | 401 MB / 289 MB | 229 594 | same seed (true prefix) |

Cross-checks at freeze time: each LZ4 variant's raw and parse digests
EQUAL its uncompressed twin's (logical equality across codecs), and
every flavor agrees on event counts. sha256 of every file is in the
manifest; FREEZE.manifest binds sources, protocol documents and
workloads (size+mtime per run; full hash at freeze/accept/PHASE3
Step 0).

## Baseline highlights (label=baseline in history.csv; quote only rows)

Reads (t1):

| cell | MB/s | fraction of ceiling |
|---|---|---|
| read_raw w-sro-full hot | 7 277 | 0.38 of hot-cache 19.1 GB/s |
| read_raw w-sro-full cold | 1 542 | 0.51 of cold 3.0 GB/s |
| read_parse w-sro-full hot | 1 187 | 0.06 of hot cache — CPU-bound |
| read_parse w-sro-full cold | 728 | 0.24 of cold disk |
| read_parse w-small-* hot | ~1 100 | small events cost the same per byte |
| read_compact w-sro-full hot | 117 000 spanned | metadata walk only |
| read_compact w-sro-full cold | 1 793 | page-fault bound |

Writes (post-F30 library, logical MB/s, file target incl. fdatasync):

| cell | MB/s | fraction of ceiling |
|---|---|---|
| write uncompressed t0 (w-sro-quick cycled to 15.5 GB) | 3 426 | 0.93 of buffered-write 3.7 GB/s |
| write LZ4 t0/t1 | ~605 | compression-bound |
| write LZ4 t2 / t4 | 1 113 / 1 958 | MT compression scales ~linearly |
| write buffer target t0 | 3 847 / 3 052 | serialization-only |
| copy quick (parse+rewrite) | 780-827 | the full-pipeline floor |

The headline for PHASE3: uncompressed writing already sits at 93% of
the disk ceiling — the wins there are LZ4 scaling and the parse path.
read_parse at 1.2 GB/s against a 19 GB/s cache ceiling is the single
largest gap (6%), and the orientation profile says why.

## Orientation profile (callgrind, quick sets; PHASE3 redoes properly)

- bench_read_parse (w-small-quick): excluding the bench's own digest
  (13%), the library budget is allocator traffic (malloc/free family
  ~27%), memcpy+memset (~17%), shared_ptr reference churn inside
  EventParser::parseStructure, per-structure header allocation
  (EventHeaderParser::createBankHeader) and string assigns. Object
  churn, not byte handling, dominates the parse path.
- bench_write t0 uncompressed (w-small-quick): digest 28%; of the
  rest, allocator family ~47% and memcpy ~21%. The write path is
  allocation-dominated too.

## Variance and the iteration loop

Per-class noise bands: perf/noise_bands.md (hot quick ST reads 10%,
hot full 6%, cold full 12%, write-file 6%, details and caveats there).
Digest overhead, measured digest-on vs digest-off: raw 12-35%, parse
6-14%, compact 5-17% — re-measured at PHASE3 Step 0 and before final
ceiling-fraction claims.

The D22 iteration loop is measured: bench_quick.sh (16 quick cells,
5 repeats) = 41 s wall; with run_gate.sh --quick (~2 min) an
experiment iteration decides keep/kill in ~3 minutes. The full matrix
(~50 min — dominated by 15.5 GB cells and cold-cache orchestration),
--full gate and --accept run only at ACCEPT time.

Quick-vs-full tracking (configuration delta, LZ4-vs-uncompressed
read): direction tracks on every pair; magnitude is amplified on quick
cells for CPU-bound deltas (e.g. raw hot: quick 4.6x vs full 2.3x —
full hot cells mix in page-cache bandwidth). PHASE3's first accepted
experiment re-verifies tracking on its own delta, as required.

Startup: <1 ms for every bench (total_s − wall_s on a 872-byte input);
reported, never subtracted.

Acceptance: `run_bench.sh --accept` proven end-to-end — it caught a
real instrument defect on first run (bench_copy dropped the source's
dictionary, so the output CONTENT digest could not match; every event
was identical). Fixed; all four accept copies are content-identical.
The baseline copy rows predate the dictionary carry-over; the timing
difference is one extra record per multi-hundred-MB file — nil.

## Figures (plots/)

- `bench_baseline.png` — the full baseline matrix, one panel per bench.
- `ceiling_fractions.png` — every read/write cell as a fraction of its
  hardware ceiling (the 93%-of-disk uncompressed write and the 6%
  parse gap are visible at a glance).
- `write_scaling.png` — LZ4 write MB/s vs compression threads,
  EventWriter and WriterMT.
- `hot_cold.png` — full-workload reads across cache states (log scale;
  read_compact plots logical bytes spanned).

## Findings

F30 — EventWriter MT-compression writes double-release ring items and
crash within ~100 MB (full entry: reports/phase2_findings.md). Found
by the write baselines; fixed under the D19/D23 delegation (commit
bbe1742d) because a writer that crashes at 2 threads invalidates the
MT baselines and PHASE3's MT track. Pre-fix write rows in history.csv
carry the older lib_git_sha and are superseded by the bbe1742d rows.

## What PHASE3 may rely on

- Ruler: FREEZE.manifest (16 text files + 8 workloads) + the
  correctness net. run_bench.py refuses on any mismatch.
- Loop: D22 — bench_quick.sh per iteration; full matrix + --accept +
  --full at ACCEPT only; one named full cell allowed in iteration when
  the effect only exists at scale.
- Noise bands: perf/noise_bands.md, re-measured on baseline adoption
  and after ~30% cumulative gain per bench.
- Plot: scripts/plot_bench.py (baseline matrix at
  plots/bench_baseline.png; --progression for the PHASE3 waterfall).
