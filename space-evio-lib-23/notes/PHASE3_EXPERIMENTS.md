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
