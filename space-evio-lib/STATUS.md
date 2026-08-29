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

Work items (phase priority order): 2 canon tools → 6 converter+corpus →
4 golden set → 1 tree verification → 3+5 audit+matrix.
Deliverables complete: Step 0. Now working: item 2 (CANON_FORMAT.md +
canon tools + validation set).
