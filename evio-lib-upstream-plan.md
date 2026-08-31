# evio upstream transition plan — slow, serial, human-gated

A plan for moving this program's work into JeffersonLab/evio one
reviewed step at a time. Written for discussion with the maintainers;
nothing here is a run prompt yet. Facts (sizes, times, counts) are
measured in this workspace and cited.

## Principles

1. **One PR in flight at a time.** The next rung starts only after the
   previous one is merged (or explicitly declined). A declined rung is
   recorded and the ladder re-planned — never pushed.
2. **Trust ladder.** Early PRs are small, self-evidently correct, and
   dramatic in effect (a one-line fix whose test reads back wrong
   physics). Machinery with policy content (threads, O_DIRECT, mmap)
   comes last and default-off.
3. **Every PR is self-verifying.** It carries the test that fails
   before it and passes after it; CI shows the flip. No PR asks the
   reviewer to trust this workspace.
4. **Data stays out of git.** Everything binary is generated in CI and
   verified against digests committed as text. The one exception class
   (real SRO data) never leaves the lab.
5. **Issues before code.** Each fix PR references a filed issue the
   maintainers have seen; the 21 drafts (+F31) exist in
   `space-evio-lib-23/reports/phase1_issue_drafts.md`.

## Repo layout

### New repo: `evio-gold-set`

What it holds (all text + code, no binary data committed):

| content | source in the workspace | size |
|---|---|---|
| generators: `golden_gen.cpp`, `GoldenGen.java`, `gen_v13.py` | evio `src/utils/cpp`, scripts | ~3 files |
| canonical digest spec | `CANON_FORMAT.md` (frozen since PHASE 0) | 1 file |
| canon tools: `evio_canon_c.c`, `evio_canon_cpp`, Java canon | scripts/, src/utils | ~4 files |
| cross-library harness | `cross_check.py`, `cross_check.yaml` | 2 files |
| golden manifest: per-case sha256 + content/full digests, leaf list | `golden_manifest/manifest.yaml` (489 lines) | ~30 KB |
| technical note: the feature-tree method | `notes/feature_tree.md` reworked into a standalone note: how the three format documents became 105 leaves / 96 frozen, how leaves map to golden cases, the spec contradictions found | 1 note |
| SRO corpus manifest (digests only, no data) | `golden_manifest/corpus.yaml` | ~5 KB |

Size answer: the **generated** golden set is 77 MB (44 cases + v13
legacy + validation outputs) and regenerates deterministically —
`golden_gen <dir>` plus the Java and python generators, each case
pinned by sha256 AND by reader-level content digest, so a generation
on a different platform is caught either way. 77 MB regenerable means
the repo itself stays ~1 MB of text. Optionally attach a generated
tarball to each gold-set release for humans who want the files
without building — a convenience artifact, never the reference
(GitHub release assets take it easily; git-LFS is not needed and not
worth its friction).

What deliberately stays lab-side: the 103 GB converted SRO corpus and
its LZ4 twins. Its manifest (sizes, event counts, digests) is public
in the gold-set repo, so anyone with lab access can verify the same
bytes; the data itself is experiment data and too big for any hosted
CI anyway.

### Main repo (JeffersonLab/evio): the PR ladder

The fork already runs GitHub Actions on PRs (`c_tests.yml`: cmake +
ctest; `java_tests.yml`: JUnit). The catch suite registers through
ctest, so the scaffold rides the existing workflow — no CI
bootstrap PR is needed.

Rungs, in order (each its own PR, each gated):

1. **Test scaffold.** Catch2 (FetchContent, sha-pinned) + the test
   files that PASS against today's code — round-trip core, dictionary
   semantics, metadata readers. No library change, no behavior claim,
   ~zero risk. Tests that today's code FAILS are excluded here: each
   arrives later inside its fix PR, so every red-to-green flip is
   visible in one diff. Size: the CMake wiring + roughly half of the
   45 test cases.
2. **First fixes, the trust builders.** One issue-cluster per PR,
   test first, smallest possible diff:
   - F24 — the "synced" reader that never locked (a guard destroyed
     at the brace; the fix is a held recursive mutex). Tiny diff,
     damning test.
   - F11 + F28 — the 4 GiB family (uint32 position accumulators).
     Type widening; the test generates a 4.4 GB file in CI (runners
     have ~14 GB free; generation is minutes).
   - F2 + F18 — swapped-file float/double corruption (bit-pattern
     swap; read through the right type). The test round-trips NaN
     payloads over both byte orders.
3. **The remaining 14-findings issues**, severity order, still one
   cluster per PR: F5 (C composite swap segfault), F10 (split
   crash), F14 (converter), then the later findings (F26, F29, F30,
   F21, F31...). ~10 PRs total, each 50—300 lines of non-test diff.
4. **Gold-set CI job** (the multi-repo step — see below). From here
   every evio PR is checked against the frozen external ruler.
5. **Cross-library job.** The canon comparison (C vs C++ vs Java
   content digests over the generated golden set) as a required
   check. This is the strongest guarantee in the program — silent
   wrong data cannot pass three independent implementations agreeing
   on digests.
6. **Performance, additive tier**: v1 single-copy parse
   (byte-identical, +12—14%), the p4v3 scan fix (17.9x, pure win),
   p4v4 make_shared, the LZ4 acceleration knob (default bytes
   unchanged), borrowed-view accessors + their tests. One PR each.
7. **Performance, policy tier — last and default-off**: decode-ahead
   (v5), the mapped envelope and record pipeline (p4v1/p4v2), behind
   their knobs, with the measurement report attached. These change
   how IO behaves by default on nobody's machine but ours until the
   maintainers choose (our Q14/Q17/Q18 become their decisions).

Answer on PR size: cap the non-test diff near **300 lines**; most fix
rungs are far under. The scaffold PR is bigger but is 95% test code,
which reviews differently (a reviewer samples it, CI enforces it).
Where our history mixes concerns (the campaign commits), rebuild the
change as a fresh commit on a clean branch rather than cherry-picking
noisy history — the workspace ledgers, not the git log, are the
provenance.

## Multi-repo CI design

Loose coupling, pin-based — no cross-repo triggering to start:

```
evio PR ──► c_tests.yml (existing: build + ctest, now incl. catch suite)
        ──► java_tests.yml (existing)
        ──► gold-set job (new):
              checkout evio-gold-set @ PINNED TAG   (actions/checkout
                  with repository:/ref:)
              build evio @ PR head
              generate golden set with the PR's binaries
              verify per-case sha256 + content digests vs manifest
              run cross_check: C / C++ / Java canon agreement
```

- **The pin is the frozen ruler.** The evio workflow names an exact
  gold-set tag; changing that tag is itself a PR a human reviews —
  the same "changing a ruler is a question, never a decision" rule
  the program ran under, now enforced by review.
- **Writer-digest subtlety** (learned in PHASE 0/1): sha256 of
  written files is only stable while the writer is byte-stable. A PR
  that legitimately changes emitted bytes (none so far; writer bytes
  were never amendable) would need a manifest bump in gold-set FIRST,
  with the justification — the two-repo split makes that visible by
  construction.
- **gold-set repo's own CI**: generate with the latest evio release,
  verify the manifest against itself, run the cross-library check.
  Plus a scheduled (weekly) job against evio@main as an early-warning
  canary — informational, not blocking either repo.
- **Big-file tier**: the 4.4 GB test stays in evio's ctest behind a
  label (`ctest -L large`), run in the PR workflow but skippable by
  label if runner minutes become a concern.
- **SRO corpus tier**: a `workflow_dispatch`-only job targeting a
  self-hosted lab runner mounting the corpus; publishes a digest
  report. Nightly at most. Nothing in the public path depends on it.
- Runner budgets, measured against this workspace: evio build ~4 min
  on 2 cores (22-core local build is ~1 min), catch suite <2 min,
  golden generation + digest verification ~2 min, cross-check
  minutes. A full PR round trip stays under ~20 minutes on free
  GitHub runners; the large-file label adds ~10.

## What the maintainers gate, explicitly

Each rung is a conversation: issue → their ack → PR → their review →
merge. The three decisions that are genuinely theirs (our open
questions travel with the relevant rung):

- decode-ahead default (Q14) — arrives with rung 7, default off.
- LZ4 acceleration default (Q15) — arrives with its knob PR, default 1.
- cold-read backend default (Q17) and packaging (Q18) — the rung-7
  conversation itself.

## Open questions before the first PR

1. **Where does evio-gold-set live** — JeffersonLab org (needs their
   blessing up front) or our namespace first, transferred later?
   Recommendation: start under our namespace, propose the transfer
   once the evio side depends on it.
2. **License**: the evio repo carries no SPDX-recognized license text
   in the API metadata; the gold-set repo needs an explicit one and
   should match whatever evio's actual terms are — check with the
   maintainers.
3. **Issue cadence**: file all ~22 issues at once (gives the full
   picture, risks overwhelming) or 2—3 ahead of the ladder
   (recommended — the ladder order is the reading order).
4. **Java parity**: several findings have Java-side twins or Java
   test value; do Java fixes ride the same ladder or a parallel one
   the Java maintainer gates? (The JUnit workflow exists, so the
   mechanics are ready either way.)
5. **Who is the second reviewer** on our side before a PR goes out —
   the deck's review protocol suggests everything outbound gets one
   internal pass first.

## Sources

Sizes and counts: golden set 77 MB generated / manifest 489 lines
(space-evio-lib/golden_manifest), SRO corpus 103 GB (du, lab disk),
45+7 catch cases and 294 gate entries (space-evio-lib-23 ledgers),
fix inventory reports/FINDINGS.md (31 findings, 27 fixed), perf
evidence reports/phase4_report.md, issue drafts
reports/phase1_issue_drafts.md, existing CI .github/workflows in the
evio fork.
