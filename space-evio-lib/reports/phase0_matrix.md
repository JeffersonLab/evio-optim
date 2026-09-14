# PHASE0 capability & cross-check matrix

Machine-readable twin: notes/capabilities.yaml (library × leaf ×
read/write; PHASE1 scopes from it). Leaf numbers cite the frozen
notes/feature_tree.md. Findings: reports/phase0_findings.md.

## Library capability summary

| Capability | C++ (cmake) | Java | C |
|---|---|---|---|
| v1–3 read | YES (golden v13: 3 events incl. spanning; F13: hasFirstEvent segfaults) | YES | YES |
| v4 read | YES | YES | YES (incl. dictionary via evGetDictionary — probed) |
| v4 write | YES (EventWriterV4; golden v4_le/be/dict) | YES | NO — single write path emits v6 only |
| v6 read uncompressed | YES for files < 4 GiB; **F11: fails at the 4 GiB offset** | YES (validated to 15.5 GB) | YES (structure-blind: event bytes only) |
| v6 read LZ4 | YES | YES | NO — loud S_EVFILE_BADFILE (verified) |
| v6 read gzip | NO — F12 (compiled out, misleading error) | YES | NO |
| v6 write uncompressed | YES | YES | YES |
| v6 write LZ4/LZ4_BEST | YES | YES | NO |
| v6 write gzip | NO (cmake) | YES (golden gzip_le, deterministic) | NO |
| dictionary read | YES (v4+v6) | YES | v4 only; v6 ignored (probed: len 0) |
| dictionary write | YES | YES | NO (evWriteDictionary unimplemented) |
| first event write | file YES / buffer untested | file YES / **buffer NO** (setFirstEvent throws; contradicts UG p. 47) | NO API |
| file splitting write | **NO — F10 crash** (files are written, process dies) | YES (golden split case) | untested |
| zero-event file write | YES (hipo Writer path) | EventWriter NO (F9 NPE); hipo Writer YES | untested |
| composite write | YES | YES except single-element parenthesized formats (F1) | helpers only, no builder |
| composite read | YES (both orders) | YES (both orders) | same-order only; **opposite order segfaults (F5)** |
| float/double read, swapped file | **NO — F2 (silent corruption)** | YES | YES (evioswap is bit-correct) |
| HIPO-flavored files | read refused by design; written via hipo Writer | YES (golden hipo_le) | untested |
| buffer/record-stream read | YES (--buffer canon validated) | YES | evOpenBuffer exists, not exercised in phase0 |

## Read cross-check (item 5) — golden set × canon tools

Full log: /data/evio-lib/logs/matrix_check.log (regenerate via
scripts/matrix_check.sh). 107 comparison cells OK, 0 DISAGREES, 12
FAILS — every failure maps to a recorded finding or documented hole:

| Cell | Verdict |
|---|---|
| All CONTENT cpp-vs-java over both generators' cases (incl. v4, v13, buffers, dict, append, huge, manyrec, writer/trailer variants) | OK |
| All SHARED c-vs-cpp on files the C library reads | OK |
| gzip_le: C++ read | FAILS(F12) |
| hipo_le: C++ read | FAILS(by-design refusal; matrix hole, not a bug) |
| basic_be / v4_be (composite content): C read | FAILS(F5 segfault) |
| lz4_le / lz4best_le / gzip_le: C read | N-SUPPORTED (loud error — correct behavior) |

Byte-order, container (v4/v6/buffer) and compression invariance of
CONTENT digests held everywhere they were defined to hold.

## Not-implemented report (delta against the spec surface)

- C: no v4/v1–3 write of any kind; no compression read or write; no v6
  dictionary read; no dictionary write; no composite builder; no
  structure tree (delivery of event bytes only).
- C++ (cmake): no gzip either direction (F12); no HIPO-header read (by
  design); file splitting crashes the process (F10); v6 files ≥ 4 GiB
  unreadable (F11); float/double decode broken for byte-swapped input
  (F2); v1–3 metadata APIs unsafe (F13).
- Java: buffer-target firstEvent missing despite UG p. 47 (item 3
  probe); zero-event EventWriter close broken (F9); composite write
  restricted (F1); Evio6Converter unusable as a faithful converter
  (F14).
- Nobody writes v1–3 (era closed); the golden python generator covers
  the read branch.
