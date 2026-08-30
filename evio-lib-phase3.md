# evio-lib PHASE3 — the optimization loop

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / ASK / PARK / STOP, documentation, coding and git rules there stay in
force — including `{space}`, the workspace it anchors at
/work/space-evio-lib-23 (a carried-forward copy of /work/space-evio-lib,
which stays as the frozen PHASE0/PHASE1 record).
This file defines only the PHASE3 task.

## Goal

Maximize reading and writing throughput of the evio6 C++ paths in
/work/evio, one measured experiment at a time, without changing what the
library does. "What the library does" is defined by the PHASE1 net and
nothing else you invent: every accepted experiment passes the full net.

## Preconditions (verify, do not rebuild)

PHASE0—2 artifacts this loop stands on:

- The golden corpus and its manifests (PHASE0):
  /data/evio-lib/golden/ + {space}/golden_manifest/
  (manifest.yaml, corpus.yaml).
- The correctness net (PHASE1): run_gate.sh with --quick / --full /
  --selftest / --tsan-mt, gate_expected.yaml + gate_additive.yaml,
  net_freeze.manifest enforcement, and
  {space}/tsan_baseline.txt. Finding statuses (what is fixed, what
  stays pinned XFAIL and why): {space}/reports/FINDINGS.md.
- The performance framework (PHASE2): bench executables, frozen
  workloads + workload_manifest.yaml, FREEZE.manifest, run_bench.sh
  with --accept, recorded baselines, the per-class noise bands, the
  pinned build type, and ceilings in {space}/perf/.

A missing /data artifact with committed generators + manifests is the
regeneration row of the common table; present-but-mismatching is the
broken ruler. If run_gate.sh or the bench harness themselves are
missing or fail their own self-checks, that is the broken-ruler row —
do not improvise a replacement.

## The frozen ruler (never varies inside the loop)

- **Correctness gate** = the PHASE1 net. Usage, exactly as PHASE1
  states it: `--quick` gates iteration inside an experiment; `--full`
  must be green before any experiment is recorded ACCEPTED and
  committed — a --full failure at that point means REJECTED and revert.
  A gate run that differs from the recorded ledgers is a failure —
  with one exception: a diff consisting ONLY of XFAIL→PASS transitions
  (XPASS: the change incidentally fixed a known defect) is not an
  auto-reject — commit the change on `ai/phase3-xpass-<experiment-name>`
  (never the phase branch), revert the phase branch to the
  pre-experiment tip, PARK the
  ledger-update proposal (Frozen: that side branch) with the finding
  number and the diff as evidence, and continue with the next backlog
  item. Any diff containing a new failure is an unconditional REJECT.
  (The 2026-08-30 campaign fixed every fixable finding, so the only
  XFAIL/SKIP entries left pin the F12 gzip-less-build errors and the
  HOLE-* capability gaps — an XPASS can now only mean the experiment
  changed error-path or capability behavior: side-branch and PARK,
  no exceptions.) For the F12 signature pins: the XFAILs for gzip reads pin
  the exact unsupported-codec error text in RecordInput, so a
  refactor of that file that moves or rewords the throw reddens the
  gate by signature change. If the hypothesis predicted it and the new
  text still names the missing codec, re-pin the signatures in the
  experiment's commit the same way; otherwise stop and look.
- **Workloads and metrics** = the PHASE2 definitions: the bench suite,
  its input files, its repeat/warmup/cache protocol, the pinned build
  type, the history.csv schema, the per-class noise bands.
- **Frozen trees**: an experiment must not modify the test suite, the
  bench suite, the harness scripts, the corpus, the manifests, or the
  expected-results ledgers — except the additive-API append defined
  under API policy, which appends new entries only.
  net_freeze.manifest and FREEZE.manifest enforce the freeze
  mechanically and run_gate.sh/run_bench.sh refuse on mismatch.
  Wanting any other exception is the gate-change row: PARK. (A
  separate, clearly-labeled ledger entry may ADD a new diagnostic
  bench; it must not alter existing ones, and its numbers never replace
  the frozen metrics.)

## API policy

The public API is frozen: existing headers keep their declarations,
existing behavior contracts hold (the PHASE1 tests pin them). Adding new
API alongside is allowed when an optimization needs a new entry point
(e.g. a zero-copy accessor); new API must come with tests added in the
SAME experiment. The sanctioned mechanism is PHASE1's additive path:
the new tests live in src/test/catch_additive/, and the experiment's
commit appends their hashes to net_freeze.manifest and their
expected-PASS entries to gate_additive.yaml — existing entries stay
untouched (modifying or removing one remains the gate-change row).

Optimizations target the evio6 read and write paths. Shared code
(ByteBuffer, structures, compression) may be changed — the net protects
the v4 paths (including the spec-generated v1—3 golden sample); that
protection is exactly why PHASE1 covered the full surface.

## Step 0 — baseline before any experiment (first milestone)

1. Create the phase branch `ai/phase3-optimize` from the PHASE2 tip in
   both repositories, and record the starting commit in STATUS.md. Build
   the library from that tip with the pinned build type; run
   `run_gate.sh --selftest` (the ruler must still go red on
   planted faults), then --full once, then the full bench suite once,
   and re-run the PHASE2 ceiling probes (minutes — disk ceilings drift
   as /data fills; fraction-of-ceiling claims use contemporaneous
   denominators, with the drift recorded). Exception when PHASE3
   starts in the SAME session as PHASE2 at the SAME library sha: the
   PHASE2 baseline matrix, --full result and ceilings are minutes old
   on this machine state — adopt them, run --selftest plus one
   bench_quick.sh series as the cross-check (within bands → proceed),
   and skip the duplicate 50-minute matrix.
2. **Adopt your Step 0 bench numbers as this loop's baseline — always.**
   Compare them with the PHASE2 rows: within the noise bands → note it
   and proceed. A UNIFORM shift beyond the bands (uniform = every cell
   shifts the same direction and each cell's shift ratio lies within
   one band of the median ratio) → record the shift, ASK about it (a
   plain question — nothing freezes), and re-measure the noise
   bands on this build (one unchanged-binary repeat series per cell
   class). A NON-uniform shift, or any digest difference, is the
   broken-ruler row. The adopted baseline serves the waterfall and the
   cumulative-drift check; per-experiment verdicts use fresh controls
   (loop step 3).
3. Profile before hypothesizing: perf record (or the fallback PHASE2
   recorded for this container — callgrind on the quick set) on the two
   dominant benches (bench_read_parse and bench_write on W-SRO), plus an
   allocation profile (massif — heaptrack is absent here) on the same.
   PHASE2's orientation profile (phase2_report.md) already points at
   allocator traffic and memcpy/memset as the dominant costs on both
   paths — verify, then prioritize. Store the
   summaries in {space}/notes/PHASE3_PROFILE.md. Every seed
   hypothesis below must be re-justified or re-prioritized against YOUR
   measured profile before running.

**On every resumed session** (interrupts are expected): before the
first experiment, run the quick suite on the current phase-branch tip and
compare with its last recorded rows — within band → proceed; uniform
shift → re-adopt per the Step 0 rule and record it; non-uniform → the
broken-ruler row. Cross-session deltas without this check are
contaminated by host drift.

## The loop — one hypothesis, one subsystem, one change

Subsystems: record read + decompression; event/structure parsing; record
build + compression; file I/O (read and write); buffers/memory
management; threading/concurrency. For each experiment:

1. **Hypothesize in writing first** in {space}/notes/
   PHASE3_EXPERIMENTS.md — the append-only ledger; it also holds the
   ordered backlog seeded from Seed hypotheses below. Each entry:
   subsystem, the single change, the TARGET bench × workload cells it
   should improve, expected gain with reasoning from measured numbers
   (profile percentages, byte counts). If the expected gain cannot be
   stated, do not run the experiment.
2. **Change one thing.** Unrelated cleanups are separate ledger entries.
3. **Measure** the standard per-experiment vector — all benches × both
   workloads, quick set, hot cache, 1 thread, plus the declared target
   cells — AND a control run of the unmodified phase-branch tip in the same
   session under the same protocol. **The experiment's delta vector is
   its measurement minus that same-session control**, never a
   comparison against rows recorded in an earlier session. Startup is a
   separately-reported constant per the PHASE2 methodology — never
   subtract it from recorded numbers. history.csv's dirty_sha column
   ties every row to its exact code state.
4. **Gate**: run_gate.sh --quick during iteration; --full before any
   ACCEPTED verdict. Fail => revert, record REJECTED with the failing
   check named (XPASS-only diffs: the side-branch PARK path from the
   frozen-ruler section).
   **Iteration budget (user directive 2026-08-30, D22): one
   experiment iteration — gate --quick plus the quick perf vector
   (scripts/bench_quick.sh) — must fit in 10 minutes.** The full
   matrix, --full gate and --accept run only at ACCEPT time. If an
   experiment's target cell cannot be judged from quick cells (a
   cold-IO-only effect, a >4 GiB-only effect), measure that ONE full
   cell in iteration and say so in the ledger — never the whole
   matrix.
5. **Verdict** in the ledger — the rule for the delta vector is fixed
   here:
   - The verdict uses the pooled median of ALL history.csv rows carrying
     this experiment's label (and dirty_sha); re-measuring requires a
     ledger note stating why, and a resubmitted hypothesis with an
     unchanged library diff inherits the prior rows into its pool. A
     favorable noise draw is not a result.
   - **ACCEPTED** iff every target cell improves beyond its class noise
     band AND no other measured cell regresses beyond its band —
     confirmed as follows before the verdict is recorded: run the full
     workload set (confirmation passes iff the targets improve beyond
     the full-set band and no measured cell regresses beyond it — a
     contradiction with the quick verdict demotes to REJECTED or
     TRADE-OFF, both deltas recorded); for read-path or I/O experiments
     include one cold-cache read series; run `run_bench.sh --accept`
     (output content proven); run run_gate.sh --full. Then commit
     (`autoresearch/v<try>_<experiment-name>`), update the waterfall
     plot and STATUS.md, and re-run the profile if the subsystem mix
     shifted. On the FIRST accepted experiment additionally record the
     quick-vs-full delta tracking comparison the PHASE2 report asks
     for.
   - **TRADE-OFF** — targets improve but another measured cell
     regresses beyond its band: commit the change on
     `ai/phase3-tradeoff-<experiment-name>` (never the phase branch),
     revert the phase branch to the pre-experiment tip,
     record the vector, PARK the acceptance question (Frozen: that side
     branch), and continue with the next backlog item on the reverted
     tip.
   - Everything else is **REJECTED**: revert, record the measured
     deltas and the one-line why.
   - **Ratchet guard**: after every accepted experiment, compare all
     measured cells against the adopted baseline; any cell whose
     CUMULATIVE drift exceeds its band triggers the TRADE-OFF path even
     though each single step stayed inside it. The final report
     tabulates per-cell baseline-to-final deltas, never only the
     accepted gains.
6. **Maintainer test**: an accepted diff must be one a library
   maintainer can review — minimal, in the file's own style, with the
   non-obvious constraint commented. If the winning variant is a
   sprawling diff, reduce it to the load-bearing change and re-measure
   before committing.
7. Work single-thread until the move-on rule fires (two consecutive
   experiments on a subsystem each ending inside the noise band or
   REJECTED => record the ceiling in the ledger, move on), then open
   the multithread track: reader/writer thread counts are new
   experiment series, thread count always recorded. **Every accepted
   MT-track experiment — and any experiment touching threading or
   shared buffers — additionally passes `run_gate.sh --tsan-mt` with no
   NEW race signatures relative to tsan_baseline.txt.** The mechanism
   is already implemented as PHASE1 built it: signatures are symbol
   chains without line numbers, compared as a subset of the baseline;
   run the mode a few times per experiment for confidence rather than
   re-implementing a comparator. **The baseline is EMPTY** (D20 — the
   F24/F25 fixes removed all 8 signatures), so ANY reported race is a
   new signature and an unconditional fail: the ruler is sharp
   everywhere, no masking caveats apply.

## Seed hypotheses (re-justify against your Step 0 profile before running)

Priors from the jana4ml4fpga chain loop on the same data (95 MB/s →
3.0—4.2 GB/s; space/notes/PHASE2_EXPERIMENTS.md has the full ledger) and
from the library survey ({space}/notes/library-survey.md — cited
observations there, verify against your profile):

- **Read-path copy cascade**: the v6 parseEvent path copies each event's
  bytes ~4+ times — RecordInput::getEvent memcpys out of the record
  buffer into a fresh heap allocation; EvioReaderV6::getEventArray
  zero-fills a vector then memcpys again; setRawBytes copies into the
  event node; EventParser copies each child's payload into a fresh
  zero-filled vector per tree level; typed accessors copy once more into
  per-type vectors. Candidates: views into the record buffer where
  lifetime allows, eliminate the zero-fills, collapse adjacent copies.
  Constraint from PHASE1: EvioNode::extractEventNode returns its
  shared_ptr BY VALUE since the F26 fix — the old by-reference form was
  a stack-use-after-return, so that one refcount copy is load-bearing;
  do not "optimize" it back.
- **Allocation churn in the object tree**: BaseStructure trees are
  shared_ptr + enable_shared_from_this per node with per-node vectors;
  the delete-storm on small objects is a known killer (HDEVIO lesson).
  Candidates: reserve from header lengths, arena/pool per record or per
  event, flatten hot vectors.
- **Lazy parsing**: consumers that need navigation or a few banks pay
  for the full tree. The compact path works on files since the F19 fix
  (read-only mmap; commit 84f0452f) and bench_read_compact measures it:
  the structure scan spans 117 GB/s of logical bytes hot where the full
  parse moves 1.2 GB/s — a ~100x gap for navigation-only consumers.
  Candidates: move cost out of the eager path, or surface the compact
  path where full-parse consumers only navigate (additive API
  allowed).
- **Write-path double copy**: RecordOutput::addEvent serializes into the
  events buffer, then build() copies index+events wholesale into the
  record binary (again through the compression buffer when enabled).
  Every byte transits ≥2 intermediate buffers before the file.
- **ByteBuffer scalar ops**: header/index assembly goes one word at a
  time through limit-checked, branch-per-word put/get. Bulk paths for
  index arrays and headers are cheap wins if the profile agrees.
- **Whole-record upfront decompression** on scan (Reader): fine for
  streaming, costly for selective access; also a candidate for
  **parallel record decompression** — v6 records are independently
  compressed units, so records N+1..N+k can decompress on worker
  threads while N is consumed (MT track).
- **MT write machinery already exists** (RecordSupply ring, compressor
  threads, WriterMT): measure it before optimizing it — its scaling
  curve is unknown territory; the ring/backoff settings may be far from
  this hardware's optimum.
- **Syscall and flush pattern on write**: buffer sizes, write() calls
  per record, header rewrites/seeks. (The bench timing runs through
  fdatasync precisely so this experiment cannot fake its gain by
  deferring delivery.)
- **mmap read variant** (the chain loop's biggest reader win, +75% at
  the end): zero-copy input with the mapping pinned by consumers —
  needs the copy cascade above fixed first to matter. (Cold-cache
  cells: remember the bench must unmap between repeats.)
- Endianness swap cost on non-native-order workloads: swap-on-read vs
  bulk-swap; measure before touching. The float/double getters were
  rewritten in PHASE1 (F2/F18) and their bit-exact NaN-preserving
  semantics are pinned by tests — any bulk-swap variant is measured
  against that contract. The composite swap and the ByteBuffer read
  template already go through fixed-size memcpy (the F22/F27 fixes) —
  measured-zero-cost on x86, so a swap experiment starts from
  UB-clean code.
- Virtual dispatch on the facade (~32 virtuals per IEvioReader call) is
  real but small next to the copies — deprioritize until the profile
  says otherwise.

## Done criterion

Every subsystem has a recorded ceiling; the multithread track is run and
recorded; and either throughput sits at a defensible fraction of the
re-measured hardware ceilings (state the fraction and defend it from
the profile: what remains is startup, syscalls, or irreducible work) or
the remaining gap is explained in the report with the blocked-on items
(usually parked questions). Then: final report at
{space}/reports/phase3_report.md with the waterfall of accepted
gains per bench (baseline → final MB/s), the per-cell
baseline-to-final delta table, the final profile and re-measured
ceilings, the rejected- and trade-off-hypotheses sections (record why
each idea failed or what it trades), and an upstreaming section — the
ordered list of commits a JeffersonLab/evio pull request would
cherry-pick, each with its measured win and its risk note. FINDINGS.md
carries a line for every defect this phase surfaced, and any finding
whose status the optimization work changed is current there. Set
STATUS.md line 1 to `PHASE3 DONE — report at ...`, run the ASK sweep from
the common rules (every trade-off, every ceiling you stopped at, every
upstreaming judgement the user should confirm), and end the run.
