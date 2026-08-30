# PHASE1 findings ledger

Numbering continues from PHASE0 (F1–F14 in reports/phase0_findings.md).
Each entry: what was observed, a minimal reproducer, severity, status.

## F15 — libevio.so exports a main() symbol (C library)

- Observed: linking an executable against the C library can silently
  resolve the program's `main` to the library's copy when the
  executable's own main comes from a static archive later in the link
  line. The hijacked binary runs eviocopy's argument parser: building
  the Catch2 suite produced a test binary that printed
  `?unknown command line arg: --list-tests` instead of running tests.
- Cause: CMakeLists globs `src/libsrc/*.c` into the library target, and
  that glob includes `eviocopy.c` — a standalone utility with `main()`
  (src/libsrc/eviocopy.c:208 prints the message above). The scons build
  has the same glob risk; not verified there.
- Reproducer: `echo 'int main(){return 7;}' > m.c` compiled into
  `libmain.a`; link order `-levio libmain.a` → running the binary
  executes eviocopy's main, exit path differs from 7.
- Severity: low-medium — corrupts downstream link lines undetected;
  no data corruption.
- Workaround used: place the archive providing main before `evio` in
  target_link_libraries (src/test/catch/CMakeLists.txt does this, with
  a comment).
- Status: FIXED in PHASE1 (eviocopy.c excluded from the library glob,
  built as its own executable).

## F16 — v6 writers set record word 9 to the event region only; spec text and D10 say more

- Observed: every uncompressed record both reference writers produce
  (C++ EventWriter/Writer and Java EventWriter across the whole golden
  set) carries word 9 = padded event-region bytes. The Format Guide
  text — and PHASE0 decision D10 following it — defines word 9 as
  uncompressed index + user header + event bytes. Example
  (basic_le.evio, record at offset 56): index 72, user header 0, events
  624; word 9 = 624, the FG sum would be 696.
- Readers ignore the field (verified: no read path consumes word 9 in
  either library), so the discrepancy is latent until something trusts
  the spec text.
- Severity: low — documentation/spec consistency; no data corruption.
- Workaround: scripts/lint_framing.py check L39 accepts either reading
  (tolerant per the ambiguity rule); QUESTIONS.md asks which reading to
  enforce strictly.
- Status: OPEN (spec clarification, not a code fix candidate this phase).
- Status update (campaign 2026-08-30): RESOLVED — lint L39 pins the writer convention (Q5 answer); FG text queued upstream.

## F17 — C++ EventWriter writes no file at all for zero events, reporting success

- Observed: EventWriter opened on a path, zero writeEvent calls, then
  close() — the process exits cleanly and NO file exists afterward
  (reproduced via evio_rewrite on the zeroev_le golden case: "rewrote 0
  events", exit 0, no output file). The three libraries now have three
  distinct zero-event behaviors: C++ EventWriter writes nothing
  silently, Java EventWriter throws an NPE in close() (F9), and the
  hipo Writer path writes a valid header-only file (the golden
  zeroev_le case).
- Why it matters: a DAQ run that happens to record zero events leaves
  no file and no error — indistinguishable from a failed run.
- Severity: medium — silent data-path inconsistency on a legal use.
- Reproducer: evio_rewrite <any-zero-event-file> out.evio; or any
  EventWriter open/close pair with no events.
- Status: FIXED in PHASE1 (close() performs the deferred file creation;
  the C++ zero-event artifact is now readable by all three libraries).

## F18 — getDoubleData decodes double banks as float arrays (every byte order)

- Observed: EvioReader on a little-endian file written by the same
  process — raw bytes verified correct on disk — returns corrupted
  values from getDoubleData: the getter reads the raw bytes through a
  `float*` and widens each 4-byte float to double
  (BaseStructure.cpp:1926 `auto pFlt = reinterpret_cast<float *>(...)`,
  then `double dat = *(pFlt++)` — advances 4 bytes per element, covers
  only the first half of the bank). Example: written bits
  {0, 0x8000000000000000, 0x7ff8000000000000, ...} read back as
  {0, 0, 0, 0x8000000000000000, ...}.
- Distinct from F2 (the SWAP_32/SWAP_64 value-conversion on opposite-
  order files, which also afflicts these getters): F18 corrupts
  SAME-order reads. PHASE0 missed it because the canon tool decoded
  floats and doubles from getRawBytes to work around F2 and never
  exercised the getter on a same-order file.
- Severity: high — silent data corruption through a public getter on
  the common path (LE file, LE host).
- Reproducer: write a DOUBLE64 bank with EventWriter, read with
  EvioReader, compare getDoubleData bit patterns
  (test "double bank getter returns the written bit patterns").
- Status: FIXED in PHASE1 (getDoubleData reads through double*; see
  reports/phase1_fixes.md — the opposite-order swap stays F2's).

## F19 — EvioCompactReader::getEvent unusable on file-backed v6 readers

- Observed: EvioCompactReader opened on a FILE reports getEventCount
  correctly but every getEvent(n) — any index — throws "index too large
  or reading from file". The v6 path delegates to Reader::getEventNode,
  which hard-throws when `fromFile` is set (Reader.cpp:685); its own doc
  says it should return null when reading a file, so doc and behavior
  disagree too. The Java EvioCompactReader memory-maps files and serves
  getEvent — an API parity gap.
- Severity: medium — a documented public read path is dead for files.
- Reproducer: write any v6 file; EvioCompactReader(path).getEvent(1) →
  throw (test "file-backed compact reader serves events").
- Status: OPEN (item 6 candidate; buffer-backed compact reading works
  and is tested separately).
- Status update (campaign 2026-08-30): FIXED — mmap-backed file reading (commit 84f0452f).

## F20 — getNumEventsRemaining over-counts by one on v6 files

- Observed: EvioReader on a fresh 18-event v6 file:
  getEventCount() == 18, getNumEventsRemaining() == 19.
- Severity: low — wrong metadata; likely counts the trailer record's
  slot. Root cause not yet located.
- Reproducer: test "getNumEventsRemaining matches the event count".
- Status: OPEN.
- Status update (campaign 2026-08-30): FIXED in both libraries (commit 35e61380); root cause was the -1 sequential-index sentinel entering the subtraction.

## F21 — reading a compressed record the build cannot decompress overreads the heap (extends F12)

- Observed (ASAN+UBSAN suite run): reading the golden gzip_le.evio with
  a cmake build (gzip compiled out) produces, before the misleading
  "arg null" error F12 records, a heap-buffer-overflow and then a SEGV
  inside RecordInput::getEvent's memcpy (RecordInput.cpp:207), fed by a
  signed-integer overflow building the event index
  (RecordInput.cpp:617: 0xBEBAFECA-sized "events"). Chain: the reader
  never checks that the record's codec is supported and parses the
  still-compressed bytes as an uncompressed record body.
- Severity: high (upgrades F12's low-medium) — a valid file crashes or
  silently corrupts a reader built without the codec; any absurd index
  value reaches the same unchecked memcpy.
- Reproducer: ASAN build, EvioReader over cases/java/gzip_le.evio →
  heap-buffer-overflow report; plain build reaches the F12 error only
  by luck of heap layout.
- Status: FIXED in PHASE1 with F12 (all three RecordInput codec
  dispatches throw before parsing when the codec is unavailable).

## F22 — composite swap performs misaligned 64/32-bit loads and stores (UB)

- Observed (UBSAN): CompositeData.cpp:2110 and :2133 — the format-driven
  swap walks the packed item stream with reinterpret-cast int64_t*/
  int32_t* pointers; composite packing only guarantees 4-byte (sometimes
  2-byte) alignment, so 8-byte items load misaligned. 14 reports across
  the trap set.
- Severity: low on x86 (works, slower); real breakage on
  strict-alignment platforms.
- Status: OPEN (recorded; a memcpy-based swap is the fix shape — PHASE3
  touches this hot path anyway, so defer unless the user insists).
- Status update (campaign 2026-08-30): FIXED — memcpy helpers at all seven sites (commit 2accb24d).

## F23 — Util::toIntArray underflows for inputs shorter than 4 bytes

- Observed: `for (uint32_t i = 0; i < dataLen-3; i+=4)` — with
  dataLen 0..3 the unsigned subtraction wraps to ~4 billion and the
  loop scribbles past both arrays until SIGSEGV (Util.h:141).
- Reachable from the public API: Reader::scanFile passes the trailer's
  index length straight in, so any v6 file whose header sets the
  trailer-with-index bit while the trailer carries an EMPTY index
  crashes the reader. EventWriter itself produces exactly that shape
  for a zero-event file (surfaced by the F17 fix); Java reads the same
  file without complaint.
- Severity: medium-high — reader crash on a coherent file shape.
- Reproducer: test "zero-event EventWriter leaves a readable empty
  file" (post-F17); or craft any file with bit 10 set and a 0-length
  trailer index.
- Status: FIXED in PHASE1 (guard added; own commit).

## F24 — "synced" EvioReader is not synchronized on the v6 path

- Observed (TSAN over the MT smoke set): four threads sharing one
  EvioReader constructed with synced=true race throughout
  Reader::getNextEvent / RecordInput::getEvent / FileEventIndex, and
  the result is functionally wrong — 21 events delivered from an
  18-event file (double delivery under TSAN scheduling; the plain
  build passes by luck).
- Severity: medium-high — the constructor advertises thread safety the
  v6 path does not provide (EvioReaderV6 appears not to take the mutex
  the v4 path uses).
- Status: OPEN — recorded with question Q9; a speculative concurrency
  fix is the least reviewable change this phase could make (phase
  rule), and the race signatures are baselined in tsan_baseline.txt.
  The shared-reader smoke case is tagged hidden ([.]) so the
  deterministic ledger never depends on scheduling luck; --tsan-mt
  still runs it.
- Status update (campaign 2026-08-30): FIXED — the lock guards were
  scoped inside their if-blocks and protected nothing, in BOTH V4 and
  V6; whole-method recursive-mutex locks now (commit 1658b608), plus
  the ctor arg-order bug that dropped the synced flag (fixed with F4,
  commit 91e28490). Shared synced reader now delivers 18/18.

## F25 — writer shutdown race in RecordSupply::errorAlert

- Observed (TSAN): EventWriter's RecordWriter::stopThread /
  waitForLastItem path races with RecordSupply::errorAlert during
  multithreaded-compression shutdown (1 signature, no functional
  failure observed).
- Severity: low-medium — shutdown-window race, output validated clean.
- Status: OPEN — baselined; Q9.
- Status update (campaign 2026-08-30): FIXED — disruptor fetch pinned + atomic alert-flag patch (commit e23c0968).

## F26 — EvioNode::extractEventNode returns a reference to a local

- Observed (ASAN, full-suite run): stack-use-after-return in
  Reader::scanUncompressedBuffer copying the shared_ptr returned by
  EvioNode::extractEventNode — both overloads return
  `std::shared_ptr<EvioNode> &` bound to a function-local
  (EvioNode.cpp:421, `auto node = createEvioNode(...); return
  extractNode(node, ...)`). The plain build works by stack-layout
  luck; under ASAN's fake stacks the buffer-backed compact reader
  test fails functionally.
- Severity: medium-high — UB on the main buffer-scan path of every
  v6 buffer read.
- Reproducer: ASAN build, run "buffer-backed compact reader agrees
  with the file readers".
- Status: FIXED in PHASE1 (both overloads return by value).

## F27 — ByteBuffer absolute read template does misaligned typed loads

- Observed (UBSAN, during the F22 fix): ByteBuffer.h:227 —
  `return *((T *) &buf[index + off])` loads double and int at offsets
  with no alignment guarantee for T. The write templates already use
  memcpy; only the read side was a typed load.
- Severity: low on x86 (works), real breakage on strict-alignment
  platforms; the read template is on the hot path of every getter.
- Status: FIXED in the campaign (memcpy read, commit b2819b99);
  verdicts unchanged, quick gate GREEN.

## F28 — buffer scans wrap at the 4 GiB buffer offset

- Observed: with F19's memory map making >4 GiB buffers reachable, the
  15.5 GB corpus file died mid-scan ('buffer not in evio/hipo format?
  magic int = 0x48') after ~4 GiB. Reader's buffer scans kept
  lenIndex and recordEndPos in uint32_t — the buffer-path sibling of
  F11's file-path wrap.
- Severity: high once buffers can exceed 4 GiB (they can, via F19's
  map); invisible before.
- Status: FIXED in the campaign (size_t, both scan variants; commit
  fbc20bdc). Regression coverage: the 4.4 GB large-file test now also
  compact-reads its artifact.

## F29 — intermediate split files carry an empty trailer index (silent read-side event loss)

- Observed: a 216-event splitting run at 2 KB split leaves 10 files;
  indexed reads recover 1 event (the final file's); a forced scan
  recovers all 216 — the data is on disk, the metadata lies. The file
  header sets trailer-with-index and a valid trailer position; the
  trailer's index length is 0.
- Root cause: CloseAsyncFChan stores the same shared recordLengths
  vector splitFile() clears (and the next file refills) immediately
  after hand-off; the closer thread writes the trailer index later,
  from the gutted vector. Also a data race on the vector.
- Why unnoticed: Java always force-scans files, so the Java reader
  recovers everything; only index-trusting readers (the C++ default
  scan) see the loss. The PHASE1 split test (F10) checked only for
  the crash, not conservation.
- Severity: high — silent event loss for every C++ consumer of split
  files written with a trailer index.
- Status: FIXED (campaign 2026-08-30): deep copy at hand-off
  (commit 1bc8f8f2); regression = the split-naming conservation test.
