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
- ANSWER:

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
- ANSWER:
