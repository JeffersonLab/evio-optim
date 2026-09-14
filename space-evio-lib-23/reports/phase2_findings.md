# PHASE2 findings ledger

Numbering continues from the campaign (F1-F29 indexed in
reports/FINDINGS.md).

## F30 — EventWriter MT-compression writes double-release ring items (crash)

- Observed: the baseline matrix's `write --threads 2 --codec lz4` cell
  segfaulted (SIGSEGV in RecordSupply::releaseWriterSequential at
  RecordSupply.cpp:303) — reproducible within ~100 MB of sustained
  writing at any thread count >= 2 with LZ4. The PHASE1 MT smoke sets
  never wrote enough bytes for ring reuse to race the in-flight write.
- Root cause: RecordWriter::run released each item immediately after
  writeToFileMT returned, but writeToFileMT had started an async write
  still reading the item's buffer and retained the item for a deferred
  sequential release on the next call — the slot could be reset and
  refilled mid-write, and the deferred release then dereferenced the
  reset item's null sequence object. Java's live code releases only
  through its future bookkeeping; the extra release matches the
  abandoned single-future design still present in its comments.
- Severity: high — sustained MT-compressed writing crashes; before the
  crash the data hazard could corrupt written records.
- Status: FIXED (commit bbe1742d), under the campaign delegation D19
  extended by D23 — a writer that crashes at 2 threads invalidates the
  PHASE2 MT baselines and the PHASE3 MT track. Test-first: hidden
  reproducer crashed 3/3 before, 5/5 clean after; quick gate GREEN;
  written output verified cycle-exact on readback.
