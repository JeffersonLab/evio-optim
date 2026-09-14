# Review log — evio_lib_plan deck

Rebuild: `uv run --with python-pptx python build_slides.py`; renders kept per
version in render/vN/.

## v0 → v1 (self QA pass, 2026-08-29)

Defects caught on the rendered pages and fixed:

- s05 legend mismatch: legend showed green = exists, but the sro-files box was
  orange → box recolored green (the files exist; converter + corpus stay amber).
- s06 dead card interiors (2.6 in cards around 5 text lines) → cards tightened
  to 2.05 in; added the green "prompts written and panel-reviewed" strip so the
  green legend entry matches a real element.
- s04 top-heavy (empty bottom 2.4 in) → cards and text shifted down, text
  enlarged.
- s09 sparse bullets → enlarged to 14.5 pt with wider spacing.
- s10 empty bottom half → added the done-criterion line.
- s12 dead middle → closing line moved up; dangling legend removed.
- House style: removed rhetorical "X, not Y" constructions from s07, s08, s12.

## v1 → v2 (judge loop 1 — design/typography persona)

Verdict: deck fundamentally sound; one structural rebuild + 8 ranked minors.
Drastic change applied: s10 rebuilt — uniform teal loop boxes with the gate
box highlighted (solid fill, heavier border), a real elbow return connector
(verdict → rail → hypothesize), bullet columns pulled up, done criterion as a
banner strip. Minors applied: title rules unified to teal; undeclared blue
replaced (slate arrows, palette borders); color-semantics collisions fixed
(s02 offline-chains and s04 warning card to neutral fill; s11 cards to
teal/purple); s04 card titles top-aligned; explicit empty effectLst added to
kill shadows (x2t still draws faint ones — converter artifact, PowerPoint
renders flat); table headers unified to sentence case; prose table columns
left-aligned; s05 legend and s12 blocks rebalanced.
Declined: none.

## v2 → v3 (judge loop 2 — skeptical senior domain expert persona)

Verdict: measured numbers all check out against references; deck needed the
"what does the library do today" answer. Drastic change applied: new slide 6
"The library today — and honest expectations" with a REAL measurement made
for the deck (bench_scan.cpp: stock EvioReader full parse of the SRO file,
1.14 GB/s first pass / 1.6 GB/s hot, vs the 3.0 and 15.5 GB/s ceilings) and
the expectation / floor-outcome / cost / upstream framing that preempts the
44x arithmetic. Minors applied: "writer mistake" reframed (v4 container,
evio6 semantics); "one CI test wired in, three programs, zero assertions";
s02 title scoped to "Every byte CODA records goes through evio"; C library
row reworded to "referee only"; C++ gzip caveat added; "AI red-team
reviewed" labeling (honest about LLM personas); sharper silent-tail-drop
wording on s05; page-cache ceiling method labeled (dd, no O_DIRECT);
bench_read_compact workload cell corrected to the library's actual scope.
Declined: none.

## v3 → v4 (judge loop 3 — talk-flow / line-editor persona)

Verdict: flow is sound, no reorder; every cross-slide number verified
consistent (44x, 31x, 163 s, 3.7 s, 15.5 GB, ceilings, waterfall values,
105 leaves). Applied: all 19 line edits (jargon removed — "green-field",
"dry experiments", "legal framing", unexpanded acronyms; the repeated
frozen-rulers slogan now lives only on the guardrails slide; "honest
expectations" de-epitheted; number-notation unified to ≥4x; "PHASE3" typo
fixed) plus the loop-2 review-label edit that had silently failed to match
(ellipsis literal) — the plan slide now says "AI red-team reviewed".
Noted for the speaker: 15.5 GB (file) vs 15.5 GB/s (page-cache ceiling) is
a genuine coincidence, expect the question.
Declined: none.

One post-loop sync fix: the prompts' PHASE1 gate grew from two tiers to
three checks during the prompt review (a spec-derived framing lint closes
the tolerant-reader hole); slide 9 was rebuilt to three boxes to match.

Deck finished at v4: 14 slides, three judge loops, line-edit pass, every
v4 page render inspected.

## v4 → v5 (content gap: the feature tree was under-represented)

The deck reduced the one PHASE 0 deliverable that already exists — the
105-leaf feature tree — to a single stat callout on the PHASE 0 slide.
Added two slides after it:

- "How the format became a checklist": the extraction method (two spec
  documents, section-by-section reading with page citations, 105 numbered
  leaves, tagged by generation), the section inventory with per-section
  leaf counts, and the composition — 44 v6-only / 42 shared / 10
  v4-and-older. The 42 shared leaves are the argument for covering v4:
  shared code is the blast radius of any v6 optimization.
- "What one leaf buys": three leaves quoted verbatim with citations (an
  access mechanism, a padding edge case, a legacy path no library can
  write), the downstream chain leaf → golden case → test + matrix cell →
  coverage map or waiver, and the three places where the two spec
  documents contradict each other.

Counts verified by parsing feature-tree-draft.md, not estimated.
PHASE 0's first bullet trimmed so the deep-dive owns the detail.
Slide functions renumbered to match final positions. Deck now 16 slides.

## v5 → v6 (user review — titles and opening slides)

User verdict: several titles were "something not something" rhetoric that
told nothing about the slide ("a ruler the loop cannot bend", "ground truth
to measure against", "instrument first, optimize last"). Root cause: titles
written as the slide's moral instead of its label. A generalized rule was
added to /home/romanov/dev/slides_skill_v4.md (title = content in a
nutshell; three tests: body-covered, outline-from-titles, uniqueness) and
to its deliverables checklist.

Applied:
- Every title rewritten to state content: "PHASE 0 — a golden file set
  checking every evio feature", "PHASE 1 — unit test and cross-library
  check framework", "PHASE 2 — the benchmark and analysis framework",
  "PHASE 3 — run the performance autoresearch loop", "The plan — four
  phases, testing before any change", "Library constraints — full surface,
  3 languages, frozen API", "SRO data — v4 container, evio6 content:
  convert it", "The feature tree — 105 leaves extracted from the specs",
  "Each leaf becomes a golden file, a test, a matrix cell", "Guardrails
  for the autonomous runs", "Status — prompts ready, PHASE 0 runs next".
- Deleted "Every byte CODA records goes through evio" (audience knows
  evio; the three-implementation facts live on the phase-0/tree slides).
- Replaced the bar-chart proof slide with "Previous work — the JANA2
  chain on the same SRO data": both chain schemas mirrored from the July
  progress deck (baseline all-serial; final v8 with mmap source, parallel
  lazy parse, serial finder, parallel decode+write, stacked boxes = 20
  threads), with the 44x/31x result and a pointer to the backup waterfall.
- Plan-slide cards and status Next list synced to the new phase names so
  the titles alone reconstruct the outline. Deck now 15 slides.

## v6 → v7 (PHASE 0 results folded in)

PHASE 0 ran and completed (report: space-evio-lib/reports/phase0_report.md).
The deck moved from "PHASE 0 runs next" to showing what came back:

- s04 (SRO data): converter and corpus boxes turned green with measured
  numbers — 15.5 GB in 28 s (560 MB/s), 4 stripes x (uncompressed, LZ4),
  103 GB, 20 salvaged tail events; the "validated three ways" plan became
  delivered results. Orphaned "planned" legend chip removed.
- s07 (PHASE 0): retitled "PHASE 0 delivered"; the illustrative "?" matrix
  replaced with a real excerpt of the filled capability matrix, and the
  105-leaf teaser replaced by three delivered stats (96 leaves frozen,
  44 golden cases, 107 cross-check cells with zero disagreements).
- s08 (feature tree): draft -> frozen; notes the 4th spec contradiction.
- NEW s10 "14 findings — bugs found before changing a line": the five
  that matter most (F11 4 GiB reader limit, F2 float swap corruption,
  F5 C composite segfault, F10 split crash, F14 unfaithful converter),
  severity buckets, and the phase rule that none were fixed.
- s15 (status): PHASE 0 done; Next now leads with reviewing findings and
  deciding whether F11 blocks PHASE 2 large-file benchmarks.

Severity buckets were corrected mid-pass: F14 is featured as a headline
finding, so counting it "low" (its ledger line is conditional-high) would
have contradicted the slide above it. Now 5 high / 5 medium / 4 low, with
the bucket mapping recorded in the speaker notes. Deck now 16 slides.

## v7 → v8 (plan revised after PHASE 0; questions protocol reworked)

PHASE 0 finished with open questions and no place to write them: the
FIX / PARK / STOP protocol only produced a QUESTIONS.md entry when
something was blocked, and its completion row said "write NO question".
The prompts now carry a fourth response, ASK — a plain question that
freezes nothing — and blocking questions open with `BLOCKING(!)`. Every
phase ends with a question sweep. The workspace is addressed as `{space}`,
anchored once per prompt file, so a renamed folder changes one line.

Two plan changes came out of the same review, and the deck shows both
without rewriting history:

- Slide 6 keeps the plan as it was written before any run.
- NEW slide 11 "The plan after PHASE 0 — PHASE 1 also fixes, PHASE 1.5
  adds CI": five cards with PHASE 1 and PHASE 1.5 visually distinct
  (purple, heavier border) against the done-green PHASE 0 and the
  planned-amber PHASE 2/3, the fix protocol as a strip (failing test →
  predicted flips → smallest fix → exactly those flips), and the reason
  for each change. Legend: done / changed after PHASE 0 / planned as
  written.
- s12 (PHASE 1 detail) retitled "PHASE 1 — test framework, then fix the
  14 findings" with the fix bullets and the ordering note in the speaker
  notes (negative controls before the first fix).
- s10 findings: the forward-looking box now says PHASE 0's rule was
  report-never-fix and that PHASE 1 changed because of it.
- s16 status: PHASE 1.5 in the Next list; the fixes ahead of the
  benchmarks.

Deck now 17 slides.

## v8 → v9 (the second act: what the runs actually did)

Between v7 and v9 the program ran far past the plan the deck described:
PHASE 1 finished, an unplanned fix campaign was inserted on a user
directive (D19), PHASE 1.5 was skipped, PHASE 2 completed, and PHASE 3
is mid-loop with two accepted experiments. The live workspace also
moved to space-evio-lib-23; space-evio-lib is the frozen PHASE 0/1
record.

Structure decision (user's): the plan slides stay exactly as written so
the deck shows what was planned, and a second act follows showing what
happened. Slide 14's caption carries the pivot in one line: everything
before it is the plan, everything after is what the runs recorded.

Seven slides added after the planned-phase block (deck now 24):

- s15 "How the phases actually ran — plan versus outcome": a
  phase-by-phase table of planned against happened, including the two
  departures (PHASE 1.5 skipped, the campaign inserted).
- s16 "30 findings — 26 fixed, 2 resolved, 0 open": the tally, each
  finding classified by how it was discovered and by what kind of
  defect it is.
- s17 "The severe bugs — root cause and fix": 11 rows, each with root
  cause, fix and commit.
- s18 "In detail — the lock that never locked, and the 4 GiB wall":
  F24 and F11 with verified before/after code, why each stayed
  invisible, what it cost, how the fix was proven.
- s19 "In detail — physics values and whole events read back wrong":
  F18+F2 and F29, same structure. Its closing strip carries the
  methodological point: both files read back with no error, which is
  why the gate compares content digests across three libraries.
- s20 "PHASE 2 measured": ceiling-relative bars (uncompressed write at
  0.93 of the disk, full parse at 0.06 of page cache), the ceiling
  table and the parse profile.
- s21 "PHASE 3 so far": the five experiments with verdicts, what each
  rejection recorded as a ceiling, and the measurement lesson (v1's
  contaminated confirmation → paired same-session controls).

s23 status rewritten to the real state. Code fragments on s18/s19 were
taken from `git show` on the fix commits, not paraphrased.

Number discipline: reports/FINDINGS.md is the single source for finding
counts and statuses; phase reports phrase some counts differently
(e.g. "16 of 20 carried into or found during this phase") and those
phrasings are not used on slides. The pre-PHASE-2 ceiling figure on
s05 (15.5 GB/s page cache, dd) is left as the plan-act record; PHASE 2
measured 19.1 GB/s properly and s20 carries that.

Post-v9 correction (user review): two plan-act slides carried figures the
later phases superseded, and both were wrong as statements rather than
as period records.

- s05 "Library throughput today": the hot page-cache ceiling was the
  early dd probe (15.5 GB/s). PHASE 2 measured it properly at 19.1 GB/s
  over an 8 GiB probe in 4 MiB blocks; the bar, its scale and its
  sublabel now carry that, and the speaker notes record what the figure
  used to be. The cold ceiling (3.0 GB/s) survived re-measurement.
  The backup ceiling table was updated the same way and gained the
  buffered-write and memcpy probes.
- s10 "14 findings": the title read as a program total. Retitled
  "PHASE 0 findings — 14 bugs before a line of library code changed",
  with the fourth stat callout now showing 30 program-wide by PHASE 3
  and the side note pointing forward: 16 more found later, 26 of the 30
  fixed.

Plan-act references to "the 14 findings" inside s11, s12 and the planned
column of s15 are left alone — there were 14 when those slides describe
the plan, and s15's whole purpose is that contrast. Also dropped an
unverifiable autonomous-run count from the status slide.

## v9 → v10 (adversarial fact-check; PHASE 3 closed while the deck was being built)

Thirteen agents re-derived every number on the new slides from the
workspace and then tried to refute them. Findings applied:

- **PHASE 3 finished mid-build.** reports/phase3_report.md appeared
  after the second act was drafted. s21 lost its "so far" and gained
  the corrected matrix size (70 cells, not 45) and the honest split of
  v1's contaminated run (14 beyond-band regressions, 13 of them in
  paths the change cannot execute). NEW s22 "PHASE 3 delivered — where
  the library stands now": the cumulative waterfall, labelled
  cumulative and drift-annotated because differencing the first
  baseline against the final matrix is the exact comparison D24/D25
  forbid for a verdict; the final profile (LZ4 decompress 17% and off
  the critical path, allocator ~16%, memcpy ~7%); the cherry-pick list;
  and the closing ask — six questions open, three written by PHASE 3.
- **107 was the OK count, not the cell count.** PHASE 0 ran 119
  cross-check cells: 107 OK, 0 disagreements, 12 fails each mapped to a
  finding or a documented hole. s07 and s11 now read 107/119.
- **The corpus is 110 GB, not 103.** file_sizes.json: four 15.55 GB
  EVIO6 stripes (62.2 GB) plus four LZ4 twins (47.9 GB). Fixed on s04,
  s07 and s15.
- **25 fix commits cover 26 FIXED findings** — F12 and F21 share
  7bf3e5ac. The status slide said 26 commits.
- **Five severe findings owe their discovery to a sanitizer or to
  scale** (F21, F24, F26 by ASAN/UBSAN/TSAN; F28 at 15.5 GB, F30 past
  100 MB), not the four the s17 caption claimed.
- **One measurement epoch per table.** s20's ceiling table is labelled
  PHASE 2 and its memcpy row returned to that table's 12.7 GB/s; the
  working tree's 11.8 belongs to the close probe.

Rejected as unsupported by the sources, and kept off the slides:
STATUS.md's "ledger at 273 entries" and "25 FIXED" (both pre-F30), the
report's "16 commits" on ai/phase1-tests, and the claim that the
filesystem filling explains the O_DIRECT read drift.

Deck now 25 slides.

## v10 → v11 (Act II reworked: PHASE 4 folded in; night-fair numbers)

The program ran past the deck again: a user-directed PHASE 4
(maximum-capacity proof of concept) completed with all four targets
met and zero breaking API changes, F31 raised the finding count to 31,
and every headline number was re-measured on the idle machine after
the user flagged that evening benchmarks shared the host (labels
p4night-* in history.csv; every ratio confirmed, spreads 0.2—2%).

Changes (25 → 28 slides):
- s15 gains the PHASE 4 row; strip and counts move to 31/27.
- s16 retallied from FINDINGS.md (31/27; F31 in the found-by list;
  crash kind count 8).
- s17 gains the F31 row (12 severe bugs).
- s22 reworked into the seam: PHASE 3's waterfall stays, the right
  column now names the frozen-API wall and the custom-loop comparison
  that forced the PHASE 4 question.
- NEW s23 (targets + three-tier design), s24 (the six changes and
  what each screen found, F31 callout), s25 (the phase4_targets.png
  figure — the deck's first embedded plot, regenerated from the night
  numbers, linear axes per user directive).
- s27 status rewritten (six phases, 27 fixes, 7 speedups, Q17/Q18 as
  the maintainers' decisions, the three workspace folders visible on
  the slide); s28 ceiling table becomes a PHASE 2—4 range with the
  drift explained in notes.
- Act I fact-about-world exception applied once more: s10's
  program-wide callout now reads 31 by PHASE 4.

QA: no PDF converter in this container — LibreOffice 26.2.5 extracted
user-space into /data/evio-lib/tools/lo_root for the build; pages
rendered via PyMuPDF and every new/changed page inspected. Defects
caught and fixed: s28 facts block collided with the grown ceilings
table; s27 top-heavy; s24 title/row-count mismatch; two "X instead of
Y" constructions; one mixed-epoch number (8.3 s night vs the paired
screen's 9.0 s — the paired number wins).
