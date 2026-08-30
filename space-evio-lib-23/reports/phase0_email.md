Subject: evio-lib PHASE0 complete — golden corpus ready, 14 library bugs found, decisions needed

Hi all,

PHASE0 of the evio optimization program is finished. Summary, the
problems found, and the questions that need answers below.

STATUS
------

All six deliverables are done and committed on branch ai/phase0-gold-set:

- Feature tree: 96 format-feature leaves verified against the Users
  Guide and Format Guide, frozen. Four spec self-contradictions found
  and resolved (details below).
- Canonical-digest tools: one per library (C++, Java, C). All three
  produce byte-identical canonical output on a validation set covering
  the known traps (NaN payloads, unsigned extremes, odd-length padding,
  composite N/n/m formats, unknown32, both byte orders, v4/v6/buffer
  framing). This is the ruler every later phase measures against.
- Golden set: 44 manifested test files from two independent generators
  (C++ and Java) that agree on every shared case, plus gzip, splitting,
  HIPO-flavored, buffer-dump and v1-3 legacy cases. Everything
  regenerates byte-identically from the committed tools.
- Capability matrix: library x feature x read/write filled
  (capabilities.yaml + phase0_matrix.md). 107 cross-library read
  comparisons, zero disagreements; every failure maps to a recorded bug.
- Converter: Jon Zarling's evio4->evio6 utility finished into a
  streaming production tool (~560 MB/s, no object tree). It detects the
  truncated tail blocks in 3 of the 4 SRO files, reports them, and
  salvages the complete events the stock readers silently drop.
- SRO corpus: all four sro_000791 stripes converted to pure evio6,
  uncompressed + LZ4 (103 GB). Validation fully green: event counts,
  content-digest equality with the source (end-to-end on the clean
  file 00003), LZ4 variant equality, and an independent Java
  cross-conversion.

PROBLEMS FOUND (14 findings, none fixed — recorded only)
--------------------------------------------------------

Serious, likely worth fixing upstream:

1. F11 — C++ cannot read any evio6 file of 4 GiB or larger. The v6
   reader fails at the 4 GiB offset (a 32-bit offset computation).
   Verified: 4.14 GB reads fine, 4.30 GB fails, files verified valid by
   an independent walk and by Java. This blocks any C++ large-file work.
2. F2 — C++ getFloatData/getDoubleData silently corrupt data read from
   a file whose byte order differs from the host: SWAP_32 on a float
   performs a float->int VALUE conversion, not a bit reinterpretation.
   Observed: correct file bytes decode to all zeros.
3. F5 — the C library segfaults reading any composite bank from an
   opposite-endian file: swap_composite_t's in-place path dereferences
   offsets from a NULL destination pointer. It can never have worked.
4. F10 — C++ file splitting segfaults after writing the split files
   (async FileCloser thread uses a null RecordRingItem). Any splitting
   run kills the process.
5. F8 — C++ EventWriter::writeEvent(shared_ptr<ByteBuffer>) keeps a
   reference to the passed buffer after returning; wrapping a reused
   buffer causes silent memory corruption. Undocumented.
6. F14 — Java Evio6Converter is not a faithful converter: its CLI path
   writes each event's data region WITHOUT the bank header, and both
   convert() variants drop the last event (loop off-by-one). Anyone
   using it for conversions gets structurally different files.

Medium/low:

7.  F1 — Java composite write crashes on single-element parenthesized
    formats like "n(S)" (unbounded repeat loop).
8.  F9 — Java EventWriter.close() throws NPE if no event was written
    (zero-event files impossible through the file writer).
9.  F13 — C++ hasFirstEvent()/getFirstEvent() segfault on v1-3 files.
10. F3/F4 — record/block-count APIs: C++ returns 0 on v4 (never
    assigned); C++ and Java disagree with each other and with the file
    on v6 (trailer counted or not).
11. F12 — cmake-built C++ has no gzip (only scons sets USE_GZIP) and
    fails on gzip files with a misleading "arg null" error.
12. F6 — branch tool evio_check_hallb_sro -o writes EVIO6 while
    claiming EVIO-4 output. F7 — Evio6Converter usage text unreachable.

Spec issues (Users Guide): trailer text says last-record is "bit 10"
while the tables, the example word and all code use bit 9; the file
index array is described as pairs in one place and lengths-only in
another; 0x43455248 is glossed "HIPO" but spells CERH; the dictionary
type list has a typo "unint32". Tolerant resolutions are recorded.

SRO data note: the truncated tails held 2/10/8 complete events (files
00000/00001/00002) that every stock reader silently discards; they are
salvaged into the corpus with their digests recorded in the manifest.

QUESTIONS TO ANSWER
-------------------

1. Upstream reporting: should the findings (especially F2, F5, F10,
   F11, F8, F14) be filed as issues against JeffersonLab/evio now, or
   held until the optimization work concludes? They are production bugs
   independent of this project.
2. F11 and PHASE2: large-file C++ read benchmarks are impossible until
   the 4 GiB bug is addressed. Options: (a) fix it early in PHASE3 as
   the first correctness-critical change, (b) allow one targeted fix
   ahead of schedule, (c) benchmark on <4 GiB slices only. Preference?
3. Scope check: PHASE1 will protect current behavior with a test net.
   Should known-broken behaviors (F2 corrupted floats, F5 crash) be
   pinned as "expected failure" tests, or excluded with waivers until a
   fix decision is made?
4. The salvaged tail events are in the corpus (source readers drop
   them). Keep them in the canonical corpus files, or also produce
   stock-reader-equivalent variants without them?
5. Jon's branch tools: the -o mislabel (F6) and the stale benchmark
   script are worth a heads-up to Jon — should I draft that separately?

Artifacts: space-evio-lib/reports/phase0_report.md (full report),
phase0_findings.md (reproducers for every finding), golden_manifest/
(manifests), branch ai/phase0-gold-set in both repositories.
