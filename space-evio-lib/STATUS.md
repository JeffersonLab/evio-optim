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

Item 2 DONE (2026-08-29): CANON_FORMAT.md FROZEN; three canon tools
built and mutually validated (scripts/canon_check.sh ALL CHECKS PASS).
evio_canon_cpp in evio repo (commit 35acfc58); EvioCanon.java +
evio_canon_c.c in scripts/. Findings F1–F5 recorded
(reports/phase0_findings.md) — notable: F2 C++ float/double corruption
on byte-swapped files, F5 C composite in-place swap segfault.

Work items (phase priority order): 2 canon tools DONE → 6
converter+corpus (NOW) → 4 golden set → 1 tree verification → 3+5
audit+matrix.
