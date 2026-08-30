# PHASE3 experiment ledger (append-only)

Rules: one hypothesis, one subsystem, one change per entry; expected
gain stated from measured numbers before running; verdicts use pooled
medians of all rows carrying the experiment's label; iteration =
run_gate.sh --quick + bench_quick.sh, budget 10 minutes (D22); full
matrix + --accept + --full only at ACCEPT.

## Backlog (ordered; re-justified against the Step 0 profile)

1. v1_parse-no-zero-fill — parsing. Replace resize+memcpy (which
   zero-initializes then overwrites) with assign/insert range copies on
   the parse path's payload vectors. Target: read_parse quick cells.
   Expected: memset is 7.6% of parse instructions; most of it is this
   pattern — 4-8% parse throughput.
2. v2_parse-alloc-churn — parsing. Cut per-bank allocations: reserve
   child vectors from header counts, avoid the per-node string assigns,
   pool or inline the header objects. Target: read_parse quick cells.
   Expected: allocator family is ~27%; halving it is worth ~10-15%.
3. v3_raw-read-copy — record read. RecordInput::getEvent heap-allocates
   and memcpys every event out of the record buffer; a borrowed view
   (additive API) or buffer reuse removes one copy per event. Target:
   read_raw quick cells (hot read_raw already 5-8 GB/s — verify the
   copy actually bounds it before running).
4. v4_write-buffer-path — record build. RecordOutput::addEvent then
   build() moves every byte through >= 2 intermediate buffers; collapse
   one. Target: write buffer-target and LZ4 cells (uncompressed file
   writes sit at 93% of disk — no headroom there).
5. v5_bytebuffer-bulk — buffers. Bulk put/get for index arrays and
   headers instead of word-at-a-time limit-checked ops. Target:
   read_raw + write cells; expected small; run only if the profile
   still shows it after v1-v4.
6. MT track (after single-thread ceilings): parallel record
   decompression on read (records are independent units); WriterMT /
   EventWriter ring settings sweep. Gate: --tsan-mt, empty baseline.

## Experiments

### v1_parse-no-zero-fill — parsing — RUNNING

- Hypothesis: the parse path moves every payload three times per tree
  level (zero-fill a temp vector, memcpy into it, copy-assign into the
  node via setRawBytes(vector&)); one pass suffices. Change:
  EventParser's six extraction sites hand the source pointer straight
  to setRawBytes(ptr, len), and setRawBytes uses assign (no memset);
  same for EvioReaderV6::getEventArray's resize(len,0)+memcpy.
- Target cells: read_parse quick x4 (band 10%); copy quick (band 5%)
  should move too (it parses its input).
- Expected: memset is 7.6% of parse instructions and one of the two
  extra passes is ~5% more, plus one saved allocation per node:
  +8-15% read_parse.
- Control: label p3step0 (same session, unmodified tip).
- Quick verdict (pooled medians, n=2 on edge cells; re-measure note:
  three cells sat at the band edge and one non-target write cell showed
  a causally implausible -7%): targets read_parse quick +8.9/+10.9/
  +11.7/+12.1 (three of four beyond the 10% band), copy +7.2/+11.3
  (band 5%), read_raw +0.7..+3.8 (free rider), the write -7% pooled
  away to -1.3 — no cell regresses beyond band. Gate --quick GREEN.
  Proceeding to ACCEPT confirmation: full matrix (label v1full) +
  --accept + --full.
- Full confirmation (label v1full vs the morning baseline rows):
  CONTAMINATED, not conclusive. Target full cells confirm (+14.9%
  parse w-sro-full hot vs 6% band, +12.1% lz4), but 14 beyond-band
  regressions sit almost entirely in cells the change cannot touch
  (every write cell -6..-11% — v1 never enters the write path; cold
  w-small reads -30..-45% on read_raw, which does not use
  EventParser), and one +110% "win" (raw w-sro-quick-lz4) contradicts
  the p3step0 control from minutes-apart measurement (+3.8%). The
  baseline rows are hours old: machine-state drift inside one long
  session. Resolution per the control rule: paired same-hour cells —
  label p3ctrl2 at the reverted tip vs v1b at the v1 tip, on every
  disputed cell. Process lesson recorded for the accept procedure:
  full-set confirmation must ALWAYS be paired in time (control cells
  adjacent to experiment cells), never against the phase baseline
  label.
- Paired verdict (p3ctrl2 vs v1b, same hour): targets read_parse
  w-sro-full hot +13.8% and lz4 +11.8% (band 6%) — CONFIRMED; cold
  cells +2-6% (the -30..-45% against the stale baseline was drift);
  raw lz4 quick +3.1% (the +110% was a stale-baseline artifact).
  Write deltas (-9.8..+14.3%) all lie inside the contemporaneous
  unchanged-binary envelope (bandcheck: 15.5% between-run swing) and
  v1's code cannot execute in bench_write. --accept green; --full
  GREEN (289). VERDICT: ACCEPTED.
- Quick-vs-full tracking (first accepted experiment): quick targets
  +9..+12% vs paired full targets +11.8..+13.8% — direction and
  magnitude track; full slightly larger (hot-full cells are less
  digest-diluted). Quick screen validated.

### v2_parse-node-overhead — parsing — RUNNING

- Hypothesis: per-node constant overhead dominates what v1 left:
  DataType is copied on every setDataType/getDataType and carries a
  std::string member (string assigns 2.4% + getDataType 1.0%), and the
  parse recursion copies shared_ptr arguments at every level (refcount
  churn 4.3%). One theme, two minimal edits: (a) DataType stores an
  interned-name pointer (trivially copyable; getName() keeps its
  const-ref signature; a bare names[value] lookup is unsafe — the
  0x30-valued types index past the table), (b) parseStructure
  delegates to a private const-ref recursion (public declaration
  unchanged, per the API freeze).
- Targets: read_parse full hot cells (w-sro-full, w-sro-full-lz4;
  band 6%, paired controls at accept time). Quick cells screen.
- Expected: ~4% (DataType copies) + ~4% (refcount churn) = +6-9% —
  honest borderline; a sub-band result is a REJECT and records the
  ceiling of cheap constant-cost trimming.
- Control: p3step0/v1b rows are stale for full cells (D24); paired
  control at accept time; quick screen vs fresh v2-adjacent control.
- Quick screen (v2a vs v1-tip rows): parse targets FLAT
  (-3.1..+0.2%); scattered -5..-10% on raw/write cells are D24-class
  session noise (v2 never executes there). Gate --quick GREEN.
  VERDICT: REJECTED — reverted. Ceiling recorded: the SSO string
  copies and uncontended refcount atomics cost instructions but not
  wall time; per-node CONSTANT-cost trimming beyond v1 is exhausted.
  The remaining parse gap is structural: ~4 heap allocations per node
  (header, node, rawBytes, children growth) and one payload copy per
  tree level. Next lever must change the allocation or copy STRUCTURE,
  not shave constants.

### v3_read-borrow-event — record read — RUNNING

PROTOCOL NOTE, recorded openly: this entry was appended AFTER the
quick screens ran — the hypothesis was written in the session
transcript before implementation but the ledger append was missed.
The declared content below is as conceived then; the lapse is the
process finding, not the numbers.

- Hypothesis: Reader::getNextEvent heap-allocates and memcpys every
  event out of the record buffer (the code's own comment: "TODO:
  Allocating memory here!!!") only for EvioReaderV6 to copy the bytes
  once more into the event node and discard the intermediate.
  Additive API (Reader::getNextEventPtr / getEventPtr,
  RecordInput::getEventPtr) hands back a borrowed pointer into the
  record buffer; EvioReaderV6's sequential path and
  getEventArray/getEventBuffer use it — one copy and one fewer
  alloc/free per event. Additive tests (catch_additive, first use of
  gate_additive.yaml): borrowed accessors byte-equal their allocating
  twins, sequential semantics preserved.
- Targets: read_parse w-sro-full hot + lz4 (band 6% — the 180 KB SRO
  events carry the eliminated copy); copy quick cells (band 5%).
- Expected: +10-15% SRO parse (revised against the paired screen:
  the copy is ~half of nextEvent's 19.7%, so +5-8% is the honest
  range); copy benefits equally.
- Paired screen (p3ctrl3 vs v3b, D25): parse +0.9..+6.5% (SRO-heavy,
  matching the mechanism), copy +7.1/+9.3 BEYOND its 5% band, no
  regressions. Gate --quick GREEN with the two additive entries.
- Paired full targets (p3ctrl4 vs v3c): read_parse w-sro-full hot
  +3.0%, lz4 +1.9% (band 6%); copy this round +0.9/+2.4 (the earlier
  +7-9% did not repeat — copy cells are noisy). Every paired v3
  measurement is positive, none beyond band. VERDICT: REJECTED —
  reverted; diff preserved at notes/patches/v3_read_borrow.patch for
  the upstreaming section (it resolves the library's own "TODO:
  Allocating memory here!!!" and measured +2-5% risk-free — below this
  loop's bands, worth an upstream note on its merits). Ceiling
  recorded: event-level copy elimination is worth only ~3-5 points;
  parse-ST cost is per-node tree construction (52% inclusive), bounded
  by the API-frozen shared_ptr tree design. The lazy/compact path
  (100x for navigation) is the real answer for consumers.

### v4_cold-read-willneed — file I/O — hypothesis BEFORE implementation

- Hypothesis: cold sequential reads run at 1.54 GB/s against a
  3.0 GB/s disk because record processing and record reading never
  overlap — the reader synchronously read()s record N, processes it
  with the disk idle, then read()s N+1 (harmonic mean of disk 3.0 and
  hot-CPU 7.9 predicts ~2.2; the measured 1.54 says readahead is not
  even covering the 4 MB record reads). Change: Reader keeps an
  advisory O_RDONLY fd for file inputs and posix_fadvise(WILLNEED)s
  the NEXT record's byte range when loading each record — asynchronous
  kernel readahead into the shared page cache, no threads, no
  behavior change.
- Targets: read_raw w-sro-full cold (band 12%); secondary
  read_parse w-sro-full cold. Iteration uses the D22 one-full-cell
  exception, paired per D25.
- Expected: +30-60% cold raw (bounded by min(disk, CPU) ≈ +90% ideal).
- Paired result: WILLNEED readahead of the next record HALVES cold
  throughput on this btrfs/NVMe stack in BOTH orderings (hint before
  the blocking read: raw -43%; hint after, the hypothesized overlap
  form: raw -50%, parse -30%). The kernel's own sequential readahead
  beats forced hints here — a forced-readahead request appears to
  break the ramping heuristic or serialize the device queue. VERDICT:
  REJECTED — reverted. Negative result recorded for the report: do
  not add fadvise(WILLNEED) prefetch on this stack; the unexplained
  cold gap (raw 1.5 GB/s vs 3.0 disk while hot CPU sustains 7.9)
  remains an open item — candidate explanations (seekg resetting the
  get area between records, per-event alloc+copy on a cold stream,
  digest interleave) belong to a future diagnostic, not this loop.

Side note for the report/upstream (not an experiment): LZ4 writes are
compression-bound at acceleration=1 (Compressor.h hardcodes it).
Raising the default trades file size for speed — a user-visible
default change that belongs to upstream; making it configurable is
additive API with no measured cell moving. Recorded, not run.

### v5_decode-ahead — threading/concurrency (MT track) — hypothesis BEFORE implementation

- Hypothesis: compressed sequential reads are decompression-bound
  (raw lz4 hot 2.4-3.2 GB/s vs 7.9 uncompressed; the record is
  decompressed synchronously inside readRecord). v6 records are
  independently compressed units, so a single worker thread can read
  and decompress record N+1 into a spare RecordInput while record N is
  consumed. Scope: Reader-owned prefetcher (own ifstream fd, own spare
  RecordInput, one mutex/cv), engaged only for file inputs when
  readRecord follows the sequential pattern (index ==
  currentRecordLoaded + 1); any other pattern falls back to the
  synchronous path. Swap via RecordInput move assignment.
- Targets: read_raw + read_parse on w-sro-full-lz4, hot (band 6%) and
  cold (band 12%), paired per D25. Quick lz4 cells screen.
- Expected: raw lz4 hot up to +100% (decode fully hidden), parse lz4
  +20-30% (parse becomes the bound); cold lz4 gains read/decode
  overlap.
- Gate: --quick + --tsan-mt (EMPTY baseline — any race is a fail);
  --full + --accept at accept time.
- Paired verdict (p3ctrl6/p3ctrl6q vs v5a/v5aq, D25): TARGETS
  read_parse w-sro-full-lz4 cold +81.4% (band 12%), hot +39.2% (band
  6%) — far beyond band; free riders read_raw w-sro-full hot +47.5%
  (read/consume overlap works uncompressed too), parse lz4 quick
  +15.7/+30.3, raw small-full-lz4 cold +10.9. Costs: read_raw
  w-small-quick-lz4 hot pooled -9.0% (n=4 both sides, consistent —
  the pipeline handoff costs fast consumers up to ~9%; INSIDE the 10%
  band), other negatives pooled away or within band; write deltas are
  D24-class noise. TSAN 0 warnings x3 [mt] + [largefile]; readers and
  large-file tests green; lz4 digest byte-identical to the manifest.
  Confirmation used the D25 paired subset (targets + cold series +
  quick screens, 23 cells) — a whole-matrix run compared against
  hours-old baseline labels would reintroduce the drift that
  contaminated v1's first confirmation.
- Acceptance battery: --accept green, --full GREEN (289), --tsan-mt
  0 observed on the empty baseline. VERDICT: ACCEPTED (evio commit on
  ai/phase3-optimize). The -9% fast-consumer caveat and the decision
  whether decode-ahead should be default-on upstream go to the ASK
  sweep.
