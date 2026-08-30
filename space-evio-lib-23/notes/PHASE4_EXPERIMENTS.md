# PHASE4 experiment ledger — maximum-capacity proof of concept

Conventions: PHASE3 ledger rules plus the D26 measurement rules
(same-session paired controls, pooled verdicts, contamination checks,
10-minute iterations, hypothesis recorded BEFORE implementation).
Experiment commits: `autoresearch/p4v<try>_<name>`. Branch
ai/phase4-maxcap in both repos (evio from 1365363c, /work from
b5db050). Targets T1-T4 in /work/evio-lib-phase4.md; architecture and
the borrowed-view validity contract in reports/phase4_architecture.md.

## Step 0 record (2026-08-30)

- Resume cross-check: --selftest 7/7 red, --quick GREEN (273),
  bench_quick paired series p4step0a/p4step0b on the untouched tip
  binary — both recorded before any working-tree change.
- Ceilings re-measured (rule 6). Two runs DISCARDED as contaminated
  (hot probe read 1.67 GB/s: the page cache held ~40 GB of benchmark
  files and MGLRU evicted the probe's own pages mid-read — mincore
  0.67 after a full pass). After normalizing the cache: hot 18.28,
  memcpy 11.46, buffered write 3.66, O_DIRECT 4M read 3.00 GB/s.
- REAL drift, recorded in perf/ceilings.md: cold buffered read
  2.93 -> 1.53 GB/s (3x reproduced) while O_DIRECT holds 3.00. The
  kernel single-thread buffered-read path is tonight's cold
  bottleneck, not the device. T1 fractions will be quoted against
  both same-day numbers.
- v3_read_borrow.patch revived as the additive foundation (applies
  clean minus an obsolete CMake hunk — the additive-wiring glob
  superseded it). New additive tests (3, tag [borrow]) pass; ledger
  entries appended to gate_additive.yaml.
- New frozen instruments: bench_read_view (tier-1 view streaming,
  digest flavor = digest_raw so every run re-proves view/copy byte
  identity) and bench_scan_select (structural scan of every event +
  DOM decode of every 10th, new flavor digest_scansel, uncompressed
  workloads only). bench_quick.sh extended with 6 view cells.
- Instrument observation RETRACTED (a lesson kept openly): a one-shot
  smoke run showed the view path "3.7x slower than the copy path"
  (0.414 vs 0.113 s) and was nearly pre-registered as p4v1's first
  target — but the workloads had just been fadvise-dropped for the
  ceilings re-measure, so the view run read COLD against the copy
  run's warm cache. The proper paired series (p4step0c/d, protocol
  cache setup) shows read_view at 4.4-4.7 GB/s on w-sro-quick hot —
  AT the owned-copy rate. Rule 3 applies to instrument smoke tests
  too: never compare cells with unequal cache setup.
- Bands established from the unchanged-binary pair p4step0c/p4step0d:
  read_view hot within-cell spreads 0.05-0.14, between-series deltas
  3-6% -> provisional band 14% (largest within-cell spread governs);
  scan_select spreads 0.02-0.03, between-series 0% -> band 5%.
  Recorded in perf/noise_bands.md.

## Seed backlog status

| seed | state |
|---|---|
| p4v1 mmap envelope + borrowed views | next — hypothesis below |
| p4v2 record-parallel pipeline | queued |
| p4v3 structural tier over views | queued |
| p4v4 DOM on the index | queued |
| p4v5 write workers + LZ4 knob | queued (secondary) |

## p4v1_view-envelope — hypothesis (recorded before implementation)

Hypothesis: the envelope tier can deliver borrowed event views at the
device's sequential rate. What prevents it today is the file input
path: the kernel buffered-read copy, tonight measured at HALF the
O_DIRECT rate (1.53 vs 3.00 GB/s) — the same 1.5 GB/s wall the
evio-optim ledger broke with mmap. (The accessors themselves are NOT
a wall: the paired p4step0 series shows the view path already at the
owned-copy rate hot; the copy it saves is small per event.)

Plan, in order, each screened by the D22 loop:
1. mmap file input with MADV_SEQUENTIAL for uncompressed files:
   RecordInput wraps mapped memory instead of read()-ing into a
   buffer; owned-copy API unaffected (copies come from the mapping).
   Expected: cold read_view on w-sro-full approaches the O_DIRECT
   ceiling; T1 judged here. Fallback knob to read() retained — v4's
   negative result (WILLNEED hurt) demands the paired cold proof, not
   an argument.
2. If mmap wins cold, wire the compact reader's file mode to the same
   mapping (it already mmaps since F19 — unify, don't duplicate).

Verdict cells: read_view w-sro-full cold + hot (step 1 headline,
quick cells for the iteration screen), plus contamination watch on
read_raw and read_parse cells, which must not regress beyond band.
