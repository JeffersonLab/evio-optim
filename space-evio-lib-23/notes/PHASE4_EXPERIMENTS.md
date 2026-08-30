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

## p4v1_view-envelope — iteration log (2026-08-30/31 night)

Implementation: Reader::FileMapping (RAII mmap, env knob EVIO_MMAP=0
to disable), RecordInput::readRecordMapped (view mode for uncompressed
records with an index array — only index + user header are copied;
event bytes lent from the mapping; compressed/gzip/no-index records
take the owned path sourced from the mapping; every length
bounds-checked against the mapping so malformed files throw instead of
faulting), eventBase() switch inside the four event accessors, and the
Q14 decode-ahead knob (EVIO_DECODE_AHEAD=0).

Diagnostic sequence on the cold 15.5 GB uncompressed headline cell
(manual one-shots, not history rows; each verified digest
7ef8dc5029871d8b — the pinned raw digest):

1. First form (MADV_SEQUENTIAL + per-record WILLNEED window ahead):
   753 MB/s — HALF the stream path (1504 same-night). Decode-ahead
   off: 732 — not the worker.
2. Standalone probe (scratchpad/mmap_probe*.c) on 2 GiB cold slices:
   plain fault walk 1433, SEQUENTIAL 1307, WILLNEED variants
   1510-1540, POPULATE_READ windows 1542, pread 1414 MB/s. The kernel
   can do it; the library combination could not.
3. Toggle matrix in the library: MADV_SEQUENTIAL alone was the
   poison (with 20.9-21.2 s; without 13.4-13.5 s); the WILLNEED
   window was a no-op both ways. Both removed. (v4's negative
   result generalizes: EVERY advisory-hint experiment on this stack
   has lost to the kernel's defaults except POPULATE_READ, which is
   not a hint but a batched fault.)
4. MADV_POPULATE_READ over each record's extent inside
   readRecordMapped: sync cold 10.6 s (1467 MB/s = stream rate);
   worker+populate 14.6 s — the worker ADDS 40% cold because a
   populated uncompressed record leaves it nothing to hide. Policy:
   decode-ahead engages on the stream path only.
5. LZ4 through the mapped worker: 18.4 s vs 10.1 stream — populate
   gives no kernel readahead, so the device idles during every
   decompression. Policy: preferStream — first compressed record in
   a mapped file switches the Reader to the stream+worker path (v5
   exactly); uncompressed records keep views.

Form under paired screen (labels p4v1x4 vs p4v1ctl): mapped populate
sync for uncompressed, stream+v5 for compressed, EVIO_MMAP/
EVIO_DECODE_AHEAD knobs. Earlier labels p4v1x/x2/x3 are superseded
iteration rows (intermediate builds), excluded from verdicts.

## p4v1_view-envelope — VERDICT: ACCEPTED as the envelope base (evio 5c6791a7)

Paired screen p4v1x4 vs p4v1ctl (same session, back to back; quick
gate GREEN 276 after restore):

| cell | ctl | exp | delta | call |
|---|---|---|---|---|
| read_view w-sro-quick hot | 4006 | 7633 | +91% | far beyond 14% band |
| read_view w-small-quick hot | 4271 | 9289 | +117% | far beyond band |
| read_view w-sro-full cold | 1514 | 1442 | -5% | inside 12% band |
| read_view w-sro-full hot | 13292 | 9074 | **-32%** | REGRESSION, documented |
| read_raw w-sro-full cold | 1515 | 1369 | -10% | at band edge |
| read_parse quick cells (4) | — | — | -2..+7% | in/at band, positive lean |

The -32%: one thread faulting+digesting a fully cached 15.5 GB file
cannot match v5's two-thread read+digest overlap. Carried openly as
p4v1's cost; p4v2 (parallel population workers with in-order
delivery) is the in-phase fix, EVIO_MMAP=0 the user escape hatch.
Should p4v2 fail to recover it, the default flips to stream and
mapped mode becomes opt-in — noted for the final report.

Ambient-noise caveat (rule 3): several causally-unconnected cells
(write t0, compact small-quick, lz4 view cells) moved 10-25% in BOTH
directions across the pair — the host carried outside load all night
(load ~1.7). The verdict cells above move 2-10x further than that
ambient scatter; smaller deltas tonight are not evidence.

## The IO landscape (probes, 2026-08-31 night — reshapes p4v2)

Parallel scaling on the real 15.5 GB corpus file, cold, interleaved
32 MB chunks (scratchpad io_probe4.c / mmap_probe3.c):

| path | t1 | t2 | t4 | t8 |
|---|---|---|---|---|
| POPULATE_READ (page cache) | 1440 | 1902 | 2085 | 1984 |
| buffered pread (page cache) | 1467 | 2005 | 2230 | 2152 |
| **O_DIRECT pread 4M** | **3585** | **3770** | 3693 | 2652 |

The page cache IS tonight's cold wall: every buffered flavor caps at
~1.5 GB/s single / ~2.2 parallel, while O_DIRECT reads the same file
at 3.6-3.8 — above even the dd O_DIRECT ceiling probe (3.0, on a
freshly written scratch file). Consequence for p4v2: the record
pipeline gets two backends — mapped populate workers (hot/warm files,
zero-copy views from the mapping) and an O_DIRECT aligned-ring reader
(cold files, views into ring-owned record buffers under the same
validity contract), with a residency probe at open choosing. T1
against the device rate means O_DIRECT; against the dd buffered
number it is already met (94-99%), which says the prompt's T1
denominator went soft with tonight's drift — the report will show
both, per rule 6.
