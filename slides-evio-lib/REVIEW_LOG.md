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
