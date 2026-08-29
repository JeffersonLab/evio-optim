# evio-lib PHASE1 — the correctness net

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / PARK / STOP, documentation, coding and git rules there stay in force.
This file defines only the PHASE1 task.

## Goal

Build the net that lets PHASE3 change library internals without fear: a
one-command gate that catches any behavior change across the full C++
surface (v4 + v6, read + write, compression, dictionaries, composite
data). The library is not modified in this phase — bugs you find are
findings to report, never to fix. Expect to find some: the shipped test
suite is three assertion-free programs, and the C++ port has never had a
systematic net.

## Preconditions (verify, do not rebuild)

PHASE0 artifacts: the golden corpus + manifests
(space-evio-lib/golden_manifest/manifest.yaml and corpus.yaml), the
canon tools and the frozen CANON_FORMAT.md, capabilities.yaml, the
converted SRO corpus, the frozen feature tree
(space-evio-lib/notes/feature_tree.md — cite leaf numbers from it,
never from the draft), and the PHASE0 findings ledger. Verify
corpus files against their manifests (hashes) before trusting them; a
missing /data artifact with committed generators + manifests is the
regeneration row of the common table, a present-but-mismatching one is
the broken ruler.

## What "equivalent" means (the three-check gate design)

Byte-identity of written files is the WRONG gate for a library whose
record framing may legally vary (buffer sizes, record boundaries, index
layout can change while the content stays correct). Loose comparison is
worse: it lets an optimizer discard what it broke. And reference-reader
acceptance ALONE is insufficient — evio readers are tolerant by design
(the stock reader swallows truncated tails silently and ignores several
header fields), so "Java reads it back" does not prove the container is
spec-clean. The gate therefore has three checks:

- **API contract**: the Catch2 suite below. Pins observable behavior of
  the public API: values read, structures built, errors raised,
  headers/metadata reported.
- **Cross-library equivalence**: a file written by the C++ library must
  be read by the JAVA library (the reference implementation) to the
  same canonical CONTENT digest as the content that was written — and
  the other direction symmetrically. Legal framing differences pass;
  content differences fail.
- **Structural framing lint**: a small spec-derived validator, keyed to
  feature-tree leaf numbers, that walks the container headers of every
  file the C++ writers produce (in the harness and in the Catch2
  round-trips) and checks the spec-fixed fields directly: record word 9
  per the recorded resolution, pad1/2/3 bits, the last-record bit on
  the final record, trailer position and record count in the file
  header, index-length/event-count consistency. This closes the hole
  the tolerant readers leave open: framing a reader forgives but the
  spec forbids.

Digest profiles are the PHASE0 CANON_FORMAT ones: comparisons of the
same physical file use FULL; write-equivalence uses CONTENT. Capability
scoping comes from capabilities.yaml — a library that cannot express a
feature gets a scoped cell recorded as a documented hole, never a
silent skip.

## The work

### 1 — the cross-library harness

Systematize the PHASE0 spot checks into
space-evio-lib/scripts/cross_check.py (uv python, OmegaConf config):

- **Read equivalence**: every corpus file × every capable reader.
  C++↔Java cells compare the FULL profile; any cell involving the C
  canon compares the PHASE0 shared subset (the C tool cannot emit
  CONTENT/FULL), recorded as its own check id.
- **Write equivalence**: for each writable feature combination, generate
  the same logical content through the C++ writers (EventWriter,
  EventWriterV4, Writer, WriterMT — and the buffer-target variants,
  canonized through the canon tools' buffer mode) and through the Java
  writer; read everything back with BOTH C++ and Java readers; all
  CONTENT digests of the same logical content must agree. Run the C
  canon over every uncompressed v6 FILE output as a third independent
  header parser (shared-subset comparison; buffer dumps excluded — the
  C tool has no buffer mode) — it is free coverage.
- **Structural lint**: the framing validator over every C++-written
  file, verdicts entering the same expected-results ledger.
- **Round-trips**: read corpus file with C++ → rewrite with C++ → read
  with Java → CONTENT digest equals the original file's.
- Include the converted SRO corpus: one full-file digest pass (the
  realistic-payload regression anchor), recorded once and compared
  thereafter.
- Every mismatch becomes a numbered finding in
  space-evio-lib/reports/phase1_findings.md with a minimal reproducer
  and a severity call. The spec (feature_tree.md + doc/) arbitrates;
  Java is the working default for v6 where the spec is silent, the C
  library for v1—4 legacy behaviors.

### 2 — the Catch2 suite

Add a Catch2 (v3, pinned, FetchContent) suite to the evio repo on the
phase branch (new directory, e.g. src/test/catch/), built by the normal
cmake flow (`-DMAKE_EXAMPLES=1` also builds the three legacy CI
programs), run via ctest. Rules:

- **Test the contract and the intent through public headers only.** No
  reaching into private state, no asserting internal buffer layouts, no
  golden byte offsets except where the SPEC fixes them (header words,
  magic numbers — those ARE contract). A test that would break under a
  legal internal refactor is a defect in the test.
- Every test names the feature_tree.md leaves it covers. At the end,
  generate the coverage map: leaf → tests/harness-cells covering it —
  or an explicit per-leaf waiver. Every leaf reachable through the C++
  public API — regardless of tag: [sh], [v6], [v4], [all] and legacy
  where reachable — must have at least one test, one harness
  cell, or a waiver entry in the expected-results ledger; waivers carry
  a finding or question number each, and phase1_report.md tabulates
  gap counts by reason so the user can veto deferrals between runs.
- Areas, priority order:
  1. Round-trips through every writer/reader pair per feature: values,
     tags/nums, types, padding (odd-length short/char banks), strings
     (null separation, `\4` termination), all leaf types, deep nesting,
     composite data, dictionaries (content, matching rules), first
     event (including split replication), append mode, splitting +
     naming, endianness (write both orders, read both orders),
     compression codecs, trailer + index, the three-tier record
     discovery (file index → trailer position → sequential scan),
     buffer-target writing (dictionary/first event in the first
     record's user header — leaves 22/33/58).
  2. Header/metadata reporting: event counts, record counts, version
     detection, dictionary presence flags, first-event flags.
  3. Reader equivalence: EvioReader vs EvioCompactReader vs Reader must
     tell one story about the same file (counts, per-event bytes).
  4. Error paths: truncated file (mid-header, mid-record, mid-event),
     bad magic, absurd length fields, empty file, zero-event file. Pin
     "raises a documented error, no crash, no hang". **Isolation
     requirement**: EVERY test that feeds malformed input runs the
     offending call in a child process from the start (its own ctest
     entry with a TIMEOUT property, or a subprocess helper) — crash
     behavior is unknown a priori in a library with no prior net — and
     the ledger records the child's exit status as the failure
     signature. The parent test binary must never be able to die from
     a library crash, or one segfault erases the whole suite's
     verdicts.
- Known build reality to encode: gzip is compiled out of cmake builds —
  the golden set carries Java-written gzip files, and the C++ behavior
  on codec-3 records is pinned as an XFAIL with its finding; the C lib
  rejects compressed v6 loudly — a documented hole.

### 3 — MT smoke

- WriterMT and EventWriter with 1/2/4 compression threads: outputs must
  pass the equivalence + lint checks (content story, never bytes).
- Concurrent readers: N threads × separate files; N threads × one shared
  synced EvioReader.
- One dedicated build with TSAN over the MT smoke set, one with
  ASAN+UBSAN over the whole Catch2 suite. Sanitizer hits in library code
  are findings with stack traces — record, do not fix. **Record the
  TSAN race signatures (deduplicated symbol chains, no line numbers) in
  space-evio-lib/tsan_baseline.txt**: the PHASE3 MT track must rerun
  the TSAN MT-smoke and show no NEW signatures, so the baseline is a
  deliverable, not a log, and it enters net_freeze.manifest. A TSAN
  build that cannot be made to work is an always-PARK — it is a named
  PHASE3 dependency, and the user decides between fixing the container
  and running the MT track without a race ruler. ASAN/UBSAN link
  failures may be recorded-and-moved-on.

### 4 — the gate command

`space-evio-lib/scripts/run_gate.sh` — one command that builds the
library + suite, runs ctest, cross_check.py and the lint, and compares
everything against the **expected-results ledger**
(space-evio-lib/gate_expected.yaml — the path is also stated in
phase1_report.md and in a comment at the top of run_gate.sh, since
STATUS.md is transient). Ledger schema:

- Every test, harness cell and lint check has a stable id and a
  recorded verdict from {PASS, XFAIL, SKIP}; XFAIL and SKIP entries
  carry a finding number AND a failure signature (a hash of the
  normalized error text or digest diff) that must also reproduce — a
  regression hiding under an existing XFAIL by failing differently is
  a gate failure.
- The comparison is an exact TWO-WAY set diff keyed by id: entries
  missing from the run, entries new in the run, any verdict transition,
  and any signature change all fail the gate. An XFAIL→PASS transition
  fails the comparison too, flagged distinctly as XPASS (behavior
  changed — someone must look; the ledger updates only as its own
  recorded decision).
- A second, initially empty file — space-evio-lib/gate_additive.yaml —
  holds expected-PASS entries for tests added later under PHASE3's
  additive-API rule (those tests live in their own pinned directory:
  src/test/catch_additive/). Entries there may only ever be PASS (an
  XFAIL there is the gate-change row), and run_gate.sh structurally
  validates the file on every run: all entries PASS, and append-only
  relative to the committed previous state (the prior entries' hash
  prefix is recorded in net_freeze.manifest). Test ids in neither file
  fail the gate loudly.
- Applying a user-approved ledger update (an answered XPASS question)
  is sanctioned: edit the gate_expected.yaml entry and recompute its
  net_freeze.manifest hash in the same commit, citing the question
  number.

Modes: `--quick` (the ctest tier + golden-corpus harness cells; minutes)
and `--full` (everything: full cross-library tier, SRO corpus pass, MT
smoke on a plain build). phase1_report.md states exactly which cells
--quick omits. The TSAN MT-smoke build is a separate documented command
(`run_gate.sh --tsan-mt`), required by PHASE3's MT track. Usage policy,
stated here and mirrored in PHASE3: --quick gates iteration inside an
experiment; --full must be green before any experiment is recorded
ACCEPTED and committed — a --full failure at that point means REJECTED
and revert.

### 5 — negative controls (prove the gate can go red)

A gate only ever seen green is unproven — a comparison bug (digest
compared to itself, a scoping filter that skips everything, a
one-directional diff) yields a permanently green gate and a vacuous
PHASE3. Build a fault-injection self-test set and keep it on disk
(space-evio-lib/scripts/gate_selftest/):

- planted mutations of scratch copies of golden files — flip one payload
  byte, change a tag, drop an event, corrupt a pad field, edit
  dictionary content — each MUST turn run_gate.sh red. The selftest
  routes mutated copies past the manifest hash check (a scratch
  manifest regenerated for them), so each red verdict provably comes
  from the digest comparison, the lint, or the test tier — never from
  the tamper check — and the selftest records WHICH check fired per
  fault;
- one deliberate one-line library sabotage in a scratch build (e.g. an
  off-by-one in a value setter) that the Catch2 tier must catch;
- one planted framing violation (e.g. wrong record word 9) that the
  lint must catch.

Record every red verdict in phase1_report.md as the gate's
negative-control evidence, and wire the self-test as
`run_gate.sh --selftest` so PHASE3's Step 0 can re-prove the ruler.

### 6 — freeze the net

At phase end record sha256 of the Catch2 test sources, cross_check.py,
the lint, the canon tool sources, run_gate.sh itself,
gate_expected.yaml, capabilities.yaml, tsan_baseline.txt, and the two
PHASE0 manifests (golden_manifest/manifest.yaml, corpus.yaml) in
space-evio-lib/net_freeze.manifest; run_gate.sh verifies the manifest
before every run and refuses on mismatch. Golden and corpus files
themselves are checked against their manifests by size+mtime on every
run, with a full sha256 pass on --full (mirroring PHASE2's split). The one sanctioned exception: PHASE3 additive-API tests live
in their own new directory and are hashed and APPENDED to the manifest
(and gate_additive.yaml) as part of that experiment's commit — existing
entries stay verified unchanged. The perf ruler gets this mechanism in
PHASE2; the correctness ruler gets it here.

## Step 0 — first milestone

1. Create the phase branch `ai/phase1-tests` from the PHASE0 tip in both
   repositories, and record the starting commit in STATUS.md. Build the
   library (`-DMAKE_EXAMPLES=1`, and an explicit
   `-DCMAKE_BUILD_TYPE=RelWithDebInfo` — run_gate.sh's own
   build step uses this exact configure line, recorded in
   ENVIRONMENT.md, so the ledger's failure signatures and every later
   phase's gate runs share one build type; sanitizer builds excepted,
   their flags recorded) + the empty Catch2 scaffold + register with
   ctest; run the three existing CI test programs once and record their
   behavior.
2. Wire run_gate.sh end-to-end with one trivial test, one harness cell,
   AND one planted-fault self-test that goes red — the plumbing
   (build → run → two-way ledger compare → verdict, in both directions)
   is proven before the suite grows.
3. Verify the PHASE0 corpus manifests (hashes) — the ruler for the
   whole phase.

**Priority order for the phase** (an interrupted run must leave the
right halves finished): Step 0 plumbing → the gate skeleton (item 4) →
the harness (item 1) → core round-trip tests (item 2, priority area 1)
→ negative controls (item 5) → MT smoke + sanitizers (item 3) → the
item 2 long tail → freeze (item 6). Lean on harness cells and explicit
waivers for the long tail rather than leaving the controls and freeze
unwritten.

## Phase-specific decision rows

- A test you wrote fails and you believe the library is wrong → the
  library-bug row of the common table: finding + XFAIL entry with
  signature, keep going. You are not authorized to change the library
  to make tests pass.
- A test fails and the SPEC is ambiguous → test the tolerant reading,
  note the ambiguity in the test comment and the findings ledger; PARK
  only if the ambiguity changes what the gate would accept.
- Catch2 or a sanitizer exposes nondeterminism (flaky test) → FIX the
  test's determinism (seeds, temp dirs, ordering); a flaky gate is a
  broken ruler.

## Done criterion

run_gate.sh --quick, --full and --selftest all behave as specified on
the unmodified library (quick/full green against the frozen ledger,
selftest red on every planted fault), and --tsan-mt runs to completion
with its signatures matching tsan_baseline.txt; the coverage map written with
every reachable leaf covered or explicitly waived; the findings report
written (numbered, reproducible, severity-called); MT smoke + sanitizer
results recorded with the TSAN signature baseline; net_freeze.manifest
written and enforced; everything committed per the git rules. Write
space-evio-lib/reports/phase1_report.md summarizing: net composition,
coverage vs feature tree (gap counts by reason), findings list, gate
runtimes and what --quick omits, the ledger path, and what PHASE2/3 may
rely on. Set STATUS.md line 1 to `PHASE1 DONE — report at ...`, write
NO question, end the run.
