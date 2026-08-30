# PHASE0 findings — library bugs and disagreements

Each finding: number, library, severity, minimal reproducer, evidence.
Libraries are never fixed in this phase.

## F1 — Java: CompositeData write path crashes on single-element parenthesized formats

- Status: FIXED in PHASE1 (sentinel bounded by the item list; see
  space-evio-lib/reports/phase1_fixes.md).

- Library: Java (jevio 6.2.0 jar AND current main source).
- Severity: medium — any composite built through `CompositeData.Data`
  with a format like `n(S)` or `m(C)` cannot be written.
- Reproducer: build `CompositeData.Data`, `addn((short)3)`,
  `addShort(new short[]{-1,0,7})`, construct
  `new CompositeData("n(S)", 0x23, data, 0x24, 2, ByteOrder.BIG_ENDIAN)`
  → `IndexOutOfBoundsException: Index 4 out of bounds for length 4`.
- Cause (src/main/java/org/jlab/coda/jevio/CompositeData.java): in
  `dataToRawBytes`, a format element that is both the first after its
  left parenthesis and the last before the closing parenthesis takes the
  "end of format" branch that sets `ncnf = 999999999` (repeat until data
  exhausted). The inner write loop (`for j < ncnf`) has no bounds guard
  on `dataItems`, so instead of stopping at data exhaustion it reads past
  the list and throws. Formats whose parenthesized group has two or more
  elements (`N(I,F)`) avoid the branch (the same-index conditions cannot
  both hold) and work.
- Note: the raw-bytes READ path bounds itself by byte count and is
  expected to parse such formats; to be verified in the item 3 audit.
- Status: workaround in the validation/golden generators — parenthesized
  groups always carry at least two format elements.

## F2 — C++: getFloatData/getDoubleData corrupt values on byte-swapped files

- Status: FIXED in PHASE1 (bit-pattern decode; see
  space-evio-lib/reports/phase1_fixes.md).

- Library: C++ (src/libsrc++, current main).
- Severity: high — float and double payloads read from a file whose byte
  order differs from the host decode to garbage (observed: all zeros),
  silently.
- Reproducer: write FLOAT32 bank {0, -0.0, NaN, …} into a BIG_ENDIAN v6
  file (Java writer) on a little-endian host; stored bit patterns verified
  identical to the little-endian twin file. C++
  `EvioReader.parseNextEvent()` + `getFloatData()` returns all zeros;
  the little-endian twin returns correct values.
- Cause: `BaseStructure::getFloatData` (BaseStructure.cpp:1892-1911) does
  `dat = SWAP_32(dat)` on a `float` variable. `SWAP_32` (ByteOrder.h:27)
  starts with `(uint32_t)(x)` — a float→int VALUE conversion, not a bit
  reinterpretation — then the swapped integer converts back to float by
  value. Both conversions destroy the bit pattern. `getDoubleData` has
  the same defect with `SWAP_64`. Integer getters are unaffected
  (integer casts are bit-preserving).
- Scope note: composite data on swapped files decoded correctly in the
  same test (its swap runs through a different path), and integer/char/
  string types agree across byte orders.
- Status: the C++ canon tool decodes float/double from getRawBytes with
  an explicit bit-level swap so the ruler measures file content, not this
  bug. Library not fixed (phase rule).

## F3 — C++: EvioReaderV4::getBlockCount returns 0 on the v4 random-access path

- Library: C++ (src/libsrc++/EvioReaderV4.cpp:1434-1456).
- Severity: low — wrong metadata, data reads unaffected.
- Reproducer: open a 2-block v4 file (18 events + empty last block) with
  EvioReader, read to EOF, call getBlockCount() → 0. The member is never
  assigned on the v4 path; only the v1–3 heuristic
  (`fileBytes/firstBlockSize`) ever sets it.
- Java on the same file reports 1; the file physically holds 2 blocks.
- Status update (campaign 2026-08-30): FIXED — signed sentinel restores the sequential estimate (commit 3926960b).

## F4 — record/block-count APIs disagree across libraries and with the file

- Libraries: C++ and Java.
- Severity: low — metadata only.
- Observed on the validation set: v6 file with 1 data record + 1 trailer:
  C++ getBlockCount=1, Java getBlockCount=2 (counts the trailer). v4 file
  with 1 data block + 1 empty last block: C++ 0 (F3), Java 1 (skips the
  empty block), file holds 2.
- Status: the canon FULL profile counts records by walking container
  headers directly (CANON_FORMAT.md), so the canonical form reflects the
  file rather than either API.
- Status update (campaign 2026-08-30): FIXED — forced scans skip the trailer, matching the indexed scan and the chosen data-record semantic; C++ v6 ctor arg-order bug fixed too (commit 91e28490).

## F5 — C: in-place composite swap segfaults (any composite bank from an opposite-endian file)

- Status: FIXED in PHASE1 (dest no longer advanced on the in-place
  path; see space-evio-lib/reports/phase1_fixes.md).

- Library: C (src/libsrc/evioswap.c).
- Severity: high — evRead/evReadAlloc crash (SIGSEGV) on any event
  containing a composite bank when the file's byte order differs from the
  host. Both v4 and v6 containers affected.
- Reproducer: write a composite bank into a BIG_ENDIAN file on a
  little-endian host (Java writer), then `evOpen` + `evReadAlloc` the
  event → segfault in `swap_int32_t` called from `swap_composite_t`
  (evioswap.c:600) with `dest=0x28`.
- Cause: `swap_composite_t` (evioswap.c:579+) supports in-place swapping
  via `dest == NULL` (`inPlace` flag, local alias `d`), but several calls
  inside its loop still index the raw `dest` pointer
  (`swap_int32_t(data, 1, dest)`, `&dest[1]`, …). With dest NULL those
  compute addresses like 0x28 and write there. The in-place path — the
  one evRead uses — can never have worked for composite data.
- Status: recorded; C canon coverage of byte-swapped composite files is a
  documented hole (matrix cell FAILS(F5)). Library not fixed (phase rule).

## F6 — branch tool: evio_check_hallb_sro `-o` writes EVIO6 while claiming EVIO-4

- Location: branch evio-6-hallb-sro, src/utils/cpp/evio_check_hallb_sro.cpp
  (usage :89, "Writing EVIO-4 output" :519, commit 4ff8e4a1).
- Severity: low (utility mislabeling, not library code).
- `createWriter` (:127-154) constructs `EventWriter`, which writes only
  version 6 (EventWriter.h:68); the v4 writer is the separate
  `EventWriterV4` class. Files produced through `-o` are EVIO6 mislabeled
  as v4.

## F7 — Java: Evio6Converter CLI usage text unreachable with 0 args

- Location: src/main/java/org/jlab/coda/hipo/Evio6Converter.java:137-166.
- Severity: note only. With no arguments it opens a hardcoded
  `./clas_000810.evio.324`; 1–3 args print usage; only ≥4 args run as a
  real CLI. Documented because the crosscheck draft claimed 0 args prints
  usage.

## F8 — C++: EventWriter::writeEvent(shared_ptr<ByteBuffer>) retains the buffer after returning

- Status: RESOLVED in PHASE1 — retention refuted (writeEvent copies
  synchronously; contract pinned by two tests). The underlying trap is
  the ByteBuffer wrap constructor's silent delete[] ownership, now
  documented; see space-evio-lib/reports/phase1_fixes.md.

- Library: C++ (src/libsrc++/EventWriter.cpp).
- Severity: medium — an API-contract trap, silent memory corruption.
- Observed: the SRO converter wrapped each event's bytes in a
  non-owning ByteBuffer (`isMappedMem=true`) around a reused block
  buffer and passed it to writeEvent. Conversion segfaulted after ~130
  blocks with the source pages already unmapped — the writer still held
  a reference to buffer memory that had been reused/freed. Copying each
  event into its own ByteBuffer removes the crash with no other change.
- Implication: writeEvent does not always finish consuming the passed
  buffer before returning; callers must treat the buffer as handed over.
  Nothing in EventWriter.h documents this.

## F9 — Java: EventWriter.close() NPEs when no event was ever written to a file

- Status: FIXED in PHASE1 (deferred file creation performed in
  close(); see space-evio-lib/reports/phase1_fixes.md).

- Library: Java (EventWriterUnsync.writeTrailerToFile:4694 via close:2334).
- Severity: medium — a zero-event file cannot be produced through the
  file-target EventWriter; close() throws
  NullPointerException ("asyncFileChannel is null") instead of writing
  an empty file with a trailer.
- Reproducer: construct a file EventWriter (big constructor,
  uncompressed), write no events, call close().
- Status: golden case zeroev_le.evio is generated through the hipo
  Writer class instead (provenance recorded in the manifest).

## F10 — C++: EventWriter file splitting segfaults in the async FileCloser

- Status: FIXED in PHASE1 (two null-deref sites on the no-ring split
  path; see space-evio-lib/reports/phase1_fixes.md).

- Library: C++ (src/libsrc++/FileWritingSupport.h:171,
  RecordRingItem.cpp:162).
- Severity: high — any file-splitting EventWriter run crashes the whole
  process after producing the split files.
- Reproducer: EventWriter with split=2048, recordBytes=4096,
  recordEvents=10; write 200 small events; close. A background
  `FileCloser::CloseAsyncFChan::run` thread calls
  `RecordRingItem::getSequence()` on a null item and segfaults.
- The split output files themselves are written before the crash, but no
  process can survive it, so the C++ golden split case is dropped: the
  split golden case is generated by the Java writer only (one-sided
  provenance recorded in the manifest, per the phase's library-bug rule).

## F11 — C++: v6 sequential reader fails past the 4 GiB file offset

- Library: C++ (src/libsrc++ v6 read path — EvioReaderV6/Reader).
- Severity: high — no evio6 file 4 GiB or larger can be read to the end;
  the reader throws "Bad Magic Word" / "buffer not in evio/hipo format?"
  when its read position crosses 4 GiB.
- Evidence (converter-produced v6 files from the same code path, full
  sequential canon read): 2.95 GB file reads fully (16494 events);
  4.138 GB reads fully (23086 events); 4.298 GB fails mid-read;
  15.5 GB fails. The failure boundary brackets 2^32 bytes = 4.295 GB —
  a uint32 file-offset/length computation in the scan.
- The files themselves are valid: an independent record-chain walk
  traverses all records to a clean EOF, and the Java reader reads them.
- Impact on this phase: corpus validation uses the Java canon tool for
  files ≥ 4 GiB. PHASE2/3 large-file benchmarks on the C++ v6 read path
  are blocked on this finding unless worked around.
- Status: FIXED in PHASE1 (Reader::scanFile record position widened to
  size_t; see space-evio-lib/reports/phase1_fixes.md).

## F12 — C++ (cmake build): gzip-compressed v6 files fail with an unrelated error message

- Status: FIXED in PHASE1 (unsupported codec now throws a naming error
  before any parsing — also closes F21's heap overread; the codec
  itself stays unsupported in cmake builds).

- Library: C++ built via cmake (USE_GZIP is set only by the scons build).
- Severity: low-medium — expected lack of support, but the failure mode
  is a misleading exception, not a "compression type unsupported" error.
- Reproducer: read golden gzip_le.evio (codec 3, written by the Java
  library; Java reads it back correctly, content equal to the
  uncompressed twin) with the cmake-built C++ EvioReader → throws
  "arg null or too little data".
- Pinned per the phase spec: what the C++ library does when it meets
  codec 3 is now recorded; matrix cell FAILS(F12).

## F13 — C++: hasFirstEvent/getFirstEvent crash on v1-3 files

- Status: FIXED in PHASE1 (missing return in the v<4 branch; see
  space-evio-lib/reports/phase1_fixes.md).

- Library: C++ (src/libsrc++/EvioReaderV4.cpp:429).
- Severity: medium — segfault, not an exception, on a legal API call.
- Reproducer: open a spec-conformant v1-3 file (golden v13_legacy.evio),
  read it, call hasFirstEvent() → SIGSEGV: `firstBlockHeader4` is only
  populated on the v4 path, and the v1-3 path leaves it unset, so
  `firstBlockHeader4->hasFirstEvent()` dereferences a null/uninitialized
  pointer. Java returns false on the same file.
- The v1-3 EVENT reading itself works: all 3 events (one spanning the
  8192-word block boundary) parse and digest identically to Java.
- Workaround in evio_canon_cpp: hasFirstEvent is only consulted for
  version ≥ 4 (v1-3 has no first-event concept).

## F14 — Java: Evio6Converter is not a faithful container converter

- Status: FIXED in PHASE1 (loop bounds + full-event serialization via
  parseNextEvent; see space-evio-lib/reports/phase1_fixes.md).

- Library: Java (src/main/java/org/jlab/coda/hipo/Evio6Converter.java).
- Severity: high for anyone using it as a converter.
- Two defects, verified on sro_000791.evio.00000:
  1. The 4-argument convert() used by its main() writes
     `event.getRawBytes()` — the DATA REGION of each event, without the
     top-level bank header — so every converted "event" is structurally
     different from the source (canon digests differ on all events).
  2. Both convert() variants loop `for (i = 1; i < nevents; i++)`,
     converting nevents−1 events: the LAST event is silently dropped
     (observed: 86791 written vs 86792 readable).
  It also calls getEventCount() up front — the full-file pre-scan.
- Impact: phase0 validation 4 (independent cross-conversion) uses a
  minimal replacement, scripts/java/JavaCrossConvert.java — stock
  EvioReader sequential read, full event bytes via BaseStructure.write,
  hipo Writer output — instead of Evio6Converter.
