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
