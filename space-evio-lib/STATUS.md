PHASE0 DONE — report at space-evio-lib/reports/phase0_report.md

Completed 2026-08-29 on branch `ai/phase0-gold-set` (/work from main @
4f1248e; /work/evio from main @ 2c18236f, tip f484103c).

All done criteria met:
- feature_tree.md FROZEN (A–I verdicts complete, 96 leaves confirmed).
- Canon tools built for all three libraries, mutually validated on the
  trap-covering set (scripts/canon_check.sh: ALL CHECKS PASS);
  CANON_FORMAT.md FROZEN.
- Golden set: 44 manifest rows incl. gzip and v1–3 cases
  (golden_manifest/manifest.yaml); regeneration proven byte-identical.
- phase0_matrix.md + capabilities.yaml filled; findings F1–F14 in
  reports/phase0_findings.md.
- Converter finished; validations green on 00000 AND 00003
  (reports/phase0_corpus_validation.log: CORPUS VALIDATION: ALL PASS).
- Corpus: all four stripes × (uncompressed, LZ4) in
  /data/evio-lib/corpus (103 GB), manifested in
  golden_manifest/corpus.yaml with salvaged-tail digests.

Resume pointers for PHASE1: branch from this phase's tip; consume
notes/capabilities.yaml and both manifests; regression-first findings:
F2 (float swap), F5 (C composite swap), F10 (split crash), F11 (C++ v6
reader dies at 4 GiB). Environment: notes/ENVIRONMENT.md (no sudo; JDK
tarball in /data/evio-lib/tools; builds in /data/evio-lib/build/cpp).
