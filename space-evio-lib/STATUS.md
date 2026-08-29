# STATUS

PHASE0 in progress — Step 0 (environment and access proof).

Branches: `ai/phase0-gold-set` in /work (from main @ 4f1248e) and
/work/evio (from main @ 2c18236f). Spec pinned in commit bbc2571.

User pre-answered before the run (2026-08-29):
- JDK: user-space Temurin 21 tarball in /data/evio-lib/tools/ (no sudo in container).
- Spec edits committed on the phase branch.
- Corpus: convert ALL FOUR sro files (disk fits: 1.5 TB free).

Step 0 DONE (2026-08-29): builds + ctest pass, Temurin JDK 21 in
/data/evio-lib/tools, jar CLI verified, disk projection fits (no LZ4-only
fallback), SRO probe reads 100 events (v4, LE, tag 0xff60). Details in
notes/ENVIRONMENT.md.

Progress (2026-08-29):
- Item 2 DONE: CANON_FORMAT.md FROZEN, three canon tools mutually
  validated (scripts/canon_check.sh ALL CHECKS PASS).
- Item 6 converter DONE (evio repo d7fd59ec): stream-copy, salvage,
  ~560 MB/s; all 8 corpus files converted. Validation: files 00000/00001
  counts+prefix+lz4 PASS; Java cross-conversion being redone with
  JavaCrossConvert (Evio6Converter is broken — F14); corpus.yaml pending.
- Item 4 DONE: golden set, 44-row manifest, two generators agree on all
  shared cases; v13 legacy + gzip/split/hipo one-sided cases.
- Item 1 DONE: feature_tree.md FROZEN (96 leaves confirmed, discrepancy
  4 added).
- Items 3+5 DONE: capabilities.yaml + phase0_matrix.md (107 OK cells,
  0 disagreements, 12 fails → findings).
- Findings F1–F14 in reports/phase0_findings.md.

Remaining: finish corpus validation (java cross + 00003), corpus.yaml,
phase0_report.md, final STATUS.
