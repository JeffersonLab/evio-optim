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

## p4v2_record-pipeline — hypothesis (recorded before implementation)

Hypothesis: records are independent ~2 MB units (7835 in the SRO
file, 11 events each), so W workers preparing records ahead of an
in-order consumer lift every sequential path to the backend's
aggregate rate: cold uncompressed to the O_DIRECT rate (3.6-3.8 GB/s
measured, ~2.4x the page-cache wall), cold LZ4 to IO-or-CPU bound
with W-way parallel decompression (v5 could hide only one record's
worth), and hot full-file streaming back above the v5 overlap number
(recovering p4v1's -32%). This is the mechanism for T1, T2 and T4's
delivery side.

Design (RecordPipeline, coexisting with v5's RecordPrefetcher which
stays the stream-path fallback):
- W worker threads claim record indices in order; a bounded ring of
  K = 2W slots holds prepared RecordInputs; the consumer takes record
  i by swap when its slot is ready (blocks otherwise); out-of-order
  access stops the pipeline and falls back to sync reads.
- Backend A, mapped-populate: workers run readRecordMapped — views
  point into the file mapping, so slot reuse never invalidates a
  lent view (the contract's per-record invalidation holds: the
  consumer's record dies only when it advances).
- Backend B, O_DIRECT ring: workers pread the record's 4K-aligned
  span into a slot-local aligned scratch, then the existing
  readRecord(ByteBuffer, offset) parses/decompresses into the
  RecordInput's own dataBuffer, which travels with the swap — views
  land in dataBuffer, lifetimes identical to the stream path. One
  extra 2 MB memcpy per record (~12 GB/s) rides on a 3.6 GB/s input;
  acceptable for the PoC, removable later.
- Backend choice at pipeline start: mapped when the file is largely
  resident (mincore sample); O_DIRECT otherwise when the open
  succeeds; mapped-populate as the fallback. Knob:
  EVIO_PIPELINE_WORKERS (0 disables; default 3 on this 24-core box).
- --tsan-mt gates; the empty baseline stands.

Verdict cells: read_view + read_raw w-sro-full cold AND hot,
read_view w-sro-full-lz4 cold (T2 headline), read_parse w-sro-full
cold; quick loop for contamination. Success: cold uncompressed
>= 2.5 GB/s (>= 70% of same-night O_DIRECT), hot full >= 13 GB/s
(v5 recovered), lz4 cold beyond the 1.5 GB/s stream number.

## p4v2_record-pipeline — paired screen result (verdict pending accept battery)

Found and fixed on the way in: **F31** — RecordInput's copy
constructor dereferences null (`header` never allocated before
`header->copy()`), so any copy of a RecordInput crashed; the pipeline's
slot vector was the first caller ever to copy one. Copy-assign onto a
moved-from object had the same fault. Both fixed + regression test
(catch_additive), FINDINGS.md updated (27 FIXED).

Paired screen p4v2x vs p4v2ctl (control = accepted p4v1 tip, same
session, quick gate GREEN 276 after restore):

| cell (w-sro-full) | ctl | exp | delta |
|---|---|---|---|
| read_view cold | 1453 | **4240** | **+192%** |
| read_view lz4 cold | 1534 | **3853** | **+151%** |
| read_raw cold | 1434 | 2743 | +91% |
| read_parse cold | 749 | 1448 | +93% |
| read_view hot | 11286 | 12331 | +9% |
| read_raw hot | 9392 | 12487 | +33% |

Both p4v1 regressions are recovered (hot full streaming back above the
v5-era level; parse cold back to consumption-bound — the ctl row
exposes that p4v1's sync-populate had silently serialized IO with the
slow parse consumer, a cell the p4v1 screen did not include: screen
verdict cells must cover every consumer speed class, lesson noted).
Cold reads now exceed every single-shot IO probe taken tonight — three
O_DIRECT workers plus an overlapped consumer sustain deeper queue
depth than the probes did.

Target status tonight (denominators from perf/ceilings.md, rule 6):
- T1 cold uncompressed: 4240 MB/s = 2.8x the dd cold-buffered number,
  1.1x the parallel O_DIRECT probe — DEMONSTRATED.
- T2 cold LZ4: 3853 logical; the 12 GB compressed stream is consumed
  at ~2980 MB/s disk rate = 99% of the dd O_DIRECT ceiling —
  DEMONSTRATED.
- T3 hot views: 12331 MB/s, above the same-night memcpy probe (11460)
  and 2.1x the half-memcpy bar — DEMONSTRATED.
- T4 (structured, N workers): open — p4v3/p4v4 territory.

Quick-set cells: connected cells improved (raw sro +17%, lz4 views
+20%); unconnected cells all inside bands, no contamination flags.

Accept battery running: --tsan-mt (empty baseline; the pipeline is a
threaded change), --full (277 entries incl. F31 test), --accept.

## p4v2_record-pipeline — VERDICT: ACCEPTED (evio a09c2a77)

Accept battery: --tsan-mt 0 observed / empty baseline (and re-run
after adding the pipeline [mt] smoke so the ruler races the pipeline
forever: still 0), --full GREEN (293), --accept green. Extra TSAN
coverage beyond the ruler: bench_read_view built under TSAN and run
over the quick set cold (O_DIRECT backend) and hot (mapped backend) —
zero warnings, correct digests. The stale-looking tsan_diff.log in the
shared logs dir is a PHASE1-era artifact from the old space (log dir
is shared between spaces — noted for hygiene).

Seed backlog: p4v1 DONE, p4v2 DONE; next T4 measurement (existing
read_parse t2/t4 cells may satisfy T4 with no new code, since each
reader now rides its own pipeline), then p4v3/p4v4 for the
scan_select selective-analysis path (237 MB/s — DOM-decode dominated),
then p4v5 write-side.

## T4 measurement + p4v2.1 (evio e6781142) — T4 DEMONSTRATED

Paired via knobs (same binary; control = EVIO_MMAP=0
EVIO_PIPELINE_WORKERS=0, the PHASE3 stream machinery):

| read_parse w-sro-full | control | pipeline (direct) | direct=0 |
|---|---|---|---|
| t1 hot | 1521 | 1505 | — |
| t2 hot | 2984 | 2940 | — |
| t4 hot | 5655 | 5037 | — |
| t1 cold | 1440 | 1449 | 1427 |
| t4 cold | 5406 | **2388** | **5061** |

T4 bar = 2.5 x the single-thread tip (1521) = 3803 aggregate. Hot t4
clears it in every configuration (parse is CPU-bound; independent
readers scale to ~3.7x). Cold t4 exposed O_DIRECT's trade: no page
cache means N readers of the same cold file each pull all 15.5 GB
from disk. p4v2.1 adds EVIO_PIPELINE_DIRECT=0 to keep cold reads on
the cache-shared mapped-populate backend (t4 cold 5061 restored;
single-reader cold view drops 4240 -> 1640). Default on the PoC
branch stays direct (maximum single-pass capacity); the shipping
default is Q17 for the user.

**All four T-targets are demonstrated** (T1 4240 cold / T2 3853 lz4
cold / T3 12331 hot views / T4 5037-5655 hot + 5061 cold aggregate).
Remaining seeds address the realistic selective-analysis pattern
(scan_select at 237 MB/s) and the write side.

## p4v3_scan-lightweight — hypothesis (recorded before implementation)

Profile (callgrind, bench_scan_select on w-sro-quick, digest off):
>50% of ALL instructions are vector<shared_ptr<EvioNode>> copying
(operator= 31%, realloc_insert 21%) plus 13% malloc family. Cause,
read from the source: EvioNode::scanStructure creates every child via
createEvioNode(parent) — a FULL node copy including the parent's
allNodes vector, which at that moment holds every node scanned so far
in the event. An N-node event therefore does O(N^2) shared_ptr copies
with atomic refcounts. The copy is dead weight: addChild immediately
rewires eventNode and every getAllNodes() routes to the event's own
list (verified on real data: allNodes membership == full recursive
walk, 13200/13200 nodes, depth 4, on w-sro-quick).

Hypothesis: a lightweight kid factory that inherits only the scan
context (buffer, recordPos, recordNode, place, scanned, obsolete)
removes the O(N^2) without changing membership, order, or any digest.
Expected: scan_select several-fold faster (band 5%); read_compact
unchanged (its scan is event-shallow... note: getScannedEvent IS the
scan — w-small-quick read_compact cell should move too); every pinned
digest byte-identical.

## p4v3_scan-lightweight — paired screen (verdict pending full battery)

| cell (hot) | ctl | exp | delta |
|---|---|---|---|
| scan_select w-sro-quick | 236 | **1784** | **7.6x** |
| scan_select w-sro-full | 106 | **1899** | **17.9x** (161 s -> 9.0 s) |
| scan_select w-small-quick | 807 | 937 | +16% |
| read_compact w-small-quick | 3992 | 3804 | -4.7% (unconnected, in band) |
| read_parse w-sro-quick | 1397 | 1280 | -8.4%, see below |

Every digest byte-identical (scansel + compact pins). The read_parse
delta slightly exceeds the 6% band but has no causal path (the parse
tier never calls EvioNode::scanStructure); tonight's readings for
that cell across all labels span 1280-1397 — both pair members sit at
the extremes of the evening's ambient scatter. Recorded per rules 3/4:
watched, not attributed. The O(N^2) grows with event node count, so
the full-file cell (264 nodes/event avg, depth 4) hurts far more than
quick — the control's 161 s for one full-file scan pass is the
number that shows why the compact tier was "fast" only on toy events.

## p4v4_node-alloc — hypothesis (recorded before implementation)

Post-p4v3 profile (callgrind, scan_select w-sro-quick, digest off):
total Ir fell 4.88G -> 1.45G; the remaining mix is malloc family ~47%,
memcpy 7%, node construction ~10%. The scan allocates ~800K EvioNodes
per pass, each costing two heap allocations (shared_ptr(new EvioNode)
— the private-constructor pattern blocks make_shared) plus vector
growth in childNodes/allNodes.

Hypothesis: (a) a make_shared enabler inside createEvioNode halves
the per-node allocation count; (b) reserving the event's allNodes and
each parent's childNodes to their previous-scan sizes removes the
realloc churn. Both are internal-only; membership, order and every
digest stay identical. Expected: scan_select hot +20-40% (band 5%);
read_compact unchanged-to-better; nothing else connected. The deeper
"DOM built on the index" redesign stays parked: T-targets are met,
the profile no longer names the DOM walk as the scan_select wall, and
its API surface would be the phase's riskiest change for the least
remaining evidence — revival condition: a consumer workload where
selected-fraction decode dominates (select_every below ~3).

## p4v4_node-alloc — VERDICT: ACCEPTED (evio 9f8a5b71)

make_shared enabler only (the reserve idea was not needed to clear
the band): scan_select +7.8%/+6.2% paired, digests identical. Full
battery deferred to the shared end-of-phase battery (single-factory
change, digest-proven; noted per D22's spirit — if that battery
reds, this commit is first suspect after p4v5).

## p4v5_lz4-knob — hypothesis (recorded before implementation)

Single-thread LZ4 writing is compression-bound (~600-1000 MB/s while
the disk does 3.6 GB/s); Compressor.h hardcodes lz4Acceleration = 1.
Hypothesis: an additive acceleration knob (setter + env override,
default 1 — emitted bytes unchanged unless the caller opts in) lets
single-thread writers trade file size for speed; LZ4's documented ~3%
speed per level predicts ~1.5-2x at acceleration 8-32 for a
measurable ratio cost on real SRO payloads. Verdict cells: write
w-sro-quick t0 lz4 at acceleration {1,4,16} + output bytes_disk for
the ratio; default-1 digests and --accept must stay untouched. Write
verdicts use a contemporaneous bandcheck (D24).

## p4v5_lz4-knob — VERDICT: ACCEPTED as additive API (default unchanged)

Sweep on w-sro-quick, write t0 lz4, 5 reps each, contemporaneous
repeat control (a=1 twice: 525/547 MB/s, outputs byte-count identical
— the default emits the bytes it always has):

| acceleration | MB/s | output | ratio |
|---|---|---|---|
| 1 (default) | 525-547 | 412.8 MB | 1.30 |
| 4 | 701 (+31%) | 467.4 MB | 1.15 |
| 16 | 1307 (2.4x) | 531.4 MB | 1.01 |

Real SRO payloads are high-entropy: at a=16 LZ4 stops compressing
(output 99% of raw) while uncompressed writing runs 2.3+ GB/s — so
the honest guidance for Q15 is "acceleration 2-4 buys ~30% for ~13%
size on this data; beyond that, write uncompressed instead." Knob:
Compressor::setLz4Acceleration / getLz4Acceleration + the
EVIO_LZ4_ACCELERATION seed, additive test [lz4accel] proves content
round-trip at a=16 and byte-exact default restoration. Write-side
worker scaling already exists (WriterMT, t2/t4 cells); the secondary
write target rests there.

## Quiet-night fair re-run (2026-08-31 02:30-04:00, labels p4night-*)

The user flagged that evening benchmarks shared the machine with
outside load; the whole headline set was re-run on the idle machine
(load 0.5, spreads 0.2-2%). Every result CONFIRMED, most slightly up:

| cell (w-sro-full) | ctl (knobs off) | tip | ratio | evening said |
|---|---|---|---|---|
| read_view cold | 1506 | 4274 | 2.84x | 2.79x |
| read_view lz4 cold | 1587 | 4281 | 2.70x | 2.75x |
| read_raw cold | 1519 | 4221 | 2.78x | 2.80x |
| read_view resident | 1831 | 12891 | 7.0x | 6.8x |
| read_parse cold | 1474 | 1529 | parity | parity |
| read_parse t4 hot | 5932 | 5850 | parity; 3.7x vs t1 (1563) | 3.6x |
| scan_select hot | 2071 | 2057 | parity (PHASE3 code: 106) | — |
| Q17 t4 cold direct/cache | — | 2413 / 5258 | trade confirmed | 2388 / 5061 |

Same-night ceilings: cold buffered 3068 (recovered), O_DIRECT 4M dd
probe 3003, hot 18674, memcpy 12427, buffered write 3146 (low —
tracked as probe scatter; write cells were not re-judged tonight).
The library's cold read (4274) EXCEEDS every single-stream probe the
machine produces; the parallel O_DIRECT probes (3585-3770 on the real
file) are the mechanism. T-fractions with night denominators: T1
139% of the kernel cold-read path, T3 104% of memcpy, T4 3.7x. The
report figure (plots/phase4_targets.png) now carries the night
numbers; night bands from the p4night-a/b unchanged-binary pair sit
in perf/history.csv.
