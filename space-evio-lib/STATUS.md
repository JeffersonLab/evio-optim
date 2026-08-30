PHASE1 IN PROGRESS — the correctness net and the PHASE0 fixes

Branches `ai/phase1-tests`: /work from ai/phase0-gold-set @ 2d026ef
(spec pinned at 27e142f); /work/evio from ai/phase0-gold-set @ f484103c.

User decisions (2026-08-29, recorded in QUESTIONS.md): Q1/Q2 superseded
by the PHASE1 prompt; Q4 = draft upstream issue texts after fixes; F8
resolution decided from call sites.

Step 0 DONE (2026-08-29):
- [x] Phase branches created, starting commits recorded
- [x] Build + Catch2 v3.7.1 scaffold (evio commit b663a9f5), ctest 2/2
- [x] Legacy CI programs: builder/compact/simple all run, exit 0,
      print-only (logs /data/evio-lib/logs/phase1/legacy_*.log)
- [x] run_gate.sh --quick GREEN end-to-end; two-way diff proven red in
      both directions; --selftest payload-flip fault caught red
- [x] Manifests verified: 52/52 files sha256 PASS
- New finding F15: libevio.so exports main() (eviocopy.c in lib glob)

Gate files: gate_expected.yaml + gate_additive.yaml (ledgers),
scripts/{run_gate.sh, cross_check.py+yaml, gate_compare.py,
ctest_collect.py, verify_manifests.py, lint_framing.py,
gate_selftest/run_selftest.sh}.

Progress (2026-08-30): items 1, 4, 5 DONE — harness (read/write equiv,
lint, roundtrips, corpus tier: 259 ledger entries, quick GREEN, full
recorded), 7 negative controls ALL RED. Item 2 core: 37 ctest cases
(roundtrips per leaf type, dict/first/append/split, metadata, reader
equivalence, malformed-input child isolation, compression, F8).
New findings F15-F20 in reports/phase1_findings.md (F18 = getDoubleData
corrupts on EVERY byte order — float* cast).
Next: item 6 fixes (F11, F2+F18, F10 first), item 3 MT+sanitizers,
item 2 long tail, item 7 freeze.

Then: gate skeleton (item 4) → harness (item 1) → core round-trips
(item 2.1) → negative controls (item 5) → fixes F11/F2/F10 (item 6) →
MT smoke + sanitizers (item 3) → medium fixes → item 2 long tail →
freeze (item 7).

Environment: notes/ENVIRONMENT.md (no sudo; JDK tarball in
/data/evio-lib/tools; builds in /data/evio-lib/build). 24 cores, network
reachable (Catch2 FetchContent OK), 1.4 TB free on /data.
