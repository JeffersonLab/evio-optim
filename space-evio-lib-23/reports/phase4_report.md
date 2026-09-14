# PHASE4 report — maximum-capacity proof of concept

One-line summary: all four throughput targets are demonstrated with
ZERO breaking API changes — cold reading of the real 15.5 GB SRO file
went from 1.5 to 4.2 GB/s (95% of the O_DIRECT device measure, 139%
of the kernel's own buffered path), compressed files now read as fast
as uncompressed, hot view streaming exceeds the memcpy probe, 4-way
structured access reaches 3.6x single-thread, and the realistic
scan-everything-decode-10% analysis pattern gained 7.6-17.9x from one
quadratic-copy fix — everything additive, everything behind the
untouched public API, every byte digest-pinned.

Branch: `ai/phase4-maxcap` in both repositories (from the PHASE3
tips). Net at close: 294 full-gate entries (289 + 5 additive tests),
--tsan-mt 0 observed on the EMPTY baseline with a pipeline [mt] smoke
added to the ruler, --accept green, F31 found and fixed (FINDINGS.md:
27 FIXED, 0 OPEN).

## The target table (paired finals, labels p4-final-x / p4-final-ctl;
## denominators re-measured the same hour — perf/ceilings.md)

Control = the same binary with EVIO_MMAP=0 EVIO_PIPELINE_WORKERS=0,
i.e. the PHASE3 stream machinery (the scan fix has no knob; that
cell's true PHASE3 number is quoted from its own paired screen).

| target | cell (15.5 GB SRO file) | PHASE3 machinery | PHASE4 tip | fraction of ceiling | verdict |
|---|---|---|---|---|---|
| T1 cold sequential, uncompressed | read_view cold | 1515 | **4233 MB/s (2.8x)** | 95% of O_DIRECT (4474), 139% of cold buffered (3035) | **DEMONSTRATED** (bar: 85% of buffered) |
| T2 cold sequential, LZ4 | read_view lz4 cold | 1523 | **4182 MB/s (2.7x)** | compressed stream consumed at 3240 MB/s disk rate = 107% of cold buffered | **DEMONSTRATED** (bar: 80%) |
| T3 hot view streaming | read_view resident | 1765 | **11994 MB/s (6.8x)** | 107% of same-hour memcpy (11158), 74% of page-cache peak | **DEMONSTRATED** (bar: half of memcpy) |
| T4 structured access, N workers | read_parse t4 | 4890 | **5453 MB/s** | 3.6x the single-thread tip (1521) | **DEMONSTRATED** (bar: 2.5x) |
| bonus | owned-copy raw cold | 1510 | 4224 (2.8x) | the OLD API's own calls ride the pipeline | — |
| bonus | scan+select 10%, full file | 106 (PHASE3) | **2001 (18.9x)** | — | — |

Parsing remains consumption-bound at ~1.45 GB/s single-thread (its
per-node tree-build ceiling was measured in PHASE3 v2/v3); the
pipeline moves parse throughput by giving it workers (T4), not by
magic on one thread.

## What was built (architecture: reports/phase4_architecture.md;
## API accounting: reports/phase4_api_changes.md — zero breaks)

1. **Borrowed views** (Step 0, revives PHASE3's premise-rejected v3
   patch): `getEventPtr`/`getNextEventPtr` lend pointer+length under
   a one-sentence validity contract; every view cell re-proves
   view/copy byte identity by digest construction.
2. **p4v1 mapped envelope** (5c6791a7): the file is mmap'd;
   uncompressed records are read in view mode (only the index is
   copied — it must be rewritten to offsets); `MADV_POPULATE_READ`
   batches page-in. Negative knowledge paid for: MADV_SEQUENTIAL
   HALVES cold faulting on this stack, WILLNEED is a no-op — every
   advisory hint lost to kernel defaults except the batched fault.
3. **p4v2 record pipeline** (a09c2a77): W workers (default 3) claim
   records in order into a 2W-slot swap ring; backends by residency
   probe — mapped-populate for warm files, O_DIRECT aligned spans for
   cold ones (every page-cache path measured at ~40% of the device
   rate under load; O_DIRECT reached it). Fully cached big files
   route to the stream+decode-ahead path (a cache-hot 8 MB buffer
   digests faster than DRAM-faulting 15 GB of distinct pages).
   p4v2.1 (e6781142) adds EVIO_PIPELINE_DIRECT=0: O_DIRECT trades
   away page-cache sharing, so N parses of one cold file want the
   cache-shared backend (5061 vs 2388 aggregate) — Q17 asks which
   default ships.
4. **p4v3 scan fix** (bcf0896d): EvioNode::scanStructure copied the
   parent's ENTIRE allNodes vector into every scanned child — O(N^2)
   shared_ptr copies, >50% of scan instructions, 161 s for one
   full-file structural pass. A lightweight child factory made it
   9.0 s (17.9x) with byte-identical digests.
5. **p4v4 node allocation** (9f8a5b71): make_shared enabler halves
   per-node allocations; +7-8% scan.
6. **p4v5 LZ4 acceleration knob** (ed5c675d): additive setter,
   default byte-identical; measured on real SRO payloads a=4 buys
   +31% for +13% size and a=16 collapses the ratio to 1.01 — the
   recorded guidance is "past a~4 on such data, write uncompressed."
7. **F31** (in p4v2): RecordInput's copy constructor dereferenced a
   null header — any copy crashed. Fixed + regression test; the
   [mt] pipeline smoke now races the pipeline in every --tsan-mt.

## Measurement methodology (the D26 rules in action)

- Every verdict is a same-session pair; the T4 and final tables pair
  through env knobs on ONE binary — zero rebuild skew.
- Two ceiling runs were DISCARDED as contaminated (MGLRU evicted the
  hot probe while 40 GB of bench files filled the cache) before one
  was accepted; the fix was measuring residency, not explaining.
- A pre-registered "3.7x slower views" observation was RETRACTED
  when it turned out to compare a cold run against a warm one —
  recorded openly in the ledger (rule 3 applies to smoke tests too).
- Real drift documented: the machine's buffered read path halved for
  ~3 hours under outside host load (1.53 vs 3.04 GB/s same night) —
  every fraction above uses same-hour denominators (rule 6), and the
  evening's paired verdicts survived because both sides drifted
  together (rule 1).
- p4v1 shipped with a cold-parse serialization its screen missed
  (verdict cells must span consumer speed classes — lesson in the
  ledger); the p4v2 screen caught and fixed it.

## Where the walls are now (honest accounting)

- Cold uncompressed: 95% of the O_DIRECT device measure — the last
  5% is buffer-parse copies in the O_DIRECT backend (removable by
  view-mode parsing of aligned spans; not funded, T1 met).
- Single-thread parse: ~1.45 GB/s, the PHASE3-measured per-node
  tree-build ceiling under the frozen DOM design. The deep
  DOM-on-index redesign is PARKED with a revival condition
  (selected-fraction decode dominating), since no funded target
  needed it.
- Hot full-file streaming: ~12 GB/s ≈ the DRAM streaming rate for a
  single consumer; beating it requires consumer-side parallelism,
  which T4 delivers via N readers.
- O_DIRECT vs page cache is a genuine policy fork (Q17): single-pass
  replay wants direct (2.8x), shared-file analysis wants the cache
  (2.1x the other way). The knob exists; the default is the user's.

## Upstreaming (two tracks — Q18 recommends track B: two PRs)

Track A — mergeable as-is, default-on, all tests included:
| commit | change |
|---|---|
| (PHASE3) 9282d828, 1365363c | v1 single-copy parse, v5 decode-ahead |
| 99f2e14b | borrowed-view accessors + view benches + tests |
| bcf0896d | p4v3 scan quadratic fix (17.9x, pure win) |
| 9f8a5b71 | p4v4 make_shared nodes |
| ed5c675d | p4v5 LZ4 acceleration knob (default unchanged) |
| (in a09c2a77) | F31 null-header fix + regression test |

Track B — PoC evidence for a maintainer conversation, recommended
default-off behind the knobs upstream:
| commit | change |
|---|---|
| 5c6791a7 | p4v1 mapped envelope (POPULATE_READ ingest) |
| a09c2a77 + e6781142 | p4v2 record pipeline (threads, O_DIRECT, policy knobs) |

## Artifacts

- Ledger: notes/PHASE4_EXPERIMENTS.md (every hypothesis before its
  implementation, one retraction, every verdict paired).
- Architecture + validity contract: reports/phase4_architecture.md.
- API register: reports/phase4_api_changes.md.
- Findings: reports/FINDINGS.md (F31 added; 27 FIXED, 0 OPEN).
- Open questions for the user: Q11-Q18 (Q17 backend default and Q18
  upstream packaging are the decisions this phase actually needs).
- History labels: p4step0*, p4v1*, p4v2*, p4v3*, p4v4*, p4v5a*,
  p4t4*, p4-final-x, p4-final-ctl in perf/history.csv.
- Figure: plots/phase4_targets.png (scripts/report_figures.py).

## Post-close fair re-run (quiet machine, 2026-08-31 night)

The evening measurements shared the host with outside load; the full
headline set was re-run at load 0.5 with the same paired protocol
(ledger entry "Quiet-night fair re-run"). Every claim in the target
table CONFIRMED within a few percent, spreads 0.2-2%: cold 4274 MB/s
(2.84x), LZ4 cold 4281 (2.70x), resident views 12891 (104% of
same-night memcpy), parse t4 3.7x, Q17 trade re-confirmed
(2413 direct vs 5258 cache-shared at t4 cold). phase4_targets.png
carries the night numbers.
