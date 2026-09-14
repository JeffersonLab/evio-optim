# evio-lib PHASE2 — the performance framework

Read /work/evio-lib-common.md first: the environment, work protocol,
FIX / ASK / PARK / STOP, documentation, coding and git rules there stay in
force — including `{space}`, the workspace it anchors at
/work/space-evio-lib-23 (a carried-forward copy of /work/space-evio-lib,
which stays as the frozen PHASE0/PHASE1 record).
This file defines only the PHASE2 task.

## Goal

Build the measurement instrument the PHASE3 optimization loop will live
inside: fixed workloads, benchmark executables, a run protocol, recorded
baselines, and hardware ceilings. The instrument must make cheating
structurally hard — PHASE3 changes the library and reruns these
benchmarks; every shortcut a benchmark permits will eventually be taken.
No library changes in this phase.

## Preconditions (verify, do not rebuild)

- PHASE0 artifacts: the golden corpus + manifests, and the converted
  pure-evio6 SRO corpus at /data/evio-lib/corpus/ with its committed
  manifest ({space}/golden_manifest/corpus.yaml — verify hashes;
  produce the LZ4 variant with the unmodified library only if PHASE0
  delivered uncompressed alone).
- PHASE1 artifacts: run_gate.sh (--quick, --full, --selftest,
  --tsan-mt) behaving as recorded, the canon tools, and
  net_freeze.manifest enforcement. The library on this branch carries
  the PHASE1 fixes: every baseline in this phase is measured on the
  fixed library, and {space}/reports/phase1_fixes.md names which
  benchmarks those fixes unblocked (F11 in particular — large-file v6
  reads were unmeasurable before it).
- PHASE1.5 was skipped for this run (user decision 2026-08-30): there
  are no CI workflows. Ignore CI-related preconditions.

A missing /data artifact with committed generators + manifests is the
regeneration row of the common table; present-but-mismatching is the
broken ruler.

## Step 0 — build type, ceilings, tools (first milestone)

1. Create the phase branch `ai/phase2-benchmarks` from the PHASE1 tip
   (PHASE1.5 skipped; the tip includes the post-PHASE1 bug-fix campaign) in
   both repositories, and record the starting commit in STATUS.md.
   **Pin the build**: all perf builds configure with an explicit
   `-DCMAKE_BUILD_TYPE=RelWithDebInfo` (optimized with symbols — the
   evio CMakeLists sets NO default build type, so an unpinned configure
   silently benchmarks an -O0 library and every number in the program
   is wrong science). Record the exact configure line in ENVIRONMENT.md
   and ceilings.md; the build type and flags are part of the frozen
   ruler, and history.csv carries a build_flags column so every
   recorded number names its build. Run `run_gate.sh --full` once on
   this build; record the library git SHA.
2. Measure the hardware ceilings on /data and record them in
   {space}/perf/ceilings.md: dd O_DIRECT sequential read and
   write at 64 KiB / 256 KiB / 4 MiB blocks; **buffered sequential
   write timed through fdatasync at the same block sizes** (the
   write benches are buffered — their ceiling fraction needs a
   like-for-like denominator); cold buffered read (fadvise DONTNEED
   first); hot page-cache read; a small memcpy-bandwidth probe; and
   MemTotal next to the workload sizes (hot-cache claims depend on
   residency). These are the denominators for every
   "fraction of ceiling" claim — and they are re-measured at PHASE3
   Step 0 and before final claims, because disk ceilings drift as the
   filesystem fills.
3. **Prove the profiling tools**: run a perf-record smoke test in this
   container, and check heaptrack/valgrind availability; record results
   in ENVIRONMENT.md. perf is commonly blocked in unprivileged
   containers (perf_event_paranoid / CAP_PERFMON) and PHASE3's Step 0
   hard-depends on profiling — if it is blocked, ASK a
   container-configuration question NOW (it freezes nothing: this
   phase's own profile is orientation-only, and the question is for
   PHASE3) and note the callgrind-on-quick-set fallback for PHASE3.
4. Write the variance protocol: repeats, medians, and the spread
   measured on an unchanged binary — **per cell class** (hot/cold ×
   quick/full × single/multi-thread at minimum), stated in relative
   terms; cold, MT and full cells spread far wider than hot quick ST
   cells and one global band would mask or excuse the wrong things.
   These per-class spreads are the **noise bands** PHASE3's
   accept/reject rule uses; PHASE3 re-measures them when its baseline
   adoption fires and when cumulative accepted gain on a bench passes
   ~30%.

## Workloads (fixed after this phase)

Two data profiles, because per-event overhead and per-byte overhead
optimize differently:

- **W-SRO** — the converted pure-evio6 SRO corpus from PHASE0 (large
  ~180 KB events, realistic streaming payloads): the full converted
  file 00000, uncompressed + the LZ4 variant.
- **W-SMALL** — a synthetic corpus of small events (~1—4 KB: nested
  banks, mixed data types, a composite-data admixture, a dictionary),
  generated by a deterministic seeded generator you write against the
  unmodified library; a few GB uncompressed, plus an LZ4 variant. Small
  events are the common physics-DAQ profile and stress per-event costs
  the SRO profile hides.
- Each workload gets a **quick variant** (a fixed prefix subset written
  once, a few hundred MB) for fast iteration. Verify once that
  quick-set deltas track full-set deltas using a CONFIGURATION delta
  (e.g. 1-thread vs 2-thread write, or uncompressed vs LZ4 read) —
  this phase cannot make library changes; phase2_report.md instructs
  PHASE3 to re-verify tracking on its first accepted experiment.
- Every workload file enters
  {space}/perf/workload_manifest.yaml: file sha256, lib_git_sha
  of the generating build, event count, CONTENT digest, byte size —
  plus the per-bench-flavor expected digests defined below. Workloads
  are frozen artifacts: regenerating one after this phase is the
  gate-change row.

## Benchmark executables

C++ programs in the evio repo (on the phase branch, e.g. under
src/bench/), built by the normal cmake build with the pinned build type,
each measuring ONE path through the public API:

- **bench_read_parse** — EvioReader sequential full-tree parse of every
  event.
- **bench_read_raw** — Reader record-level sequential event-buffer
  delivery.
- **bench_read_compact** — EvioCompactReader/EvioNode structure scan.
  Scope: the v6 compact path REJECTS file and compressed sources for
  node access (a library limitation PHASE3 is expected to attack, per
  its lazy-parsing seed), so this bench loads an uncompressed quick-set
  slice into a ByteBuffer and scans the buffer; its matrix row covers
  buffer × uncompressed cells only, the rest recorded N-SUPPORTED with
  the library reference. The baseline gap IS the point.
- **bench_write** — write a prepared in-memory event set through
  EventWriter, uncompressed and LZ4 (file target and a to-memory-buffer
  variant). The prepared set is BOUNDED: load the quick-set events once
  (untimed, ~1—2 GB cap), then cycle them in the timed region until the
  total logical bytes written reach the full workload's size; record
  the cap and cycle count in perf/README.md and the bench header
  comment — never load a full 15.5 GB workload into RAM. **Cycling
  guard**: the bench reports first-cycle and later-cycle throughput
  separately; later cycles beating the first beyond the noise band
  flags the run (library-side memoization keyed on object identity
  would be measuring memcpy, not writing).
- **bench_copy** — a true streaming pipeline: reads the workload file
  start to finish with bounded memory (EvioReader → EventWriter) and
  writes everything it reads. No cycling — this is the distinct-events
  write check the cycled bench cannot provide.
- **Thread-count parameter from day one** where the API offers
  concurrency (EventWriter compression threads, WriterMT; parallel reads
  of separate files) — the MT track of PHASE3 must not need new
  benches. perf/README.md documents each bench's actual thread topology
  per setting (an MT writer at "1 compression thread" still runs
  producer + compressor + writer threads) and names the single-thread
  baseline cell of every MT series.

Rules that make the numbers trustworthy:

- **Every bench consumes what it reads and proves it** — but different
  benches legitimately touch different things, so the workload manifest
  records one expected digest PER BENCH FLAVOR, computed once at freeze
  time by a reference pass: structure+payload for bench_read_parse, raw
  bytes for bench_read_raw, structure-only for bench_read_compact.
  Read-flavor digests CHAIN (event index, event length) with the
  payload bytes — a byte-stream-preserving event-boundary bug must
  change the digest — and run_bench.sh also compares each bench's
  reported event count against the manifest count on every run. The
  flavor digest is a fast non-cryptographic hash (xxh3 or similar;
  sha256 stays for freeze-time file hashing). `digest_ok=false` OR an
  event-count mismatch invalidates the run — no result row. A
  digest-off mode exists only for the overhead measurement below; its
  rows carry digest_ok=off and are barred from verdicts and quoted
  numbers.
- **Write-side timing includes delivery**: for file-target write benches
  the timed region ends after writer close AND fdatasync of the output
  file — MB/s is defined over that interval (otherwise close/flush cost
  migrates past the timer and OS writeback hides gigabytes of dirty
  pages; the syscall/flush-pattern seed of PHASE3 is exactly such an
  experiment). Buffer-target variants end at buffer completion and say
  so.
- Write-side digest semantics: bench_write and bench_copy digest the
  prepared/streamed input against the manifest. Output correctness is
  proven by `run_bench.sh --accept` (defined below) — a write path
  broken in a fast way must not survive an accepted experiment.
- The timed region contains all work needed to produce the digest and
  (for writes) deliver the bytes. Anything excluded from timing (the
  bounded event preparation) is named in the bench's header comment.
- Measure the digest's own overhead once per read bench (digest-on vs
  digest-off pass) and report it; PHASE3 re-measures it at its Step 0
  and before final ceiling-fraction claims (a fixed digest cost grows
  as a fraction of shrinking wall times).
- Write benches record BOTH logical bytes and on-disk bytes in their
  own history.csv columns (bytes_logical, bytes_disk). perf/README.md
  fixes the verdict metrics once: writes are judged on logical MB/s
  (on-disk bytes and compression ratio are diagnostics); compressed
  reads on decompressed MB/s; bench_read_compact on logical bytes
  spanned (the scan does not touch most payload bytes — say so).
- Startup is measured once (empty-input run) and reported separately;
  bench numbers subtract nothing silently. The prior project misread
  0.65 s of process startup as an I/O cost and burned an experiment on
  it — keep startup visible.

## The harness

- `{space}/scripts/run_bench.sh <label> "<notes>" ...` runs a
  bench × workload × threads × cache-state cell: warmup pass, R
  repeats — **each repeat its own process invocation** (allocator and
  mapping state must not persist across repeats; startup stays visible
  per the startup rule) — then appends ONE row per cell to
  {space}/perf/history.csv (date, label, bench, workload,
  threads, cache_state, wall_s median, spread, MB/s, events/s,
  bytes_logical, bytes_disk, digest_ok, lib_git_sha, dirty_sha,
  build_flags, notes). dirty_sha = sha256 of `git diff` in /work/evio
  (empty when clean) — every row names its exact code state, committed
  or not. Numbers are quoted only from history.csv rows — never from an
  unrecorded run.
- Cache protocol: hot = one warmup read, then a page-cache residency
  probe — full workloads that cannot be fully resident are recorded
  cache_state=partial, never "hot". Cold = fadvise DONTNEED on the
  input, verified by the probe, before each repeat; residual pages
  above a named threshold invalidate the repeat exactly like
  digest_ok=false, and the bench closes/unmaps the input between cold
  repeats so DONTNEED can act (an mmap-holding process pins its own
  cache). The measured resident fraction is recorded with the cell.
- **Cell isolation**: before each cell's cache-state setup,
  run_bench.sh syncs and waits for /proc/meminfo Dirty to fall below a
  threshold (a write cell's background writeback must not bleed into
  the next cell's timed region), and no other compute job runs while a
  cell is timed. Write outputs go to one named scratch directory under
  /data/evio-lib/ and are deleted after their checks; run_bench.sh
  refuses to start a write cell with less than 2× the expected output
  free.
- **`run_bench.sh --accept`** — the acceptance mode PHASE3 invokes
  before recording any ACCEPTED verdict (distinct from run_gate.sh
  --full, which is the correctness gate): runs the full sha256
  workload verification, and re-reads the written output of EVERY
  distinct written configuration (bench × workload × codec × threads ×
  target) from the timed run's actual output file, canon-checking its
  CONTENT digest against the cycle-aware expected value (the input
  digest sequence repeated cycle_count times, recorded in the
  manifest).
- A plotting script (uv python) renders the baseline matrix and, later,
  PHASE3 progression from history.csv.
- **Freeze mechanism**: at phase end record sha256 of every bench source
  file, the harness scripts, workload_manifest.yaml, ceilings.md, the
  variance/noise-band record, perf/README.md, and every workload file
  in {space}/perf/FREEZE.manifest. Verification is split so it
  cannot perturb measurements: the small text files and bench sources
  are hashed on EVERY run (cheap); workload files are checked by
  size+mtime on every run, with a full sha256 pass only at freeze time,
  at PHASE3 Step 0, and in --accept runs — and any full hash runs
  BEFORE the cache-state setup, never between fadvise and the timed
  region. run_bench.sh refuses to run on any mismatch. PHASE3 cannot
  silently move the ruler.

## Baselines (the phase's main measurement)

On the unmodified library, record the full matrix: every bench × every
supported workload cell (quick + full) × 1 thread, plus the natural MT
points (writer compression threads, WriterMT) — hot cache, with one
cold-cache series for the read benches on the full workloads. Produce
{space}/reports/phase2_report.md: the baseline table, each number
as a fraction of its ceiling, the variance protocol and per-class noise
bands, the instruction PHASE3's first accepted experiment re-verifies
quick-vs-full tracking, and a first where-the-time-goes sketch (a
coarse profile of bench_read_parse and bench_write on W-SRO, with
whatever profiler Step 0 proved out) as orientation for PHASE3 —
orientation only, the PHASE3 Step 0 redoes profiling properly.

Optional, if the phase has budget left: one Java-library read and write
point on the same workloads, clearly labeled as context (different
runtime, not a target). Precedent exists: Jon Zarling's
benchmark_seg42_len.sh on the `evio-6-hallb-sro` branch timed the same
scan through libeviocc vs the Java jar — evidence the C++-vs-Java gap
already worried the maintainers (the script is stale; see
{space}/notes/sro-format-and-converter.md §1).

## Done criterion

Build type pinned and recorded; ceilings (including the buffered-write
probe) recorded; profiling-tool status recorded (with the container
question parked if perf is blocked); workloads + workload_manifest.yaml
frozen with per-flavor digests; benches + harness built — --accept mode
included — and FREEZE.manifest written and enforced; the full baseline
matrix in history.csv with per-class variance characterized and the
noise bands stated; any defect found while benchmarking recorded in
{space}/reports/phase2_findings.md and indexed in
{space}/reports/FINDINGS.md (recorded, never fixed — this phase does not
touch the library); the report written. Set STATUS.md line 1 to
`PHASE2 DONE — report at ...`, end the run. Before ending, run the ASK
sweep from the common rules: anything about workload choice, ceiling
interpretation or what PHASE3 may optimize that the user should rule on
goes into {space}/QUESTIONS.md as a plain question.
