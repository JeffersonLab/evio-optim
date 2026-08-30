# PHASE1 fix ledger

One entry per finding: verdict, root cause, predicted vs observed
ledger flips, commit, and a risk note for the reviewing maintainer.
Fixes follow the item 6 protocol: failing test first (XFAIL pinned with
signature), predicted flips written down before the diff, full gate
re-run must show exactly the predicted flips.

## F11 — v6 sequential reader fails past the 4 GiB file offset

- Verdict: FIXED
- Root cause: Reader::scanFile's indexed path accumulates record
  positions in a local `uint32_t recordPosition` (Reader.cpp:1647,
  `recordPosition += len` per record); it wraps at 2^32 and every
  later read lands at a garbage offset. The force-scan path already
  uses `size_t`; RecordPosition::position is `size_t`.
- Fix: declare the local as `size_t` (one line).
- Predicted flips:
  - ctest "v6 file larger than 4 GiB reads to the end": XFAIL -> PASS
  - harness/read-full/cpp-vs-java/corpus/* (8 cells, tier full):
    XFAIL -> PASS
  - no other transitions.
- Observed flips: exactly as predicted — 8 corpus read-full XPASS +
  the ctest large-file XPASS, nothing else (full gate log
  gate_full_f11.log). One unrelated nondeterminism surfaced during the
  verification: heap-corruption crash signals vary between runs
  (signal 6 vs 11 in the F8 test), so the ctest signature now
  normalizes signal numbers; F8/F10/F13 signatures re-pinned with that
  reason.
- Commit: recorded below at commit time.
- Risk note: the variable feeds RecordPosition (size_t) and seekg
  (std::streamoff); widening cannot overflow downstream. Buffer-path
  scans keep their own 32-bit locals — untouched here, noted as a
  follow-up hazard for >4 GiB BUFFERS (not a file concern).

## F18 — getDoubleData decodes double banks as float arrays

- Verdict: FIXED
- Root cause: BaseStructure::getDoubleData walks rawBytes through a
  `float *` and widens each 4-byte read to double (copy-paste from
  getFloatData); every same-order double read is corrupted.
- Fix: read through a `double *` (one line + variable rename). The
  value-converting swap on opposite-order files stays — that is F2's
  commit.
- Predicted flips:
  - ctest "v6 LE double bank getter ...": XFAIL -> PASS
  - ctest "v4 double bank getter ...": XFAIL -> PASS
  - ctest "buffer-target double bank getter ...": XFAIL -> PASS
  - ctest "v6 BE file round-trips float/double bit patterns" (F2):
    stays XFAIL, SIGNATURE CHANGES (the double half now fails through
    SWAP_64's value conversion instead of the float* garbage) — the new
    signature is re-pinned in this commit with this prediction as the
    recorded reason.
  - no other transitions.
- Observed flips: the 3 predicted XPASS, nothing else. The predicted
  F2 signature change did NOT occur — the value-converted SWAP_64 of
  the NaN/inf doubles happens to produce the same normalized assertion
  text as the old float-widened garbage — so F2's pin stands unchanged.
- Commit: recorded below at commit time.
- Risk note: same-order reads return exactly the stored bit patterns
  (memcpy semantics via pointer dereference on x86); opposite-order
  behavior stays broken-as-pinned until F2.

## F2 — getFloatData/getDoubleData corrupt byte-swapped values

- Verdict: FIXED
- Root cause: `SWAP_32(dat)`/`SWAP_64(dat)` applied to float/double
  VALUES — the macro casts to an integer type, performing a numeric
  conversion instead of a byte reversal (BaseStructure.cpp float and
  double getters).
- Fix: decode through integer bit patterns: read uint32/uint64, swap as
  integers when needSwap(), memcpy into the float/double. NaN payloads
  and denormals survive byte order exactly.
- Predicted flips:
  - ctest "v6 BE file round-trips float/double bit patterns":
    XFAIL -> PASS
  - no other transitions (the canon tools and the rewrite path never
    call these getters on swapped data).
- Observed flips: exactly the one predicted XPASS, nothing else.
- Commit: recorded below at commit time.
- Risk note: same-order behavior is bit-identical to the F18-fixed
  code (no swap branch taken); the only behavior change is on
  opposite-order files, where the old output was garbage.

## F10 — file splitting segfaults in the async FileCloser

- Verdict: FIXED
- Root cause: EventWriter::splitFile hands `supply` and `ringItem1` to
  the CloseAsyncFChan thread; with single-threaded compression no ring
  exists and both are null. The thread's run() dereferences them
  unconditionally — first in a leftover debug std::cout
  (`item->getSequence()`), then in
  `supply->releaseWriterSequential(item)` (FileWritingSupport.h).
- Fix: null-guard the ring release and drop the debug print (it
  dereferences the null item and prints on every split close).
- Predicted flips:
  - ctest "file splitting completes without crashing the process":
    XFAIL -> PASS
  - no other transitions.
- Second crash found during the fix (same finding, same split path):
  after splitFile hands future1 to the closer thread under
  single-threaded compression, writeToFile's next call sees a consumed
  future, leaves its double-buffer swap variable null and clears a null
  ByteBuffer on the MAIN thread. Fixed by reusing the finished write's
  buffer unconditionally once the wait (wherever it happened) is over.
- Observed flips: exactly the one predicted XPASS. Split outputs
  verified: 200 events across 2 files, read clean by the Java canon.
- Commit: recorded below at commit time.
- Risk note: the multithreaded-compression path still releases the
  ring item exactly as before; only the no-ring path changes, and its
  old behavior was a guaranteed segfault.

## F13 — hasFirstEvent/getFirstEvent crash on v1-3 files

- Verdict: FIXED
- Root cause: EvioReaderV4::hasFirstEvent's v<4 branch calls
  `firstBlockHeader2->hasFirstEvent()` and DISCARDS the result (missing
  return), falling through to dereference firstBlockHeader4 — null on
  the v1-3 path (EvioReaderV4.cpp:427).
- Fix: return the v2 branch's value (always false — v1-3 has no
  first-event concept, BlockHeaderV2::hasFirstEvent() returns false).
- Predicted flips:
  - ctest "v1-3 metadata calls do not crash": XFAIL -> PASS
  - no other transitions.
- Observed flips: exactly the one predicted XPASS.
- Commit: recorded below at commit time.
- Risk note: v4+ behavior untouched; the v1-3 answer (false) matches
  Java on the same file.

## F8 — writeEvent(shared_ptr<ByteBuffer>) "retains the caller's buffer"

- Verdict: RESOLVED — contract pinned, retention theory refuted.
- Call-site investigation (the user delegated the
  remove-vs-document choice to the call sites): RecordOutput::addEvent
  copies the event bytes into the record buffer synchronously inside
  writeEvent; two tests now PIN the no-retention contract — plain
  buffer reuse, and the SRO converter's exact pattern (non-owning
  wraps into a block buffer reused across 200 record flushes, 1000
  events verified value-exact).
- The real trap behind PHASE0's converter crash: the
  ByteBuffer(ptr, len, isMappedMem=false) constructor takes OWNERSHIP
  and delete[]s the pointer despite its "wrap" doc — an invalid free
  for stack/interior pointers (reproduced: the first version of the
  pin test used the default and died SIGABRT in the allocator).
  Documented in ByteBuffer.cpp; behavior unchanged (a default flip
  would break callers that rely on the ownership).
- Predicted flips: the F8 test (redesigned to the correct non-owning
  pattern) XFAIL -> PASS; no other transitions.
- Risk note: doc-only library change; the pinned tests hold the
  contract against regression.

## F12 + F21 — gzip-less builds parse compressed records as garbage

- Verdict: FIXED (the error path; the codec stays unsupported by design)
- Root cause: RecordInput's three codec dispatches guard the gzip
  branch with `#ifdef USE_GZIP` and compile to an EMPTY case without
  it: the record's data buffer is never filled, parsing proceeds over
  uninitialized memory (F21's ASAN heap overflow, F12's misleading
  late "arg null" error). cmake builds never define USE_GZIP.
- Fix: `#else` in each of the three sites throws an EvioException
  naming the real reason ("gzip-compressed record, build has no gzip
  support"). The codec stays unsupported by design.
- Predicted flips:
  - ctest "gzip-compressed v6 file reads back": stays XFAIL, SIGNATURE
    CHANGES (child now exits 42 — documented throw — instead of
    parsing garbage; re-pinned in this commit with this prediction).
  - no other transitions (the harness gzip cells compare reader
    failure text that already normalizes, and their cpp side failed
    before — verify no signature change there; predicted: the
    read-full gzip cell signature DOES change since the error text
    changes. Re-pinned likewise.)
- Observed flips: the two gzip harness cells' signatures changed to
  the honest error text (re-pinned); the ctest gzip signature was
  already pinned on the child's exit-42 shape and did not move. No
  verdict transitions.
- Commit: recorded below at commit time.
- Risk note: builds WITH USE_GZIP are untouched; without it, every
  path that previously produced garbage now throws.

## F17 — zero-event EventWriter writes no file, reporting success

- Verdict: FIXED
- Root cause: file creation is lazy (first writeToFile creates the file
  and writes the file header); with zero events close() writes the
  trailer into a never-opened fstream, which silently sets failbit —
  no file, clean exit.
- Fix: close()'s file branch performs the deferred creation (open +
  writeFileHeader) when the file was never opened, so the trailer and
  record-count update land in a real, valid, zero-event file — the
  same artifact the hipo Writer path produces.
- Predicted flips:
  - ctest "zero-event EventWriter leaves a readable empty file":
    XFAIL -> PASS
  - ctest+harness roundtrip zeroev cells: harness/roundtrip
    cpp/zeroev_le.evio and java/zeroev_le.evio XFAIL(F17) -> PASS
    (evio_rewrite now produces a readable zero-event output).
  - no other transitions.
- Risk note: only the never-written path changes; any run that wrote
  at least one event created the file exactly as before.

## F23 — Util::toIntArray underflows for inputs shorter than 4 bytes

- Verdict: FIXED
- Root cause / fix: unsigned loop bound `i < dataLen-3` wraps for
  dataLen < 4; guard with an early return (nothing to convert).
- Predicted flips: none on its own — it unblocks F17's flips
  (the zero-event file becomes readable): ctest zero-event XFAIL ->
  PASS and the two harness roundtrip zeroev cells XFAIL -> PASS land
  once both fixes are in the tree; they are attributed to F17's entry.
- Risk note: inputs >= 4 bytes take the identical loop; shorter inputs
  previously crashed.

## F19 — file-backed EvioCompactReader::getEvent dead path

- Verdict: DEFERRED
- Reason: Reader populates event nodes only when scanning a BUFFER;
  the Java compact reader memory-maps files to get the same effect.
  A faithful C++ fix is an mmap-backed (or load-whole-file) buffer
  feature — two designs with different memory behavior for multi-GB
  files, a user-visible choice and a large diff, not the smallest
  thing that works. The XFAIL test pins the behavior; buffer-backed
  compact reading is tested and green. Question Q6.

## F20 — getNumEventsRemaining over-counts by one before the first read

- Verdict: DEFERRED (WON'T FIX unilaterally)
- Reason: the C++ line is a faithful port — the JAVA reference has the
  identical expression (`eventIndex.getMaxEvents() - sequentialIndex`
  with sequentialIndex initialized to -1, Reader.java:751/330). Fixing
  C++ alone would break cross-library agreement; the defect belongs
  upstream in both. The XFAIL test pins the doc-violating behavior.
  Question Q7.

## F5 — C library: in-place composite swap segfaults

- Verdict: FIXED
- Justification for touching the C library (a ruler): the defect
  blocks the harness — four read-shared referee cells (basic_be,
  v4_be x both generators) have no third opinion while evRead crashes.
  The commit stands alone for cherry-picking.
- Root cause: swap_composite_t supports in-place swapping via
  dest == NULL, but the per-element advance at the loop bottom runs
  `dest += wordLen` unconditionally — after the first composite array
  element the NULL dest becomes a small bogus address (observed 0x28)
  and the next element's header swap writes through it. Single-element
  composites survived; arrays crashed.
- Fix: advance dest only when copying (one line).
- Predicted flips:
  - harness/read-shared/c-vs-cpp/{cpp,java}/{basic_be,v4_be}.evio —
    4 cells XFAIL(F5) -> PASS.
  - no other transitions.
- Observed flips: exactly the 4 predicted XPASS — and the cells PASS
  outright: the C tool's swapped-composite output is now byte-identical
  to the C++ canon's SHARED profile on all four files.
- Commit: recorded below at commit time.
- Risk note: the copy path (dest != NULL) is byte-identical; only the
  in-place path changes, and it always crashed on arrays.

## F3 + F4 — record/block-count APIs wrong and mutually inconsistent

- Verdict: WON'T FIX this phase
- Reason: a correct value needs a semantic decision first — C++
  returns 0 on sequential v4 reads (unsigned blockCount never triggers
  its v1-3 heuristic whose sentinel is `< 0`), Java reports 1 for a
  2-block file (skips the empty last block), and v6 readers disagree
  about counting the trailer. Any C++-side choice either diverges from
  Java or from the file. The XFAIL test pins today's behavior; the
  semantics belong upstream. Question Q8.

## F6 + F7 — branch-tool mislabel and unreachable usage text

- Verdict: WON'T FIX this phase
- Reason: both live on Jon Zarling's `evio-6-hallb-sro` branch, which
  this program only cherry-picked the converter from; the tools are
  not on the phase branch. A heads-up note for Jon rides with the
  upstream issue drafts (Q4's deliverable).

## F15 — libevio.so exports a main() symbol

- Verdict: FIXED
- Fix: eviocopy.c removed from the C library source glob and built as
  its own executable target. Verified: `nm -D libevio.so` shows no
  main; the Catch2 suite's link-order workaround comment removed.
- Predicted flips: none (the suite worked around the symbol already);
  observed: none — full ctest suite green minus the pinned XFAILs.
- Commit: 1251458e (also carries the suite CMakeLists that the evio
  repo's '*.txt' gitignore rule had silently kept out of every prior
  suite commit — without it the branch could not build the suite).
- Risk note: eviocopy the TOOL still builds and installs; only its
  accidental presence inside the library changes.

## F1 — Java composite write crash on single-element parenthesized formats

- Verdict: FIXED (commit 774a2b77)
- Root cause / fix: dataToRawBytes' end-of-format sentinel (999999999)
  fed unbounded write loops that walk the item list; the sentinel now
  resolves to the remaining item count ("repeat until data exhausted",
  as the read path already behaves).
- Predicted flips: none in the ledger (the golden set carries the
  PHASE0 workaround formats); observed: none — Java golden cases
  regenerate byte-identically (23/23), full quick gate GREEN with the
  rebuilt jar as the ruler.
- Risk note: multi-element groups never took the branch; only formerly
  crashing formats change behavior.

## F9 — Java EventWriter.close() NPE on zero-event files

- Verdict: FIXED (commit 2c4a2ace)
- Root cause / fix: mirror of C++ F17 — lazy file creation never ran,
  the trailer write dereferenced a null channel. close() performs the
  deferred creation; artifact verified (112-byte file, 0 events read
  back).
- Predicted flips: none (golden zeroev stays the hipo-Writer artifact,
  append-only rule); observed: none.
- Risk note: only the never-written path changes.

## F14 — Evio6Converter drops the last event and strips bank headers

- Verdict: FIXED
- Justification (last on the list by design): nothing downstream
  depends on it — PHASE0 wrote its own converter — but anyone using
  the class gets structurally different files.
- Root cause / fix: both convert() variants loop `i = 1; i < nevents`
  — off by one against the 1-based compact reader (drops the LAST
  event) and against the 0-based sequential count (drops one event);
  the CLI variant additionally writes event.getRawBytes(), the data
  region WITHOUT the bank header. Fixed bounds; the CLI variant
  serializes the full event (header + data) via BaseStructure.write.
- Predicted flips: none in the ledger (no cell uses Evio6Converter —
  the cross-conversion validation uses JavaCrossConvert for exactly
  this reason); verification: a conversion of the golden basic_le
  yields the source CONTENT digest.
- Verification: CLI conversion of golden basic_le now yields 18/18
  events and the exact source CONTENT digest; Java golden set still
  regenerates byte-identically; quick gate GREEN with the rebuilt jar.
  Serialization follows the proven allocate/write/flip/addEvent(
  ByteBuffer) pattern — a first attempt via addEvent(byte[]) produced
  zeroed container payloads (unverified WriterMT observation, noted
  for upstream). The 3-arg convert() variant's off-by-one fix (compact
  reader is 1-based) is mechanical and untested — no caller exists.
- Commit: recorded below at commit time.
- Risk note: output files change for every user of this class — that
  is the point; the old output lost data.

## F26 — extractEventNode returns a reference to a local shared_ptr

- Verdict: FIXED
- Root cause / fix: both extractEventNode overloads return
  `shared_ptr<EvioNode> &` bound to the function-local node; return by
  value instead (one signature change per overload, header + source).
- Predicted flips: none in the plain-build ledger (the UB passed by
  luck); verification: the full ASAN suite must reach the end without
  the stack-use-after-return report and the buffer-compact test must
  pass under ASAN.
- Observed: the full ASAN+UBSAN suite now runs to completion with ZERO
  AddressSanitizer errors (was: stack-use-after-return abort mid-suite);
  the 5 remaining test failures are exactly the pinned XFAIL findings.
  Plain-build ledger unchanged.
- Commit: recorded below at commit time.
- Risk note: returning the shared_ptr by value adds one refcount
  increment on a path that previously returned a dangling reference.
