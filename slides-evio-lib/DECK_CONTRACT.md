# The deck contract — how to put new results into evio_lib_plan

Read this before changing `build_slides.py`. It records what the deck is
for, the narrative it carries, what every slide is supposed to say, and
the rules that keep the numbers on it true. An autonomous run that
follows this file can fold a finished phase into the deck without
reading the whole conversation that built it.

Rebuild: `uv run --with python-pptx python build_slides.py` (add
`--no-pdf` to skip the PDF).

## What the deck is

A ~30-minute talk for colleagues in streaming readout and DAQ — people
who know evio, who may maintain the library or depend on it, and who
will check any number that surprises them. It is not a status report to
management and not a tutorial. Its job: show what optimizing a
production library actually took, hand the maintainers a reviewed list
of bugs and patches, and be honest about what is still unknown.

Assume the audience will ask "how do you know that?" about every claim.
Every number on a slide must be traceable to a file in the workspace.

## The narrative — two acts, and the seam between them

**Act I (slides 1—12) is the plan as it was written, and it is frozen.**
It shows the state of knowledge at the time each slide was authored:
four phases, 14 findings, a page-cache ceiling from an early probe.
Later phases proved some of it wrong. That is the point — the deck earns
its credibility by showing the plan and the outcome side by side instead
of retconning the plan.

Rules for Act I:

- Do not update Act I with later results. Do not change its phase
  descriptions to past tense.
- One exception: a figure stated as a **fact about
  the world** rather than as a period record gets corrected, with the
  old value moved into the speaker notes. That is why slide 5 now
  carries the re-measured 19.1 GB/s page-cache ceiling and slide 10 is
  scoped to "PHASE 0 findings" rather than reading as a program total.
- Counts that are correct *for the moment the slide describes* stay.
  Slides 11, 12 and the planned column of slide 15 say "the 14
  findings" because there were 14 then.

**Act II (slides 15 onward) is what the runs recorded.** New results go
here. 

## Slide inventory

Function names in `build_slides.py` carry their position (`sNN_name`)
and the `SLIDES` list at the bottom is the render order. Position and
name must agree — renumber when inserting.

### Act I — the plan (frozen)

| # | function | intent | source |
|---|---|---|---|
| 1 | `s01_title` | title, speaker, date | — |
| 2 | `s02_jana` | the previous JANA2 chain on the same data: both topologies and the 44x/31x result — establishes that the method works | prior project's phase2 report |
| 3 | `s03_problem` | why a production library is a different job: full surface, three implementations, frozen API | `notes/library-survey.md` |
| 4 | `s04_data` | the SRO files are a v4 container with evio6 content, so they get converted; the converter and corpus are delivered | `notes/sro-format-and-converter.md`, `golden_manifest/corpus.yaml`, `file_sizes.json` |
| 5 | `s05_today` | what the library does today against the hardware ceilings, and what to expect — preempts the "another 44x?" question | `MEASUREMENTS.md`, `perf/ceilings.md` |
| 6 | `s06_plan` | the four phases as originally written | the phase prompts |
| 7 | `s07_phase0` | PHASE 0's deliverables with real numbers and a capability-matrix excerpt | `reports/phase0_report.md`, `phase0_matrix.md` |
| 8 | `s08_tree_method` | how the specs became a 105-leaf checklist, and the spec contradictions that reading found | `notes/feature_tree.md` |
| 9 | `s09_tree_use` | what one leaf buys: leaf → golden case → test → matrix cell | same |
| 10 | `s10_findings` | PHASE 0's 14 findings, and the phase rule that forbade fixing them | `reports/phase0_findings.md` |
| 11 | `s11_replan` | the plan changed after PHASE 0: PHASE 1 also fixes, PHASE 1.5 adds CI | `evio-lib-phase1.md`, `evio-lib-phase1.5.md` |

### Act II — what the runs recorded (reworked for PHASE 4, v11)

| # | function | intent | source |
|---|---|---|---|
| 12—14 | `s12_phase1`..`s14_phase3` | the planned phases as written (Act I, frozen) | the phase prompts |
| 15 | `s15_reality` | phase-by-phase plan versus outcome, now six rows incl. the campaign and PHASE 4; the seam caption | phase reports, DECISIONS.md |
| 16 | `s16_tally` | 31 findings — 27 fixed, 2 resolved, 0 open; how found / what kind | `reports/FINDINGS.md` (the single source for counts) |
| 17 | `s17_severe` | 12 severe bugs, root cause + fix + commit (F31 added) | FINDINGS.md, campaign23_fixes.md, git show |
| 18—19 | `s18/s19_detail` | four bugs in before/after code | git show on the fix commits |
| 20 | `s20_phase2` | PHASE 2: ceilings and ceiling-relative bars | phase2_report.md, perf/ceilings.md |
| 21 | `s21_phase3` | PHASE 3: five experiments, verdicts, the measurement lesson | phase3_report.md, PHASE3_EXPERIMENTS.md |
| 22 | `s22_phase3_result` | PHASE 3 delivered + the frozen-API wall — the slide that motivates PHASE 4 | phase3_report.md; the custom-loop numbers from /work/space |
| 23 | `s23_phase4_plan` | PHASE 4 targets (T1—T4) and the three-tier design | evio-lib-phase4.md, phase4_architecture.md |
| 24 | `s24_phase4_run` | the six changes and what each screen found; F31 | PHASE4_EXPERIMENTS.md, phase4_api_changes.md |
| 25 | `s25_phase4_results` | the target figure (embedded plot) + the confirmation strip | plots/phase4_targets.png, quiet-night rerun p4night-* |
| 26 | `s26_guardrails` | the protocol (unchanged) | — |
| 27 | `s27_status` | final status, the maintainers' decisions (Q17/Q18), the three workspace folders | phase4_report.md, QUESTIONS.md |
| 28 | `s28_backup` | backup numbers; ceiling ranges span PHASE 2—4 epochs | perf/ceilings.md epochs |

Rules for Act II: FINDINGS.md is the single source for finding counts;
throughput numbers on the PHASE 4 slides are the quiet-night fair
re-run (history.csv labels p4night-*), because the evening runs shared
the machine; s21/s22 keep PHASE 3-era counts (289 entries, Q11—Q16)
as period records. The embedded figure is built by
space-evio-lib-23/scripts/report_figures.py — regenerate it before the
deck when numbers move, never edit numbers in two places.
