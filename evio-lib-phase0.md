# evio-lib PHASE0 — the golden corpus

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / ASK / PARK / STOP, documentation, coding and git rules there stay in
force — including `{space}`, the workspace it anchors at
/work/space-evio-lib.
This file defines only the PHASE0 task.

## Goal

Create the ground truth every later phase measures against:

1. a verified evio feature tree derived from the format specs;
2. canonical-digest tools — one per library — that reduce any evio file
   to a comparable canonical form;
3. a golden set of small evio files covering the feature tree, each with
   a manifest;
4. a coverage matrix: which of the three libraries (C++, Java, C) can
   read/write which feature, with disagreements recorded as findings;
5. a finished evio4→evio6 converter (completing Jon Zarling's utility)
   and a converted pure-evio6 SRO corpus from the Boyarinov data.

The library is not modified in this phase. Bugs and gaps you find are
findings to report ({space}/reports/phase0_findings.md), each also
indexed in {space}/reports/FINDINGS.md. This phase opens the numbering
at F1.

## Starting knowledge (verify before load-bearing use)

Pre-made survey drafts in {space}/notes/ — each produced by
automated survey, cited to sources, and to be spot-checked before you
lean on it:

- feature-tree-draft.md — the format feature tree (105 leaves) extracted
  from doc/users_guide/evio_Users_Guide.pdf and
  doc/format_guide/evio_Formats.pdf, with the known spec discrepancies
  flagged at the bottom, each with a recorded preferred resolution.
- library-survey.md — the C++ library map (readers/writers/record
  layer/infrastructure, shared v4/v6 paths, build system).
- crosscheck-capabilities.md — Java/C/C++ capability matrix draft. Key
  claims to verify early: the C library reads v6 only uncompressed and
  ignores v6 dictionaries; gzip is compiled out of cmake C++ builds;
  java/jars/jevio-6.2.0-all.jar runs without building;
  org.jlab.coda.hipo.Evio6Converter is a working Java CLI converter.

Facts about the SRO data (probed and sourced; details + evidence in
{space}/notes/sro-format-and-converter.md, background in
/work/space/notes/data-format-observed.md):

- /data/sro_boyarinov_data_2026/sro_000791.evio.0000[0-3] carry EVIO4
  8-word block headers (version word exactly 0x00000004, no bit-info
  bits — the last-block bit is never set; magic 0xc0da0100,
  little-endian, ~2 MB blocks, 10—11 events of 163—196 KB per block) —
  a writer mistake: per its author the format's "spirit is EVIO6".
  The container IS readable as v4 by the stock EvioReader — Jon
  Zarling's tools prove it on these exact files. The payload banks are
  CODA streaming structures (0xff60 aggregated frame sets, leaf banks
  typed 0x00/unknown).
- The 0x42 AIS segment is degenerate CONTENT (one stream's
  `(rocid<<16)|status` entry replicated into all 24 slots), an
  aggregator bug; every length field is self-consistent and no parser
  breaks on it. Payload content is NEVER corrected by any tool in this
  project: container conversion only.
- Files 00000—00002 end with one truncated tail block (writer
  interrupted); 00003 ends clean. The stock v4 reader swallows a
  truncated tail SILENTLY (clean EOF) — dropping the complete leading
  events still inside the partial block. The converter must do better:
  detect the tail (sum of block lengths vs file size), report it, and
  salvage the complete leading events (record the decision and counts).
- The four files stripe one run round-robin at frame granularity
  (frame number ≡ file index mod 4). Conversion is per-file; no merging.

## Step 0 — environment and access proof (first milestone)

1. Create the phase branch `ai/phase0-gold-set` from `main` in /work/evio
   and in /work (Git section). Build the C++ and C libraries with cmake,
   configured `-DMAKE_EXAMPLES=1` (the one registered ctest's
   binary is only built under that flag — see library-survey.md §4) and
   an explicit `-DCMAKE_BUILD_TYPE=RelWithDebInfo`; run the registered
   ctest. Verify the Java jar runs (`java -cp
   java/jars/jevio-6.2.0-all.jar org.jlab.coda.hipo.Evio6Converter` with
   no args should print usage). Install a JDK if the container lacks one.
   Record everything, including the exact configure lines, in
   {space}/notes/ENVIRONMENT.md.
2. Record `df -h /data` and the projected corpus footprint in
   ENVIRONMENT.md: source 62 GB stays; converted uncompressed + LZ4
   variants add up to ~80 GB if all four files are converted; the Java
   cross-conversion validation temporaries add up to ~31 GB at peak
   (deletable after digest comparison); reserve ~25 GB headroom for
   PHASE2 workloads and bench outputs. If the projection does not fit
   comfortably, apply the LZ4-only fallback for files 00001—00003 now,
   as a recorded decision — before any conversion, never as an ENOSPC
   surprise.
3. Prove SRO access through the library: a 20-line probe using EvioReader
   on sro_000791.evio.00000 — read the first ~100 events, print count and
   first-event tag (expected to work; Jon's tools use this exact API on
   these exact files). Never call getEventCount() on these files — on
   the sequential v4 path it pre-scans the whole 15.5 GB. If the probe
   fails anyway: PARK with the evidence and your proposed path;
   converter work freezes, feature-tree and golden-set work continue.

**Priority order for the phase** (an interrupted run must leave the
right halves finished — later phases block on tools, corpus and golden
files, and only lastly on the completed matrix): work item 2 (canon
tools) → 6 (converter + file 00000 corpus) → 4 (golden set) → 1 (tree
verification, which can interleave with 4) → 3 and 5 (audit + matrix
fill). STATUS.md states at all times which deliverables are complete
and verified.

## The work

### 1 — verify the feature tree

Check sections A—I of feature-tree-draft.md against the two spec PDFs:
every leaf gets an explicit verdict — confirmed (keep the citation),
corrected (fix it, note the correction), or removed. Work per section
from one text extraction per cited page range, never one PDF lookup per
leaf — the citations cluster. **Numbering is inherited from the draft
and never shifts: a removed leaf keeps its number as a tombstone entry
marked removed** — other files already cite draft numbers. Section J
(CODA payload conventions) is informational for this project: carry it
as draft with a one-line note; no golden case or gate consumes it.
Resolve the flagged spec discrepancies the tolerant way — a reader
accepts both readings; a writer emits the resolution already recorded
at the bottom of the draft (record word 9 per the format guide; the
file index as (length, count) pairs matching the trailer index) — and
record each resolution in DECISIONS.md. Freeze the result as
{space}/notes/feature_tree.md — later phases cite leaf numbers
from it, so numbering is stable from here on.

### 2 — canonical-digest tools

One small program per library, each using that library's own public read
API (independence is the point — do not port one implementation from
another):

- `evio_canon_cpp` (C++, in the evio repo utils on the phase branch),
- `EvioCanon.java` (compiled against the jar),
- `evio_canon_c` (C API).

Each reads an evio file — the C++ and Java tools also accept a raw
record-stream/buffer dump (the library's buffer-target write path
produces a different layout, and PHASE1 must be able to canonize it) —
and emits the canonical form defined in
{space}/notes/CANON_FORMAT.md. Write CANON_FORMAT.md first; it is
working text while the three tools are brought to mutual agreement on
the validation files, and it FREEZES the moment that agreement is
recorded — BEFORE any digest lands in a persistent manifest (the
converter validation and the golden set both consume the frozen form).
After the freeze, changing it is the gate-change row.

Requirements for the canonical form:

- **Two named digest profiles.** CONTENT: event count, dictionary
  content normalized, first-event digest, and per event the structure
  tree in DFS order (tag, num, type, data length, pad per node) with a
  payload digest per leaf — invariant to byte order and to container
  framing. FULL: CONTENT plus container facts (version, endianness as
  written, record/block count). Every comparison in this project names
  its profile: equivalence of the same physical file uses FULL;
  write-equivalence and converter validation use CONTENT.
- **Payload digests are computed over byte-order-normalized bit
  patterns of the decoded values — never over text renderings.** The
  known traps, each of which must be handled and covered by a
  validation file: Java has no unsigned types (digest the bit pattern,
  not the printed number); float/double are digested as their IEEE bit
  patterns so NaN payloads, -0.0 and denormals are stable; type 0x0
  (unknown32) is digested over raw bytes AS STORED — the spec says it
  is never swapped, so the byte-order-invariance promise applies to
  decodable types only; padding bytes are excluded from payload digests
  (masked via the header pad field); string arrays are digested as the
  decoded string list under the `\4` termination rule; composite data
  is digested per its parsed format string.
- The C library exposes no structure tree — its canon output is the
  shared subset: file metadata plus a per-event digest of the event
  byte array exactly as the library's read API returns it (after the
  library's own type-aware swap to local order), with pad regions
  masked. Locating pad fields needs a minimal header walk the C API
  does not provide — the C canon may implement one solely for pad
  masking; independence applies to the event-byte delivery path
  (ev_read), not to pad location. The C++ and Java tools emit the
  shared subset too. The shared subset compares libraries on the SAME
  file only; cross-byte-order equivalence claims are made only on the
  typed CONTENT digests (a documented hole for the C tool).
- The validation set (hand-built, before any golden generation) must
  include: unsigned extremes, NaN/±0.0 floats, odd-length short and
  char banks (pad discrimination), a string array, a composite bank,
  an unknown32 bank, and both byte orders. All three tools must agree
  on it before CANON_FORMAT.md freezes.

### 3 — implementation audit

Walk the feature tree; for each leaf record what each library implements
(read and write separately), with evidence (code reference or a
one-line probe). Start from crosscheck-capabilities.md, verify its
claims, and extend to full leaf granularity. Output BOTH forms:
{space}/reports/phase0_matrix.md (human-readable, with the
not-implemented report section) AND
{space}/notes/capabilities.yaml (machine-readable: library ×
leaf × read/write → supported | hole with finding number) — PHASE1's
harness consumes the yaml directly, so scoping never depends on parsing
prose.

### 4 — the golden set

Small files (KB—MB), deterministic (fixed seeds and fixed content — no
timestamps, no randomness without a recorded seed), generated by TWO
independent generator programs — one C++ (the library's writers), one
Java (the reference writers) — producing the same logical content per
case, so PHASE1 gets write-path crosses for free. Coverage:

- every writable feature leaf per the draft capability matrix
  (crosscheck-capabilities.md) — confirmed and back-filled during item
  3, whose completed capabilities.yaml is reconciled against the golden
  set in item 5 — including: both byte orders; uncompressed + LZ4 + LZ4_BEST; dictionary; first event;
  dictionary + first event together; append mode; splitting (a
  multi-file golden case with naming per spec); trailer with and
  without index; single-record and many-record files; deep nesting; all
  leaf data types; padding edge cases (1/2/3-byte tails of char data,
  odd shorts); string arrays with the `\4` termination rule; composite
  data (several format strings, N/n/m multipliers); zero-event file;
  one-huge-event file (larger than the default record buffer);
- gzip golden files ALWAYS, generated by the Java writer (one-sided
  provenance in the manifest — cmake C++ builds compile gzip out, and
  what the C++ library does when it meets codec 3 must be pinned as a
  finding, never left unexercised);
- buffer-target output cases: EventWriter-to-buffer and
  Writer-to-buffer dumps (dictionary/first event land in the first
  record's user header instead of the file header — feature leaves
  22/33/58), saved as blobs for the canon tools' buffer mode;
- v4 golden files via EventWriterV4 and the Java v4 writer (the full-
  surface net of PHASE1 protects v4 too);
- one v1—3 legacy sample from a small deterministic python generator
  you write from the spec (leaf 95: fixed 8192-word blocks, Start/End
  words, and at least one event SPANNING a block boundary — no library
  can write this era, but EvioReaderV4's v1—3 branch must stay
  protected because shared code sits under it);
- HIPO-flavored cases (file-level index array, pad2 ≠ 0) only if the
  Java hipo writer yields them cheaply — else document the gap.

Every golden file gets a manifest row in
{space}/golden_manifest/manifest.yaml: path, generator + args +
seed, lib_git_sha of the generating build, feature leaves covered,
sha256, event count, canonical digests (CONTENT and FULL). Golden files
live in /data/evio-lib/golden/ and are regenerable from the committed
generators; the manifest in the repo makes tampering visible.

### 5 — read cross-check (matrix fill)

Run every canon tool over every golden file it should support (per
capabilities.yaml); compare digests pairwise. Fill the matrix cells:
OK / DISAGREES(finding #) / FAILS(finding #) / N-SUPPORTED. Every
disagreement or failure becomes a numbered finding in
{space}/reports/phase0_findings.md with the smallest reproducing
file + command pair. The spec arbitrates who is wrong. Where the spec
is silent: for v6 behaviors the Java reference implementation is the
working default; for v1—4 legacy behaviors the C library is the working
default — it wrote the files that exist in the wild. Do not fix any
library.

### 6 — finish the converter, build the SRO corpus

Jon Zarling's evio_convert_format.cpp (branch `evio-6-hallb-sro`; also
review his evio_check_hallb_sro.cpp for quirk handling worth keeping —
and note his checker's `-o` option constructs the v6 EventWriter while
claiming EVIO-4 output: record that as a finding) is the starting
point — cherry-pick onto the phase branch, keep his authorship in the
provenance, and finish it into a production tool. The gap analysis in
sro-format-and-converter.md §4 is your work list; the requirements:

- **Container conversion only**: every event's payload bytes pass
  through unmodified; order preserved; no payload fixes, no filtering.
- **Stream-copy, not tree-rebuild**: the current parseNextEvent →
  writeEvent loop builds and re-serializes a full shared_ptr tree per
  ~180 KB event — the known slow path. Event bytes are format-identical
  between a v4 block body and a v6 record payload; copy event byte
  ranges (raw block walk or the compact reader). Never call
  getEventCount().
- Propagate the SOURCE byte order to the output (the current code
  writes ENDIAN_LOCAL — correct on this data only by coincidence).
- Streams a 15.5 GB file with bounded memory; progress + MB/s line per
  N blocks; a --limit N smoke mode; refuses to overwrite without a
  flag; error messages name the failing block/event.
- Truncated tail: detect (sum of block lengths vs file size), report,
  salvage the complete leading events of the partial block, count both
  (salvaged events, dropped bytes) into the corpus manifest.
- Output evio6 with selectable compression (uncompressed, LZ4) and a
  selectable output byte order (default: propagate the source order —
  the override exists so validation 4 can match the Java conversion's
  order); record sizing configurable, default chosen for comparability
  with the source blocking (~2 MB / ~11 events) and recorded in
  DECISIONS.md; no dictionary and no first event (the sources have
  none — verify, and error if one appears).
- Multi-file: converts each input file to a matching output name under
  /data/evio-lib/corpus/ (per-stripe outputs; striping documented in
  the manifest).

**Validation** — mandatory on file 00000 AND file 00003 before the
corpus counts as an artifact. The stock readers silently drop 00000's
truncated tail, so the comparisons are scoped explicitly:

1. **Counts**: events out = complete-block events + salvaged tail
   events, matching the converter's own reported counts. (A stock
   reader of the source sees only the complete-block events — that
   number is recorded too.)
2. **Prefix equivalence**: over the complete-block event prefix — the
   events every stock reader sees — the canon CONTENT digest sequence
   of the source (read as v4) equals that of the converted file (read
   as v6), in order.
3. **Salvaged-tail check** (00000—00002 only): the salvaged events pass
   a self-consistent bank-length walk, and their digests are recorded
   in the corpus manifest next to the salvaged-event and dropped-byte
   counts.
4. **Independent cross-conversion**: convert the same file with the
   Java Evio6Converter and compare canonical CONTENT digests of the two
   conversions over the shared (complete-block) prefix. The payloads
   are unknown32 (digested as stored bytes), so first verify both
   conversions carry the same byte order — use the C++ converter's
   byte-order override to match the Java output. If the orders cannot
   be matched, compare anyway and note it: a compliant writer never
   swaps unknown32 payload bytes, so a mismatch on same-order events
   indicts a swap bug, and an order difference alone is recorded, never
   silently excused.
5. On file 00003 (clean tail) checks 1, 2 and 4 must hold with no
   prefix carve-out — full equality end to end.

Deliver: converted file 00000 uncompressed + LZ4 and converted file
00003 (mandatory), files 00001—2 as budget allows; manifest rows for
each in {space}/golden_manifest/corpus.yaml — the committed
corpus manifest phases 1 and 2 verify against — (source file, tool
version = commit, lib_git_sha, truncated-tail counts, sha256, event
count, canonical digests).

## Phase-specific decision rows

- A golden case crashes or misbehaves in a library → the library-bug row:
  finding + matrix cell, keep going. If it blocks generating that case
  entirely, generate with the other library and record the one-sided
  provenance in the manifest.
- The spec and all implementations disagree with each other three ways →
  PARK with the evidence; freeze that leaf's golden cases; continue.

## Done criterion

feature_tree.md frozen (A—I verdicts complete); canon tools built for
all three libraries and mutually validated on the trap-covering
validation set; CANON_FORMAT.md frozen; golden set generated with
complete manifests (gzip and v1—3 cases included); phase0_matrix.md +
capabilities.yaml filled with findings recorded and indexed in
FINDINGS.md; converter finished
with its validations green on files 00000 and 00003; converted corpus
files manifested in /data/evio-lib/corpus/; phase0_report.md written
(tree status, matrix summary, findings, corpus inventory, converter
design notes); everything committed per the git rules. Set STATUS.md
line 1 to `PHASE0 DONE — report at ...`, end the run. Before ending,
run the ASK sweep from the common rules: every open decision the user
should make about the tree, the canon format, the findings, the converter
or the corpus goes into {space}/QUESTIONS.md as a plain question.
