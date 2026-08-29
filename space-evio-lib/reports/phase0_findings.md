# PHASE0 findings — library bugs and disagreements

Each finding: number, library, severity, minimal reproducer, evidence.
Libraries are never fixed in this phase.

## F1 — Java: CompositeData write path crashes on single-element parenthesized formats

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

## F5 — C: in-place composite swap segfaults (any composite bank from an opposite-endian file)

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
