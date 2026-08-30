# PHASE3 report — the measured optimization loop

One-line summary: five experiments (two ACCEPTED, three REJECTED with
recorded ceilings), all under the frozen PHASE1 net and the PHASE2
instrument; the headline path — parsing the compressed 15.5 GB SRO
workload — gained +51% hot and +81% cold, hot uncompressed record
reading gained +84%, and every verdict rests on paired same-hour
controls after the loop itself uncovered (and codified rules against)
machine-state drift.

Branch: `ai/phase3-optimize` in both repositories. Iteration loop per
D22: run_gate.sh --quick + bench_quick.sh ≈ 3 minutes; full battery
(--full, --accept, --tsan-mt, matrix cells) only at accept time.

## The waterfall (baseline label → final label, full matrix at the tip)

| cell | baseline | final | delta |
|---|---|---|---|
| read_parse w-sro-full-lz4 hot | 970 | 1 461 | **+50.6%** |
| read_parse w-sro-full-lz4 cold | 705 | 1 275 | **+81.0%** |
| read_parse w-sro-full hot | 1 187 | 1 404 | +18.2% |
| read_parse w-sro-full cold | 728 | 1 386 | **+90.5%** |
| read_parse w-small-full-lz4 cold | 738 | 1 186 | +60.5% |
| read_parse quick hot (4 cells) | 717–1 119 | 1 160–1 342 | +8…+80% |
| read_raw w-sro-full hot | 7 277 | 13 398 | **+84.1%** |
| read_raw w-sro-quick-lz4 hot | 1 227* | 2 246 | +83%* |
| copy w-sro-full hot | 483 | 672 | +39.2% |

\* the 1 227 baseline row was itself an outlier (drift-era); the
paired v5 measurement puts this cell's true gain near +3%.

Drift annotations (per D24/D25; the paired per-experiment deltas are
the accepted-science numbers): write cells read −5…−15% in this table
and cold w-small raw −20…−30% — both are documented machine-state
drift over the 12-hour session (paired same-hour measurements show
write deltas within noise and v5's cold w-small effect at +11%). MT
raw quick cells read −17…−37%; the paired check attributes −14…−18%
to v5 (prefetcher threads of N parallel readers compete for memory
bandwidth — inside the 30% raw-MT band) and the rest to drift.

## End to end on the real data (paired, one session, labels e2e-*)

Library exactly as it stood before v1 vs the current tip, on the
converted Boyarinov SRO file and its LZ4 variant — the numbers a user
sees from one EvioReader loop, single thread:

| common case | before | now | gain |
|---|---|---|---|
| Full parse, 15.5 GB SRO, cold disk | 629 MB/s | 1 358 MB/s | **+116% (2.2x)** |
| Full parse, LZ4 SRO, cold disk | 674 | 1 343 | **+99% (2.0x)** |
| Full parse, LZ4 SRO, partly cached | 580 | 1 364 | **+135% (2.4x)** |
| Full parse, small-event 4 GB LZ4, cold | 619 | 1 224 | **+98% (2.0x)** |
| Raw streaming, LZ4, cold | 1 385 | 1 533 | +11% |
| Raw streaming, uncompressed, cold | 1 476 | 1 427 | −3% (noise) |

In wall-clock terms: parsing one full 15.5 GB run file cold took ~25 s
before and takes ~11.5 s now (~7 600 events/s at ~180 KB/event).
Parsing a cold file now runs AT the raw streaming rate — the parse,
decompression and disk read fully overlap, so full parsing costs
nothing extra for cold sequential workflows. Raw streaming itself was
already IO-bound and moves little. ("Partly cached" is the honest
cache label after a day of benching kept the 15.5 GB files under the
95% residency threshold — also the most realistic production state.)

## Accepted experiments

1. **v1_parse-no-zero-fill** (`autoresearch/v1_...`, evio 9282d828).
   The parse path moved every payload three times per tree level
   (zero-filled temp, memcpy, copy-assign); now one `assign`. Paired:
   read_parse w-sro-full hot +13.8%, lz4 +11.8% (band 6%); quick
   +9…12%; copy +7…11%. No causally-connected regression.
2. **v5_decode-ahead** (`autoresearch/v5_...`, evio 1365363c). A
   Reader-owned worker thread reads and decompresses record N+1
   (own file stream, spare RecordInput, three-way buffer swap — zero
   steady-state allocation) while record N is consumed; sequential
   pattern only, synchronous fallback otherwise. Paired: parse lz4
   full +39% hot / +81% cold; raw uncompressed full hot +47%; parse
   lz4 quick +16…30%. Costs, both inside their bands: −9% pooled for
   fast consumers of small hot compressed files (t1), −14…18% for
   N parallel readers on quick sets (each spawns a prefetcher;
   memory-bandwidth contention — Q14 offers upstream a knob).
   Safety: TSAN zero warnings on the EMPTY baseline ([mt] ×3 + the
   4.4 GB large-file test), --full GREEN (289), --accept green,
   flavor digests byte-identical.

## Rejected experiments (reverted; ceilings recorded)

- **v2_parse-node-overhead**: trivially-copyable DataType + copy-free
  recursion — flat (−3…0%). SSO string copies and uncontended
  refcount atomics cost instructions, not wall time. Ceiling:
  constant-cost trimming beyond v1 is exhausted.
- **v3_read-borrow-event**: borrowed zero-copy event accessors —
  +2…5% everywhere, never beyond band. The event-level copy is only
  ~3–5 points; parse is bound by per-node tree construction (52%
  inclusive) under the API-frozen shared_ptr design. Patch preserved
  (notes/patches/v3_read_borrow.patch): it resolves the library's own
  "TODO: Allocating memory here!!!" and is upstream-worthy on merit.
- **v4_cold-read-willneed**: fadvise(WILLNEED) next-record prefetch —
  −30…−50% in BOTH hint orderings on this btrfs/NVMe stack; the
  kernel's own readahead wins. Documented negative result (Q16 keeps
  the cold-gap diagnostic open: cold raw sits at ~52% of disk).

## MT track

Baselines recorded the existing machinery (WriterMT/EventWriter
compression threads scale LZ4 writes 605 → 1 958 MB/s at t4; MT reads
of separate files saturate page-cache bandwidth). The track's
experiment is v5 itself — the parallel-record-decompression seed —
gated by --tsan-mt against the EMPTY baseline (any race is a fail; the
F24/F25 fixes earned that sharp ruler). Raw-MT quick cells are
diagnostic-only per noise_bands.md (bandwidth-saturated, 30% band).

## Ceilings, re-measured at close (drift is real)

Buffered write 3.67 GB/s (was 3.66), cold read 2.93 (was 3.03),
O_DIRECT read 4M 2.99 (was 4.23 — the filesystem filled during the
session), hot cache 19.1, memcpy 12.7. Fractions in this report use
the contemporaneous values.

Where the tip stands: uncompressed file writes 93% of disk; compressed
sequential parse is now CONSUMPTION-bound (decompression hidden by
v5) — parse throughput is the per-node tree build, whose ceiling under
the frozen API is recorded (v2/v3); navigation-only consumers have the
compact path at ~100 GB/s spanned (F19 fix made it real for files).
Cold uncompressed raw remains at ~52% of disk, open as Q16.

## Final profile (callgrind, parse of lz4 quick set, digest off)

LZ4_decompress 17% of instructions (now off the critical path — the
worker decodes while the main thread consumes), allocator family ~16%,
memcpy ~7%. The instruction mix confirms the recorded ceiling: what
remains on the main thread is tree construction.

## Measurement-methodology findings (as important as the numbers)

- D24: full-set confirmations must pair control and experiment cells
  adjacent in time; comparing against morning rows produced 14 phantom
  beyond-band "regressions" in cells the change cannot execute.
- D25: every quick screen runs back-to-back paired series (41 s each).
- Write-cell between-invocation variance reaches ~15% under a day's
  load history; write verdicts use contemporaneous bandcheck series.
- One protocol lapse recorded openly in the ledger: v3's hypothesis
  was appended after its screen ran.

## Upstreaming — ordered cherry-pick list for a JeffersonLab/evio PR

The campaign fixes (branch ai/phase1-tests, 16 commits, F1–F30) come
first — they are correctness. Then, from ai/phase3-optimize:

| commit | change | measured win | risk note |
|---|---|---|---|
| 9282d828 | parse single-copy (v1) | +12…14% parse | none seen; byte-identical, full gate |
| 1365363c | decode-ahead (v5) | +39…81% compressed parse; +47% hot full raw | adds one thread per sequential file reader; Q14 proposes an enable knob; −9…18% for fast/parallel consumers documented |
| notes/patches/v3_read_borrow.patch | borrowed event accessors | +2…5% | additive API + tests included; resolves upstream's own TODO |
| — | LZ4 acceleration knob (Q15) | unmeasured | additive setter, default unchanged |

Figures (plots/): end_to_end.png (real-file common cases, before vs now), optimization_gains.png (before/after per scenario,
paired numbers), optimization_waterfall.png (the headline path step by
step), baseline_overview.png (starting point vs hardware ceilings).
Machine-dense views for cross-checking: phase3_progression.png,
bench_baseline.png.
Ledger: notes/PHASE3_EXPERIMENTS.md (every hypothesis, verdict and
paired table); decisions D22–D25 in notes/DECISIONS.md.
