# PHASE1 report — the correctness net and the PHASE0 fixes

One-line summary: the gate exists and is proven (two-way ledger over
284 entries, seven negative controls red, freeze manifest enforced;
final battery: --quick, --full and --tsan-mt GREEN, --selftest 7/7
red),
and 16 of the 20 findings carried into or found during this phase are
FIXED — including five crashes, two silent data corruptions and the
4 GiB reader wall — each fix test-first with predicted-and-observed
ledger flips.

## The net (items 1, 2, 4, 5, 7)

- **Ledger**: gate_expected.yaml (284 entries) + gate_additive.yaml
  (empty, PASS-only, PHASE3's append target). Verdicts PASS/XFAIL/SKIP;
  XFAIL and SKIP pin a finding number AND a normalized failure
  signature; the comparison is an exact two-way diff — missing ids,
  new ids, verdict transitions, signature drift and XPASS all fail.
- **Catch2 suite** (src/test/catch/, Catch2 v3.7.1 pinned by SHA256):
  45 cases / ~1570 assertions across round trips per leaf type (bit-
  exact, NaN payloads included), dictionary/first-event/append/split,
  metadata, reader equivalence, malformed-input error paths (every
  malformed call forked into a child — the child's exit status is the
  signature), compression, the writeEvent buffer contract, dictionary
  semantics, MT smoke. Fixed RNG seed; signatures proven stable across
  consecutive runs.
- **Harness** (scripts/cross_check.py, OmegaConf config): read-full
  (C++↔Java FULL profile, 40 golden files + 8 corpus files), read-buffer
  (CONTENT over the 4 dumps), read-shared (C referee: 37 cells incl.
  2 c-vs-java on HIPO and 5 verified-loud-reject SKIPs), manifest-digest
  (all 52 manifest rows — the tamper check two agreeing readers cannot
  provide), write-equiv (WriterMT 1/2/4 threads against the golden
  anchor with three readers), roundtrip (read→rewrite→read, 40 cells).
- **Framing lint** (scripts/lint_framing.py): spec-derived container
  walk keyed to feature-tree leaves; v4 + v6; tolerant readings
  recorded for word 9 (F16/Q5) and the record-count wobble (F3/F4/Q8).
- **Gate command**: scripts/run_gate.sh
  - `--quick` ≈ 2 min: build, quick-manifest check, ctest, golden
    harness tier, lint, two-way compare. OMITS: the 16 corpus cells
    (tier: full in the ledger) and the full sha256 manifest pass.
  - `--full` ≈ 35 min: everything, corpus tier included.
  - `--selftest`: seven planted faults (payload flip, tag change, pad
    corruption, coherent event drop — lint-clean, so the digest alone
    catches it — dictionary edit, cleared last-record framing bit,
    one-line library sabotage in a scratch build) — each must turn a
    named check red.
  - `--tsan-mt`: TSAN build over the [mt] set; fails on race signatures
    NOT in tsan_baseline.txt (TSAN reports scheduling-dependent
    subsets, so the contract is "no new signatures").
  - Every mode first verifies net_freeze.manifest (34 ruler files by
    sha256) and the data manifests (size sidecar on quick, full sha256
    on full).
  - Usage policy (mirrored for PHASE3): --quick gates iteration inside
    an experiment; --full must be green before an experiment is
    recorded ACCEPTED and committed — a --full failure there means
    REJECTED and revert.

## Coverage vs the feature tree

96 leaves: 31 test-covered, 44 harness-covered, 21 waived, 0 gaps
(reports/phase1_coverage.md). Waiver reasons: 8 depth deferrals (Q10 —
user veto invited), 7 no-API-reaches-it capability holes, 6
spec-only/era-closed. No silent skips.

## The fixes (item 6) — cherry-pick order for maintainers

Each commit on evio branch ai/phase1-tests stands alone: test first,
flips predicted, full-gate verified, one finding per commit. Risk notes
in reports/phase1_fixes.md; upstream texts in phase1_issue_drafts.md.

| finding | verdict | commit | one line |
|---|---|---|---|
| F11 4 GiB reader wall | FIXED | a28f60d0 | scanFile position widened to size_t |
| F18 doubles corrupt on every byte order | FIXED | 9cdd5085 | double* instead of float* |
| F2 swapped float/double corruption | FIXED | 4427a8d7 | bit-pattern decode |
| F10 splitting segfault | FIXED | 6c6e2530 | two null derefs on the no-ring path |
| F13 v1-3 hasFirstEvent crash | FIXED | b7d982dd | missing return |
| F8 writeEvent "retention" | RESOLVED | e7a0225c | refuted; contract pinned, wrap-ownership documented |
| F12+F21 gzip-less builds parse garbage | FIXED | 7bf3e5ac | throw before parsing |
| F23 toIntArray underflow crash | FIXED | 98a4b844 | dataLen<4 guard |
| F17 zero-event writes no file | FIXED | c75ac97d | deferred creation in close() |
| F5 C composite swap segfault | FIXED | 0b62563c | stop advancing NULL dest |
| F15 main() exported by libevio | FIXED | 1251458e | eviocopy out of the lib glob |
| F1 Java composite n(S) crash | FIXED | 774a2b77 | bound the end-of-format sentinel |
| F9 Java zero-event NPE | FIXED | 2c4a2ace | deferred creation in close() |
| F14 Evio6Converter unfaithful | FIXED | d557af49 | loop bounds + full-event serialization |
| F26 extractEventNode dangling reference | FIXED | 6b0237fc | return by value |
| F19 file-backed compact reader dead | DEFERRED | — | needs an mmap design choice (Q6) |
| F20 remaining-count off-by-one | DEFERRED | — | Java has the identical defect (Q7) |
| F3/F4 count-API semantics | WON'T FIX | — | upstream semantic decision (Q8) |
| F6/F7 branch-tool blemishes | WON'T FIX | — | not on this branch; heads-up drafted |
| F24 synced reader races (functional) | OPEN | — | baselined; locking design upstream (Q9) |
| F25 writer shutdown race | OPEN | — | baselined (Q9) |
| F16 word-9 spec wobble | OPEN | — | tolerant lint; Q5 |
| F22 composite swap misalignment UB | OPEN | — | x86-benign; PHASE3 touches that path |

Java-ruler changes (F1/F9/F14) were verified non-regressive: pristine
rebuild canon-identical, golden Java cases regenerate byte-identically
(23/23), full quick gate green with the rebuilt jar.

## New findings this phase

F15–F26 in reports/phase1_findings.md — the standouts: F18 (same-order
double corruption, missed by every prior consumer because the canon
tools decode raw bytes), F21 (gzip read = heap overflow, upgrading
F12), F24 (synced reader delivers wrong event counts under
contention), F26 (stack-use-after-return on the main buffer-scan path).

## MT + sanitizers (item 3)

- MT smoke: WriterMT 1/2/4 threads and EventWriter 2/4 threads content-
  identical to single-threaded output; concurrent separate readers
  clean. The shared-synced-reader case is hidden from the deterministic
  ledger (its outcome is scheduling; F24) and runs under --tsan-mt.
- TSAN baseline: 8 deduplicated signatures (tsan_baseline.txt, union of
  6 runs), in net_freeze.manifest. PHASE3's MT track reruns --tsan-mt
  and may add NO signatures.
- ASAN+UBSAN full suite: zero AddressSanitizer errors after F26;
  UBSAN residuals recorded (F22 misaligned composite swaps, zero-length
  VLAs on the zero-record trailer path — benign, noted).

## What later phases may rely on

- PHASE1.5: the ctest tier + gate_expected.yaml move into CI as-is;
  Q10's waiver list is the declared depth boundary.
- PHASE2: the C++ large-file read path works (F11) — benchmark it;
  corpus digests re-verified by --full; the perf ruler copies this
  phase's freeze mechanism.
- PHASE3: run `--selftest` at Step 0 to re-prove the ruler, `--quick`
  per iteration, `--full` per accepted experiment, `--tsan-mt` for the
  MT track; additive tests go in src/test/catch_additive/ +
  gate_additive.yaml + a net_freeze.manifest append, one commit.

## Where things live

Ledger: space-evio-lib/gate_expected.yaml (+ gate_additive.yaml).
Gate: space-evio-lib/scripts/run_gate.sh. Freeze:
space-evio-lib/net_freeze.manifest (scripts/net_freeze.py).
Findings: reports/phase0_findings.md (statuses updated),
phase1_findings.md. Fixes: reports/phase1_fixes.md. Coverage:
reports/phase1_coverage.md. Upstream drafts:
reports/phase1_issue_drafts.md. TSAN baseline: tsan_baseline.txt.
