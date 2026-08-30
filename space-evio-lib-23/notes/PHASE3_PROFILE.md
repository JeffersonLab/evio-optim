# PHASE3 profiling summary

Tooling: perf is unavailable in this container (Q11); callgrind gives
exact relative instruction counts on quick sets (~20x slowdown, no
IO-wait attribution), massif covers allocation volume. PHASE2's
orientation profile is the starting point; this file accumulates the
per-experiment re-profiles.

## Step 0 profile (callgrind, quick sets, library at the PHASE2 tip)

bench_read_parse on w-small-quick (digest excluded — 13% bench-side):
- allocator family (malloc/_int_malloc/free/_int_free/operator new): ~27%
- memcpy (memmove-avx): 9.8%; memset (zero-fills): 7.6%
- EventParser::parseStructure shared_ptr churn: ~3% direct
- basic_string::_M_assign: 1.1% (per-node string copies)
- EventHeaderParser::createBankHeader: 1.0% (one allocation per bank)
- Util::toIntArray: 1.0%

bench_write t0 uncompressed on w-small-quick (digest excluded — 28%):
- allocator family: ~47% of the remainder
- memcpy: ~21%
- EventWriter::writeEvent itself: ~2%

Reading: both hot paths are dominated by small-object allocation and
redundant byte movement, not by arithmetic or IO logic. The parse path
zero-fills vectors it immediately overwrites (memset 7.6% is pure
waste), copies payloads once per tree level, and allocates one header
object plus several vectors per bank.

Context from the baselines: uncompressed file WRITING already runs at
93% of the disk ceiling — write-side CPU wins only show in the
buffer-target and LZ4 cells. The parse path is the big gap: 1.2 GB/s
against a 19 GB/s hot-cache ceiling (6%), with read_raw proving the
record machinery alone does 5-8 GB/s hot.
