# evio-lib PHASE4 — maximum-capacity proof of concept

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / ASK / PARK / STOP, documentation, coding and git rules there stay
in force — including `{space}`, the workspace at /work/space-evio-lib-23.
This file defines only the PHASE4 task.

## Goal

Prove how fast the evio6 C++ paths can go on this hardware. PHASE3
optimized under a frozen public API and recorded where that API's
obligations cap throughput (owned per-event copies, the shared_ptr
DOM, single-stream delivery). PHASE4 lifts that constraint as a proof
of concept: **change the library as the ceilings demand**, prefer API
addition over API change, and when a change is unavoidable, make it,
document it, and keep the evidence. The deliverable is a branch that
demonstrates near-system throughput on the real data plus an honest
account of what each gain cost in API terms — the input to an upstream
conversation, not a drop-in patch set.

What "close to system throughput" means here (primary targets, judged
against ceilings re-measured contemporaneously — rule 6 below):

- **T1 — cold sequential reading of the real 15.5 GB SRO file,
  uncompressed, through a supported access tier: ≥ 85% of the cold
  buffered-read ceiling** (the dd number; ~2.9 GB/s at last measure —
  the evio-optim project proved 100% is reachable on this stack with
  mmap + views, ledger in /work/space/notes/).
- **T2 — the same file LZ4-compressed, cold: ≥ 80% of the same
  ceiling** (decompression hidden behind IO and workers).
- **T3 — hot (cached) view-based streaming: ≥ half the memcpy
  ceiling** (~6+ GB/s) through the structural tier.
- **T4 — structured (tree or cursor) access with N workers: aggregate
  ≥ 2.5x the single-thread PHASE3 tip** on the SRO parse cells.
- Secondary, if budget remains: LZ4 writing scaled to the disk-write
  ceiling via worker count and an acceleration knob.

A target proven unreachable is an acceptable outcome IF the report
shows the measured wall (profile + paired numbers) and names what
system property it is (disk, memory bandwidth, allocator, kernel).

## Preconditions (verify, do not rebuild)

- PHASE1 net (run_gate.sh modes, ledgers, net_freeze) GREEN at the
  PHASE3 tip; findings index current ({space}/reports/FINDINGS.md).
- PHASE2 instrument (benches, workloads, FREEZE, run_bench.sh,
  noise_bands, ceilings) as the PHASE3 report leaves it.
- PHASE3 outputs: reports/phase3_report.md, the experiment ledger,
  and **notes/patches/v3_read_borrow.patch** — a premise-rejected
  change this phase's premise revives (rule 8 below): borrowed
  accessors gained little when every byte was consumed anyway; under
  T1/T3 view semantics they are a foundation stone.
- QUESTIONS.md: process Q11–Q16 answers per the common rules before
  Step 0. Unanswered Q14/Q15 default to: decode-ahead stays on with an
  enable knob added; LZ4 acceleration becomes a knob, default 1.

## The design center — three tiers, cleanly separated

The organizing idea (from the PHASE3 evidence and the architecture
discussion; write it up as reports/phase4_architecture.md as part of
Step 0): evio already contains three tiers, but they copy instead of
lending and the DOM bypasses the index. PHASE4 makes the separation
real:

1. **Envelope tier** (Reader/RecordInput): records, decompression,
   event boundaries. PHASE4 form: hands out **borrowed views**
   (pointer + length into the record or mapping) with an explicit
   validity contract; mmap-backed file input (MADV_SEQUENTIAL) as the
   default file mode where it measures faster; owned-copy delivery
   remains available for compatibility.
2. **Structural tier** (EvioCompactReader/EvioNode): the technical
   schema — tag/num/type/offsets over views, no payload copies, no
   decode. Already fast (100+ GB/s spanned); wire it to consume
   tier-1 views directly.
3. **DOM tier** (EvioReader/EventParser/BaseStructure): an optional
   convenience built ON the structural tier instead of re-walking
   bytes with its own copies; payload decode on demand. The existing
   API keeps working; its performance may change only upward on the
   benchmarked cells.

Parallelism cuts across tiers: records are independent units — a
record-parallel read/decode/index pipeline with an in-order delivery
window is the T2/T4 mechanism (PHASE3's v5 is the 1-worker special
case; the evio-optim ledger shows nthreads scaling to the ceiling).

## API policy for this phase (differs from PHASE3 — read carefully)

- **Addition first.** New entry points (view accessors, pipeline
  configuration, arena options) follow the additive path: tests in
  src/test/catch_additive/, entries appended to gate_additive.yaml,
  net_freeze.manifest updated in the same commit.
- **Change when the ceiling demands it — through the API-change
  rider.** Before implementing, the experiment's ledger entry names:
  the existing contract being changed, every gate entry/test it will
  affect, the new contract, and a migration note. The amended tests,
  amended ledger entries and net_freeze regeneration land in the
  experiment's own commit citing the rider. Any breakage NOT named in
  the rider is an unconditional REJECT. Keep the old symbol working
  (possibly slower) unless that is impossible; log every break in
  reports/phase4_api_changes.md.
- **Never amendable, PoC or not:** data-content correctness — canon
  CONTENT/FULL digests, workload flavor digests, run_bench.sh
  --accept, cross-library content agreement on unchanged formats, and
  the file-format bytes writers emit. A "faster" library that reads or
  writes different physics is a failed experiment, always.
- --tsan-mt with the empty baseline gates every threaded change.

## Measurement rules (user directive — record adoption as a DECISIONS.md entry)

1. **Same-session paired control.** An experiment's delta is its
   measurement minus a control run of the unmodified code, taken in
   the same session, back to back, under the same protocol. Never
   compute a delta against rows recorded in an earlier session or
   hours earlier — machine-state drift produces board-wide phantom
   shifts that read as results.
2. **Noise bands before verdicts.** At the next opportunity — and
   again after any large accepted gain — run an unchanged-binary
   repeat series per cell class (hot/cold cache, quick/full workload,
   single/multi thread, as applicable) and record each class's
   relative spread as its noise band in the ledger. A delta inside its
   band is not a result: not an accepted gain, not a regression. A
   cell whose wall time is too small to measure reliably (under
   ~20 ms, or under ~20x timer resolution) is excluded from verdicts
   entirely.
3. **Contamination check.** Before recording any verdict, inspect the
   measured cells the change cannot execute. If any of them moved
   beyond its band, the session is contaminated (cache history,
   background load, thermal state): discard the pair and re-run it.
   Never explain an untouched-cell shift away as part of the result.
4. **Pooled verdicts.** The verdict uses the pooled median of ALL
   recorded rows carrying the experiment's label. Re-measuring is
   allowed with a ledger note stating why; picking the favorable
   repeat is not a result.
5. **Startup stays visible.** Measure empty-input startup once, report
   it separately, and never subtract it silently — and never attribute
   it to a component. A prior loop misread 0.65 s of process startup
   as file-I/O cost and rejected its best change on that false
   premise.
6. **Denominators are contemporaneous.** A "fraction of ceiling" claim
   uses a ceiling re-measured near in time to the claim — disk and
   cache ceilings drift within a day (a measured case: −29% in one
   afternoon). Record the drift whenever you re-measure.
7. **Iteration budget.** One experiment iteration — the quick
   measurement pair plus the quick gate — must fit in 10 minutes. The
   full workload, the full gate and confirmation runs happen only at
   accept time. If the target effect is visible only in a slow cell
   (cold cache, huge file), measure that ONE cell during iteration and
   say so in the ledger — never the whole matrix.
8. **Premise-rejected patches are kept.** When an experiment is
   rejected because its premise failed (a profile misread, an
   environment assumption) rather than because the change itself is
   wrong, save the diff under
   {space}/notes/patches/<experiment-name>.patch and note in the
   ledger what observation would revive it. A rejected change can be
   right later; the premise, not the code, is what failed.

## Step 0 — first milestone

1. Branch `ai/phase4-maxcap` from the PHASE3 tip in both repositories;
   record the starting commits in STATUS.md. Pinned build type as
   before. Run --selftest, --quick and one bench_quick paired series
   as the resume cross-check; re-measure ceilings (rule 6) — these are
   the T1–T4 denominators.
2. Write reports/phase4_architecture.md: the three-tier design, the
   validity contract for borrowed views (who may hold a view and until
   when — this contract is the phase's most important sentence; write
   it before any code), and the delivery-window semantics for the
   parallel pipeline.
3. **View-consumer benches** (additive instruments, committed before
   the experiments they measure and frozen into FREEZE.manifest):
   bench_read_view — tier-1 view streaming, chained digest computed
   FROM the views (proves the bytes without owning them);
   bench_scan_select — a realistic selective-analysis pattern:
   structural scan of every event, full decode of a ~10% subset.
   Existing benches and their history stay untouched — T-targets are
   judged on the new benches where view semantics apply and on the
   existing benches where the old API applies.
4. Ledger: continue notes/PHASE3_EXPERIMENTS.md conventions in
   notes/PHASE4_EXPERIMENTS.md (hypothesis BEFORE implementation —
   the recorded lapse in PHASE3 is not repeated), experiment commits
   `autoresearch/p4v<try>_<name>`.

## Seed backlog (re-justify each against Step 0 numbers; order by
expected T-target impact)

1. **p4v1 mmap envelope + borrowed views** — mmap file input with
   MADV_SEQUENTIAL; revive v3's accessors on top; bench_read_view
   measures T1/T3. The evio-optim v3/v8 ledger is the prior: the
   1.5 GB/s wall there was exactly the kernel→user copy this removes.
2. **p4v2 record-parallel pipeline** — N workers read+decode+index
   records ahead, in-order delivery window; knob for worker count;
   generalizes PHASE3's v5. Targets T2 and cold T1; --tsan-mt gates.
3. **p4v3 structural tier over views** — compact scan and getEvent
   directly on tier-1 views (no per-event materialization);
   bench_scan_select's headline. Likely API-change rider territory for
   EvioNode buffer expectations.
4. **p4v4 DOM on the index** — EventParser builds trees from EvioNode
   offsets: one payload copy total per touched leaf, none per level;
   arena or pooled node allocation behind the existing shared_ptr
   types if the allocator still dominates the profile.
5. **p4v5 write-side workers + LZ4 acceleration knob** (secondary
   targets) — only after read T-targets are settled.

## Done criterion

T1–T4 each either demonstrated (paired end-to-end runs on the real
SRO files, labels p4-final-*, fractions against same-day ceilings) or
refuted with the measured wall named. reports/phase4_report.md: the
target table with fractions, per-experiment ledger summary, the
API-change register (every rider with its migration note), the
architecture write-up, and a two-track upstreaming section — track A:
mergeable as-is (additive, compat kept), track B: PoC evidence for an
API evolution discussion. FINDINGS.md current; ASK sweep (the API
changes the user must bless are the sweep's core); STATUS.md first
line `PHASE4 DONE — report at ...`; end the run.
