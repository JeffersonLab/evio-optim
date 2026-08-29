# PHASE0 report — the golden corpus

One-line summary: all six phase deliverables landed — frozen feature
tree, three mutually-validated canon tools with a frozen canonical
format, a 44-case golden set from two independent generators, a filled
capability matrix, a finished streaming converter, and a validated
pure-evio6 SRO corpus — with 14 library findings recorded along the way.

## Deliverable status

| Deliverable | Status |
|---|---|
| feature_tree.md (item 1) | FROZEN — 96 leaves verified A–I, all confirmed; a 4th spec discrepancy found and resolved (trailer bit 9 vs UG prose bit 10); section J carried as draft (informational) |
| Canon tools + CANON_FORMAT.md (item 2) | FROZEN — evio_canon_cpp / EvioCanon.java / evio_canon_c byte-identical on the trap-covering validation set (canon_check.sh: ALL CHECKS PASS) |
| Implementation audit (item 3) | DONE — notes/capabilities.yaml (96 × 3 × read/write) + reports/phase0_matrix.md |
| Golden set (item 4) | DONE — 44 manifest rows (golden_manifest/manifest.yaml); C++/Java generator pairs CONTENT-identical on all 20 shared cases; gzip + split Java-one-sided (F12/F10); spec-derived v1–3 sample with a block-spanning event; HIPO, buffer-dump, trailer-index, append, huge-event, zero-event cases |
| Read cross-check (item 5) | DONE — 107 comparison cells OK, 0 DISAGREES, 12 FAILS each mapped to a finding or documented hole |
| Converter + SRO corpus (item 6) | DONE — see below |

## The converter (evio_convert_format, rewritten)

Started from Jon Zarling's utility (cherry-picked with authorship
preserved), finished as a streaming production tool:

- Raw v4 block walk; event byte ranges stream-copied into v6 records —
  no object tree, no getEventCount. 15.5 GB in ~28 s (~560 MB/s);
  LZ4 in ~43 s. Bounded memory (one block + writer buffers).
- Source byte order propagated (override flag exists; validated BE
  round-trip on the smoke sample).
- Truncated tails detected (block-length sum vs file size), reported,
  and their complete leading events salvaged with per-file accounting.
- Record sizing default 2 MiB / 11 events mirrors the source blocking
  (DECISIONS.md D9); dictionary/first-event sources are refused by
  design (the SRO files have neither — verified).
- Design notes: events are copied into per-event buffers because
  EventWriter::writeEvent retains the passed ByteBuffer (F8);
  progress + MB/s every N blocks; overwrite guard; errors name the
  failing block/event.

## SRO corpus (all four stripes, uncompressed + LZ4)

/data/evio-lib/corpus, manifested in golden_manifest/corpus.yaml.
Validation (frozen canon CONTENT profile; Java canon reads the big v6
outputs because of F11):

| file | stock-reader events | salvaged | dropped bytes | validation |
|---|---|---|---|---|
| 00000 | 86792 | 2 | 155656 | counts + prefix + LZ4 ≡ uncompressed + Java cross-conversion: PASS |
| 00001 | 86795 | 10 | 159240 | counts + prefix + LZ4: PASS |
| 00002 | 86782 | 8 | 80000 | counts + prefix + LZ4: PASS |
| 00003 | 86801 | 0 | 0 | FULL end-to-end equality + Java cross-conversion: PASS |

The Java cross-conversion (validation 4) uses
scripts/java/JavaCrossConvert.java because the library's own
Evio6Converter drops the last event and strips bank headers (F14);
both conversions carry the source (little-endian) byte order, so the
unknown32 comparison is same-order as required.

## Findings (reports/phase0_findings.md)

14 findings; the ones that bite hardest for later phases:

- **F11** C++ v6 reader fails at the 4 GiB file offset — no large v6
  file is readable; PHASE2/3 large-file read benchmarks are blocked on
  it unless worked around.
- **F2** C++ getFloatData/getDoubleData silently corrupt values from
  byte-swapped files (SWAP_32 on a float is a value conversion).
- **F5** C library segfaults swapping composite banks in place —
  opposite-endian composite files are unreadable through evRead.
- **F10** C++ file splitting segfaults in the async FileCloser.
- **F8** EventWriter::writeEvent retains the caller's ByteBuffer.
- **F14** Evio6Converter is not a faithful converter.
- Plus: F1 Java composite-write crash, F3/F4 record-count API
  disagreements, F6 checker -o mislabel, F7 CLI quirk, F9 zero-event
  close NPE, F12 gzip error mislabel, F13 v1–3 hasFirstEvent segfault.

No library code was fixed (phase rule); every hole is a matrix cell.

## Where things live

- Frozen ruler docs: notes/feature_tree.md, notes/CANON_FORMAT.md.
- Decisions: notes/DECISIONS.md (D1–D12).
- Gates, regenerable: scripts/canon_check.sh (canon agreement),
  scripts/matrix_check.sh (item 5), scripts/validate_corpus.sh (item 6),
  scripts/manifest_gen.py + corpus_manifest.py (manifests).
- Golden data: /data/evio-lib/golden/cases/{cpp,java}/ + v13_legacy;
  corpus: /data/evio-lib/corpus. Both regenerable from committed tools;
  manifests make tampering visible.
- Environment: notes/ENVIRONMENT.md (builds, JDK, disk budget).

## Recommended next steps (not started, per protocol)

- PHASE1 should treat F2, F5, F10, F11 as the first regression targets;
  capabilities.yaml already scopes them.
- The v4 first-event write path (leaf 94) and C buffer/socket read
  paths (evOpenBuffer/evOpenSocket) are unexercised by the golden set —
  candidates for PHASE1 extension.
