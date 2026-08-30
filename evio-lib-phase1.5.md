# evio-lib PHASE1.5 — the net in CI

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / ASK / PARK / STOP, documentation, coding and git rules there stay in
force — including `{space}`, the workspace it anchors at
/work/space-evio-lib.
This file defines only the PHASE1.5 task.

## Goal

Move as much of the PHASE1 net as a hosted runner can carry into GitHub
Actions, so a pull request against JeffersonLab/evio gets the net's
verdict without this project's machine, its /data mounts or its corpus.

The net is worth little to the maintainers if running it requires the
container this project runs in. What survives that move is what will
still be protecting the library a year from now.

Two things this phase must be honest about:

- **What cannot go to CI is a deliverable too.** A CI tier that looks
  complete but silently omits half the checks is worse than one that
  states its omissions. The report names every check that stays local
  and why.
- **You cannot watch a GitHub run.** The runs never push, so no workflow
  you write will execute on GitHub during this phase. The deliverable is
  the workflow files plus local proof that the same commands, in the
  same order, on a clean checkout with no /data, produce the verdicts
  the workflow claims. The first real Actions run belongs to the user.

## Preconditions (verify, do not rebuild)

PHASE1 artifacts: the Catch2 suite, cross_check.py, the framing lint,
run_gate.sh with its --quick/--full/--selftest/--tsan-mt modes,
gate_expected.yaml + gate_additive.yaml, net_freeze.manifest, the
PHASE1 fix commits, and {space}/reports/FINDINGS.md. The index says
which defects are still OPEN, and an OPEN one is a check that must keep
its recorded verdict in CI rather than a check to leave out. Run
`run_gate.sh --quick` once before changing anything: a net that is not
green here cannot be moved anywhere.

The library's existing workflows (evio/.github/workflows/) are the
starting point, not a blank page:

- `c_tests.yml` — pull requests to main; ubuntu-latest; apt installs
  cmake, build-essential, boost filesystem/thread/chrono, liblz4,
  doxygen; `cmake -S . -B build -DMAKE_EXAMPLES=1`; build; `ctest
  --output-on-failure`.
- `java_tests.yml` — JUnit on pull requests to main.
- `doc_generation-6.0.yml` — doxygen + javadoc on push to main.

Read all three before writing anything. Extend what exists; a second
workflow that duplicates `c_tests.yml` is a maintenance burden the
maintainers did not ask for.

## Step 0 — a clean-checkout run (first milestone)

1. Create the phase branch `ai/phase1-5-ci` from the PHASE1 tip in both
   repositories and record the starting commits in STATUS.md.
2. Clone the library into a scratch directory from the phase branch —
   a clean tree, no build directory, no /data mounts visible to the
   commands you run. Build it with the workflow's own configure line
   plus the pinned build type, and run ctest. Record what breaks: every
   PHASE1 test that depends on a path under /data, on the container's
   JDK tarball, or on a file this checkout does not carry is a test that
   cannot be in the per-PR tier as written.
3. Write that inventory to {space}/notes/ci_inventory.md: every gate
   check id → the tier it can run in → what it needs. This inventory
   drives every later decision in this phase, and it is what the report
   turns into the local-only list.

## The tiers

Assign every check to exactly one tier. Runner budget is the constraint
that decides: a hosted ubuntu-latest runner has roughly 4 cores, 16 GB
RAM, ~14 GB free disk, and a per-PR job that takes longer than ~10
minutes stops being run.

- **Tier A — every pull request, target under 10 minutes.** Build the
  C++ library and the Catch2 suite with the PHASE1 configure line, run
  ctest, run the framing lint over the files the tests write. This is
  the tier that must never be slow enough to be disabled.
- **Tier B — every pull request, if it fits the budget.** Regenerate the
  small golden cases from the committed generators, canonize them, and
  compare against the recorded canonical digests. **Compare digests,
  never file hashes**: the manifest's sha256 rows describe bytes
  produced by one compiler on one host, and a runner's toolchain may
  legally produce different bytes for the same content. A file-hash
  check belongs to the local gate only.
- **Tier C — every pull request, cross-library.** With `setup-java` and
  the C library built from the same tree, run the cross_check.py cells
  whose inputs the tier-B regeneration produced. Java is the reference
  implementation; a C++ change that breaks agreement with it is exactly
  what a maintainer wants a pull request to catch.
- **Tier D — scheduled, not per-PR.** ASAN+UBSAN over the Catch2 suite,
  TSAN over the MT smoke set compared against tsan_baseline.txt. These
  cost too much for every push and matter too much to drop; a nightly or
  weekly `schedule:` trigger with `workflow_dispatch:` for manual runs.
- **Local only.** Everything the runner cannot hold: the SRO corpus
  passes, the converted-corpus digest anchor, any case needing files
  larger than a few hundred MB, and the F11 4 GiB regression (generating
  and reading a 4 GiB file exceeds a per-PR budget — decide between the
  tier-D trigger and local-only, record the decision, and say plainly in
  the report that CI does not cover it if it stays out).

## The work

### 1 — workflow files

Extend `c_tests.yml` for tier A rather than adding a parallel workflow,
and add the tiers that need their own triggers as their own files. Every
workflow:

- pins action versions and the compiler/JDK versions it sets up;
- sets an explicit `timeout-minutes` per job, so a hang fails instead of
  burning the account's minutes;
- caches what is expensive and safe to cache (the Catch2 FetchContent
  download, apt packages), keyed on a hash of the files that decide the
  dependency set — never on a floating key;
- uploads, on failure, the artifacts a maintainer needs to diagnose
  without rerunning: the ctest log, the gate's ledger diff, and the
  canon digests of any file that mismatched;
- names its steps for the reader of a red run, not for the author.

The gate ledger is the verdict source in CI as it is locally: CI runs
the same run_gate.sh path where it can, so a check cannot pass in one
place and fail in the other for reasons nobody can see. Where a tier
cannot call run_gate.sh (no /data, no corpus), it calls the same
underlying script with an explicit scoping flag, and the flag's meaning
is documented in the workflow file itself.

### 2 — the local runner

{space}/scripts/run_ci_local.sh executes every tier's steps, in the
workflow's order, against a clean clone with no /data visible. This is
how the workflows are verified in this phase, and it is how a maintainer
reproduces a red CI run on their laptop. It prints, per tier, the same
verdicts the workflow would.

Lint the workflow YAML with actionlint (install it; record it in
ENVIRONMENT.md). A workflow that actionlint rejects is not finished.

### 3 — the failure story

A red CI run must tell a maintainer what broke without a debugging
session. For each tier, cause one deliberate failure locally through
run_ci_local.sh — a planted fault from PHASE1's selftest set is the
cheapest source — and read the output as a stranger would. If the
output does not name the check, the file and the expected-vs-observed
values, fix the reporting. Record each planted failure and the message
it produced in the report; this is the same negative-control evidence
PHASE1 required of the gate, applied to the CI surface.

### 4 — the contributor path

Write evio/doc/ci_and_tests.md (or extend the file the repository
already uses for this): how to run the suite locally, what each tier
covers, what CI does not cover, how to add a test, and how to update the
expected-results ledger when a change intentionally alters behavior.
Written for a maintainer who has never read this project's prompts —
name no phase, no ledger jargon, no run protocol.

## Phase-specific decision rows

- A check does not fit any tier inside the runner budget → record it as
  local-only in ci_inventory.md and continue; it is an ASK, not a PARK.
- The library's existing CI is red on the phase branch before you change
  anything → that is a PHASE1 regression: **STOP**. Nothing you add on
  top of a red baseline can be verified.
- A workflow needs a repository secret, a self-hosted runner, or any
  setting only the maintainers can grant → **ASK**, write the workflow
  so the tier is skipped cleanly when the setting is absent, and say so
  in the report.
- You are tempted to make a test pass in CI by loosening it → the
  gate-change row of the common table: **PARK**. The CI tier reports
  what the net says; it never redefines it.

## Done criterion

The workflow files exist on the phase branch and pass actionlint;
run_ci_local.sh runs every tier against a clean clone and reproduces the
verdicts the workflows claim; each tier has a recorded deliberate
failure with the message it produced; ci_inventory.md maps every gate
check to a tier or to local-only; the contributor document is written;
any defect found while moving the net into CI recorded in
{space}/reports/phase1_5_findings.md and indexed in FINDINGS.md;
everything committed per the git rules with the `evio-lib/phase1-5_`
subject prefix.

Write {space}/reports/phase1_5_report.md: the tier table (check → tier →
runtime), the local-only list with the reason per entry, the failure
messages a maintainer will see, the caching and timeout choices, and
what a maintainer must do to turn these workflows on. Set STATUS.md line
1 to `PHASE1.5 DONE — report at ...`, run the ASK sweep from the common
rules, end the run.
