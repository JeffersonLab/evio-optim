# QUESTIONS

Answers are read at the start of the next run and applied per the
protocol in evio-lib-common.md. These entries block nothing — PHASE0 is
complete; they steer PHASE1/PHASE2 scope.

## Q1 2026-08-29 — How should PHASE2/3 handle F11 (C++ v6 reader fails at 4 GiB)? [closed 2026-08-29]
- Found: the C++ v6 read path throws "Bad Magic Word" once its position crosses 4 GiB (verified: 4.14 GB reads fully, 4.30 GB fails; files proven valid by an independent walk and by Java). Every corpus file is 15.5 GB.
- Why it matters: PHASE2 cannot benchmark the C++ large-file read path, and PHASE3's headline target is exactly that path.
- Options: A) fix F11 first thing in PHASE3 as a correctness-critical change, benchmark after; B) allow one targeted fix now, outside phase order, so PHASE2 baselines are honest; C) benchmark only sub-4 GiB slices and extrapolate. Recommendation: B + one line why: PHASE2 baselines measured on a broken reader would have to be re-measured anyway.
- Frozen until answered: none — PHASE0 artifacts are complete; PHASE1 does not touch large-file reads.
- Continuing meanwhile: n/a (run complete).
- ANSWER: superseded by the PHASE1 prompt (user confirmed 2026-08-29): F11 is a
  PHASE1 fix target (item 6, high severity), so PHASE2 benchmarks run on the
  fixed reader.

## Q2 2026-08-29 — Should PHASE1 pin known-broken behaviors as expected failures, or waive them? [closed 2026-08-29]
- Found: F2 (C++ corrupts byte-swapped float/double), F5 (C segfaults on swapped composite), F10 (C++ split crash), F9/F13 and the rest are recorded findings with reproducers.
- Why it matters: PHASE1's net protects current behavior. Pinning a bug as XFAIL locks its exact wrong output into the net (a fix then shows up as a test change to review); waiving leaves the area unwatched until a fix decision.
- Options: A) XFAIL tests that assert the current broken behavior, so any change — fix or regression — is visible; B) waiver entries excluding those cells from the gate until you decide on fixes. Recommendation: A; silent drift in broken areas is still drift.
- Frozen until answered: none.
- Continuing meanwhile: n/a.
- ANSWER: superseded by the PHASE1 prompt (user confirmed 2026-08-29): option A —
  item 6 mandates test-first XFAIL entries with failure signatures for every
  finding, flipped to PASS only by the fix that predicted the flip.

## Q3 2026-08-29 — Keep salvaged tail events in the canonical corpus only, or also make stock-equivalent variants?
- Found: the converter salvages 2/10/8 complete events from the truncated tails of files 00000/00001/00002; stock readers of the sources silently drop them. Corpus files therefore hold slightly more events than a stock read of the source sees; the manifest records both counts and the salvaged digests.
- Why it matters: PHASE2 comparisons of "read the v4 source" vs "read the v6 corpus" need equal event streams, or must always carve out the tail (the validation scripts already do).
- Options: A) keep as is — one corpus, prefix-scoped comparisons (current state, documented); B) additionally write .stock variants without salvaged events for exact stream equality. Recommendation: A; the carve-out is already scripted and B doubles corpus bookkeeping.
- Frozen until answered: none.
- Continuing meanwhile: n/a.
- ANSWER: (delegated, D19, 2026-08-30) A — one corpus, prefix-scoped
  comparisons. PHASE2 workloads use the converted corpus alone, so
  stream equality with the v4 source never enters a benchmark. [closed 2026-08-30]

## Q4 2026-08-29 — File the library findings upstream now?
- Found: F1–F14 in reports/phase0_findings.md, each with a minimal reproducer; F2/F5/F8/F10/F11/F14 affect production users regardless of this project.
- Why it matters: upstream may fix them independently, which changes what PHASE3 needs to do — and unreported crashes/corruption keep biting other users meanwhile.
- Options: A) file issues against JeffersonLab/evio now (I can draft them from the findings ledger); B) hold until the program ends and file with the optimization PR. Recommendation: A for the crash/corruption findings, B for the cosmetic ones.
- Frozen until answered: none.
- Continuing meanwhile: n/a.
- ANSWER: (user, 2026-08-29) draft after fixes — at PHASE1 end write one issue
  draft per serious finding (F2, F5, F8, F10, F11, F14) under reports/, each
  citing its reproducer and its fix commit on ai/phase1-tests; the user files
  them. [closed 2026-08-29]

## Q5 2026-08-30 — Which record word 9 reading should the framing lint enforce?
- Found: both reference writers emit word 9 = event-region bytes only; the Format Guide text (and D10's summary of it) sums index + user header + events. Readers ignore the field. Finding F16.
- Why it matters: PHASE3's optimized writer must emit something; a strict lint pins which convention counts as spec-clean. The tolerant lint accepts both, so a writer switching conventions would pass unnoticed.
- Options: A) keep the tolerant check (both readings pass); B) pin the observed writer behavior (event bytes only) as canonical and flag the FG sum; C) pin the FG text and XFAIL every current writer output. Recommendation: A until the CODA group clarifies the spec; the field is dead in practice.
- ANSWER: (delegated, D19, 2026-08-30) B — every existing file and both
  reference writers agree on event-region bytes; that is the de facto
  format. Pinning it stops a PHASE3 writer from switching conventions
  unnoticed; the Format Guide text gets an upstream issue draft. Ruler
  change executed under D18-style proof: lint edit + net_freeze
  regeneration in one commit, gate green before and after with
  unchanged verdicts. [closed 2026-08-30]

## Q6 2026-08-30 — Should file-backed compact reading (F19) get a real implementation?
- Found: EvioCompactReader on a FILE throws on every getEvent — Reader only builds event nodes for buffers; Java memory-maps files instead. Buffer-backed compact reading works and is tested.
- Why it matters: a public read path is dead for files; PHASE3 might want the compact path for zero-copy benchmarks.
- Options: A) implement mmap-backed file buffers (faithful to Java, lazy paging, larger diff); B) load-whole-file into a buffer in the compact reader (small diff, RAM = file size); C) leave the XFAIL pin and document the buffer-mode workaround. Recommendation: C for this phase, A if PHASE3 wants the compact path.
- ANSWER: (delegated, D19, 2026-08-30) A — a public read path that
  throws on every call is dead weight for a production library, and
  PHASE3's lazy-parsing seed needs the compact path on files. mmap
  matches Java's behavior and handles files larger than RAM; the
  ByteBuffer isMappedMem plumbing already exists. Fallback to B only
  if mmap breaks the ByteBuffer contract in a way a bounded diff
  cannot absorb. [closed 2026-08-30]

## Q7 2026-08-30 — getNumEventsRemaining is off by one in BOTH libraries (F20) — fix upstream or pin?
- Found: before the first sequential read, C++ AND Java return maxEvents+1 (sequentialIndex sentinel -1 enters the subtraction). The C++ line is a faithful port of Reader.java:751.
- Why it matters: fixing C++ alone breaks cross-library agreement; the doc contract ("number of events remaining") is violated by both.
- Options: A) fix both libraries in this program (Java change needs your blessing — it is a ruler change); B) pin with XFAIL (current state) and file upstream with the issue drafts; C) fix C++ only and accept divergence. Recommendation: B; the drafts will carry it.
- ANSWER: (delegated, D19, 2026-08-30) A — fix both sides so the
  documented contract holds and cross-library agreement survives. The
  Java change follows D17 (pristine rebuild, byte-identical golden
  regeneration, green gate with the rebuilt jar). [closed 2026-08-30]

## Q8 2026-08-30 — What should the block/record-count APIs return (F3/F4)?
- Found: C++ getBlockCount returns 0 on sequential v4 reads; Java returns 1 for a physically 2-block file (ignores the empty last block); v6 readers disagree about counting the trailer, and writers disagree about the file-header record-count word (the lint accepts both).
- Why it matters: any C++ fix must pick a semantic — match Java, match the file, or match the spec reading — and each choice breaks a different agreement.
- Options: A) pin current behavior (XFAIL stays) and put the semantic question in the upstream issue drafts; B) decide here (say: physical blocks including empty last, trailer excluded) and change both libraries. Recommendation: A — a metadata API contract is upstream's call.
- ANSWER: (delegated, D19, 2026-08-30) B — a count API that returns 0
  for a readable file is broken under any semantic. Chosen semantic,
  applied to both libraries: the count of data-bearing blocks/records —
  the v4 empty terminator block and the v6 trailer are excluded. That
  keeps Java's v4 answer unchanged (1 for data+terminator), repairs
  C++ v4 (0 becomes the data-block count), and aligns the v6 readers.
  The issue draft records the chosen semantic for upstream review.
  [closed 2026-08-30]

## Q9 2026-08-30 — TSAN found real races (F24 synced-reader broken, F25 writer shutdown) — fix now or baseline for PHASE3?
- Found: 8 deduplicated race signatures over the MT smoke set (tsan_baseline.txt). F24 is functionally wrong (a shared synced=true EvioReader delivered 21/18 events under TSAN scheduling); F25 is a shutdown-window race with clean output.
- Why it matters: PHASE3's MT track must not ADD signatures; whether these get fixed decides its starting baseline. The synced-reader contract is publicly advertised and broken.
- Options: A) baseline as-is, fix upstream via the issue drafts (current state); B) attempt the F24 mutex fix in a PHASE1 follow-up run under the test-first protocol; C) declare synced mode unsupported in docs. Recommendation: A — root cause for F24 needs a locking design review, exactly the "least reviewable change" the phase rules warn about.
- ANSWER: (delegated, D19, 2026-08-30) B, extended to F25. The F24 root
  cause turned out mechanical, not a design question: every "synced"
  method in EvioReaderV4 AND EvioReaderV6 uses
  `if (synchronized) { lock_guard lock(mtx); }` — the guard unlocks at
  the closing brace and protects nothing (a working whole-method lock
  would deadlock parseNextEvent → nextEvent, so it never worked). Fix:
  recursive mutex (Java synchronized is reentrant — this is a port)
  held for the whole method when synced. F25 fixed at its root.
  tsan_baseline.txt regenerated afterward as a recorded ruler change.
  [closed 2026-08-30]

## Q10 2026-08-30 — Long-tail coverage deferrals: veto any you want tested next run
- Found: the coverage map (reports/phase1_coverage.md) waives a set of leaves with reason "deferred (Q10)": split-name substitution matrix (leaves 50-54), compressed-region byte-level checks (38), dictionary description/embedding corners (64-67 partially), socket transport (92), error-code taxonomy (96). Every reachable leaf has at least a harness cell or a waiver; these waivers are depth, not absence.
- Why it matters: the phase rule gives you the veto between runs — anything you name gets a test in a follow-up run before PHASE1.5 moves the net into CI.
- Options: A) accept the waivers (they carry to PHASE1.5 as-is); B) name specific leaves for a follow-up test batch. Recommendation: A, with leaves 50-54 (split naming) first in line if the splitting feature matters to your DAQ users — its crash fix (F10) makes them testable now.
- ANSWER: (delegated, D19, 2026-08-30) A for the depth waivers, B for
  leaves 50-54: PHASE3's flush/split experiments touch exactly the
  splitting path F10 crashed in, so the split-name substitution matrix
  gets a test batch in the bug campaign. The other waivers stand.
  [closed 2026-08-30]

## Q11 2026-08-30 — perf is unavailable in this container; PHASE3 profiling falls back to callgrind
- Found: no `perf` binary, no sudo to install linux-tools, and kernel.perf_event_paranoid = 2 (self-profiling would work if the binary existed). valgrind 3.x IS present; heaptrack is not.
- Why it matters: PHASE3's Step 0 hard-depends on profiling. callgrind on the quick sets gives exact relative instruction counts (the planned fallback) but ~20x slowdown and no wall-clock attribution for IO waits.
- Options: A) run the container with linux-tools installed (or mount a static perf) before PHASE3; B) accept the callgrind-on-quick-set fallback for the whole program. Recommendation: A if a container rebuild is cheap; the PHASE2/PHASE3 runs proceed on B meanwhile.
- ANSWER:
- PHASE4 note (2026-08-30): still unanswered; PHASE4 proceeds on the callgrind fallback (option B in practice). Open for the user — a container with perf would sharpen wall-clock attribution.

## Q12 2026-08-30 — MT raw-read cells are too noisy for verdicts; parse-only MT verdicts instead?
- Found: N independent raw readers of one hot quick set spread up to 27% (they saturate page-cache bandwidth at ~7.5 GB/s aggregate); MT parse cells spread <= 4%.
- Why it matters: PHASE3's MT track needs a readable verdict cell; a 30% band accepts almost anything.
- Options: A) MT verdicts use read_parse cells only, raw MT recorded as diagnostic (current noise_bands.md stance); B) build a dedicated larger MT quick set (~2 GB) to stabilize raw MT. Recommendation: A; raw MT saturates memory bandwidth, so its number tests the machine more than the library.
- ANSWER:
- PHASE4 note (2026-08-30): proceeding under option A (parse-only MT verdicts; raw MT diagnostic) — already the noise_bands.md stance.

## Q13 2026-08-30 — Record the optional Java-library context point before PHASE3?
- Found: the PHASE2 prompt marks a Java read/write point on the same workloads as optional context ("different runtime, not a target"); it was skipped to keep the phase moving.
- Why it matters: only for framing claims like "C++ is Nx Java" in the final writeup; PHASE3's loop does not use it.
- Options: A) skip (current state); B) record one Java read + one write point on the quick sets (~15 min work). Recommendation: A unless the final report should carry the comparison.
- ANSWER:
- PHASE4 note (2026-08-30): proceeding under option A (skip); can be recorded any time if the final writeup should carry the comparison.

## Q14 2026-08-30 — Should decode-ahead (v5) be default-on upstream, and with what knobs?
- Found: the accepted decode-ahead prefetcher gains +39-81% on compressed sequential parse and +47% on hot uncompressed full reads, but costs fast consumers of small hot compressed files ~9% (t1) and parallel same-host readers ~14-18% at t2/t4 (each reader spawns a prefetch thread; memory bandwidth contention) — all inside the recorded noise bands, all measured paired.
- Why it matters: as committed it is always-on for sequential file reading. Upstream may prefer a knob (enable/disable, or auto-off when consumption outpaces the worker).
- Options: A) keep always-on (current, simplest; costs are band-inside); B) add a setter defaulting on; C) default off, opt-in. Recommendation: A for this program's branch, B for the upstream PR.
- ANSWER:
- PHASE4 note (2026-08-30): prompt precondition applied — decode-ahead stays on and PHASE4 adds an enable knob (additive setter, default on). Question stays open for the upstream-PR default.

## Q15 2026-08-30 — Raise the LZ4 acceleration default, make it configurable, or leave it?
- Found: Compressor.h hardcodes lz4Acceleration = 1; single-threaded LZ4 writes are compression-bound at ~605 MB/s. Higher acceleration trades file size for speed (not measured — a default change alters every user's output ratio).
- Why it matters: the biggest remaining ST write lever, but it is a user-visible default.
- Options: A) leave it, note in the PR; B) additive setter, default unchanged; C) raise the default after measuring the ratio cost on real data. Recommendation: B.
- ANSWER:
- PHASE4 note (2026-08-30): prompt precondition applied — option B: additive acceleration setter, default 1 (output bytes unchanged unless the caller opts in). Lands with p4v5.

## Q16 2026-08-30 — Cold-read gap diagnostic (raw 1.5 GB/s vs 2.9 disk): pursue?
- Found: cold sequential raw reads reach ~52% of the contemporaneous disk ceiling; WILLNEED prefetch made it WORSE both ways (v4, negative result); v5's worker overlap did not move cold uncompressed raw (+1.8%). The remaining gap is unexplained (candidates: seekg get-area resets, btrfs readahead interaction, allocation on the cold path).
- Why it matters: ~2x potential on cold uncompressed reads if explained; but two experiments already bounced.
- Options: A) leave as a documented open item with the evidence; B) fund a dedicated diagnostic session (blktrace-style IO tracing, if the container permits). Recommendation: A now, B if cold throughput matters to production DAQ replay.
- ANSWER:
- PHASE4 note (2026-08-30): PHASE4 itself is the funded diagnostic — p4v1 (mmap envelope) attacks exactly this gap; T1 is the success criterion.

## Q17 2026-08-31 — Cold-read backend default: O_DIRECT or cache-shared?
- Found: the p4v2 pipeline reads cold files via O_DIRECT at the device rate (4240 MB/s single reader, 2.9x) but bypasses the page cache, so N readers of the SAME cold file each pull it from disk (4 parses: 2388 MB/s aggregate vs 5061 cache-shared). EVIO_PIPELINE_DIRECT chooses; the PoC branch defaults to direct.
- Why it matters: the shipping default decides which workload pays: single-pass DAQ replay (direct wins 2.6x) or shared-file analysis re-reads (cache wins 2.1x).
- Options: A) default direct (max single-pass; document the knob); B) default cache-shared (safe for farms; direct opt-in); C) auto-heuristic (e.g. direct only above a size threshold) — more magic, harder to reason about.
- Recommendation: B for upstream (a farm quietly regressing 2x is worse than a replay job the operator can tune), A for this PoC branch (already so).
- ANSWER:

## Q18 2026-08-31 — PHASE4 upstreaming: which track for the envelope machinery?
- Found: PHASE4 delivered zero breaking API changes — the 2.9x cold / 7.6-17.9x scan / knob gains are additions plus internal machinery (register: reports/phase4_api_changes.md). Track A (mergeable as-is): F31 fix, p4v3 scan fix, p4v4 make_shared, p4v5 acceleration knob, the borrowed-view accessors with their tests. Track B (PoC evidence for a design conversation): p4v1 mapping + p4v2 pipeline — they change default IO behavior (mmap, O_DIRECT, worker threads) and carry policy defaults (Q14/Q17) upstream maintainers should own.
- Why it matters: a JeffersonLab/evio PR containing worker threads and O_DIRECT by default is a much bigger review than the same code default-off.
- Options: A) one PR, everything default-on (as this branch runs); B) two PRs — track A default-on, track B default-OFF behind the knobs with the measurement report attached; C) track A only, keep the pipeline on our fork.
- Recommendation: B — the numbers make the case better than defaults imposed on maintainers.
- ANSWER:
