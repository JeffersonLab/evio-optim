PHASE4 RUNNING — maximum-capacity proof of concept (/work/evio-lib-phase4.md)

Branch ai/phase4-maxcap in both repos, from the PHASE3 tips:
evio 1365363c (v5 decode-ahead), /work b5db050 (phase4 prompt).
Step 0 DONE (evio 99f2e14b, /work commits through a1ce88d).
p4v1 view-envelope ACCEPTED (evio 5c6791a7): mmap + borrowed views +
POPULATE_READ; hot quick views ~2x; costs found and then recovered by
p4v2. p4v2 record-pipeline screened: cold full reads 1453->4240 MB/s
(2.9x), lz4 cold 2.5x, hot recovered; F31 (RecordInput copy ctor null
header crash) found+fixed. T1/T2/T3 demonstrated on same-night
denominators; T4 open. p4v2 ACCEPTED (evio a09c2a77): tsan-mt 0/empty
(pipeline [mt] smoke added to the ruler), full GREEN 293, accept
green. Next: T4 cells, then p4v3/p4v4 (scan_select), p4v5.
Q11-Q16 processed per prompt preconditions (notes inline in
QUESTIONS.md); all still open for the user.

--- previous phase record below ---

PHASE3 DONE — report at space-evio-lib-23/reports/phase3_report.md

This space (/work/space-evio-lib-23) carries forward from
/work/space-evio-lib (the frozen PHASE0/PHASE1 record). User directive
2026-08-30 (D19): fix every open finding, answer open questions
strategically, then PHASE2 + PHASE3 here. PHASE1.5 skipped.

Campaign result (details: reports/campaign23_fixes.md, index:
reports/FINDINGS.md): 25 FIXED, 2 RESOLVED, 2 WON'T FIX (off-branch),
0 OPEN. Fixed this campaign: F3 F4 F19 F20 F22 F24 F25 + new F27
(ByteBuffer misaligned reads) F28 (buffer-scan 4 GiB wrap) F29 (split
files unreadable — silent event loss). F16 RESOLVED via pinned lint
L39. TSAN baseline now EMPTY (D20). Ledger at 273 entries. Questions
Q3, Q5-Q10 answered (delegated) in QUESTIONS.md.

evio branch ai/phase1-tests tip: 1bc8f8f2 (fix commits 35e61380,
3926960b, 91e28490, 2accb24d, b2819b99, 1658b608, e23c0968, 84f0452f,
fbc20bdc, 1bc8f8f2 + jar rebuilds + pins). Upstream drafts:
reports/phase1_issue_drafts.md (21 drafts).

Next: PHASE2 per /work/evio-lib-phase2.md — branch
ai/phase2-benchmarks from the campaign tip in both repos; Step 0 =
build pin + ceilings + profiler check + variance protocol. Then adjust
/work/evio-lib-phase3.md to PHASE2 reality and run PHASE3.

PHASE2 progress (branch ai/phase2-benchmarks in both repos; /work from
54b8997, evio from 1bc8f8f2):
- Final campaign battery: --full GREEN (289 entries), --selftest 7/7
  red, --tsan-mt 0 observed on empty baseline.
- Step 0: build pinned (RelWithDebInfo, see ENVIRONMENT.md), ceilings
  measured (perf/ceilings.md: buffered write 3.7 GB/s, cold read
  3.0 GB/s, hot 19 GB/s), perf unavailable -> Q11 + callgrind
  fallback, variance protocol in perf/noise_bands.md (bands TBD from
  baselines).
- Benches built and smoke-tested (5 benches + gen_small + make_prefix).
- Workload generation running (make_workloads.py).
Next: freeze workloads + FREEZE.manifest, baseline matrix, noise
bands, orientation profile (callgrind quick set), phase2_report.md.

PHASE2 done criteria, all met: build pinned; ceilings recorded
(buffered-write probe included); profiling status recorded (Q11
parked for the container, callgrind fallback proven); workloads +
manifest frozen with per-flavor digests; benches + harness built,
--accept proven (caught and fixed a bench defect on first run);
FREEZE.manifest enforced; baseline matrix in history.csv with
per-class noise bands (perf/noise_bands.md); D22 iteration loop
measured at ~3 min. F30 found by the baselines and fixed (D23).
Next: adjust /work/evio-lib-phase3.md to PHASE2 reality, run PHASE3.

PHASE3 Step 0 (2026-08-30, branch ai/phase3-optimize both repos, /work
from 8101a4e, evio from the PHASE2 tip): selftest 7/7 red; same-session
baseline adoption per the Step 0 exception (PHASE2 matrix + ceilings +
--full are minutes old at this sha); cross-check series p3step0 within
band on all 13 cells vs loopcheck (max 3.6%). Profile + backlog:
notes/PHASE3_PROFILE.md, notes/PHASE3_EXPERIMENTS.md. Iteration = D22
loop (~3 min).

v1_parse-no-zero-fill ACCEPTED (evio 9282d828): parse payloads copied
once instead of three times per tree level. Paired full targets
+13.8%/+11.8% (band 6%); quick +9..+12%; accept + full gate green.
Measurement rules D24 adopted (paired controls; contemporaneous write
bands). Note: the evio commit message carries one stray CJK character
(typo, cosmetic — history is not rewritten). Next: v2_parse-alloc-churn.

v5_decode-ahead ACCEPTED: parse lz4 full +39% hot / +81% cold, raw
uncompressed full hot +47%; -9% pooled on one fast-consumer quick
cell (in band). v2/v3/v4 REJECTED with recorded ceilings (constants,
copy elimination, WILLNEED). TSAN empty-baseline clean throughout.

PHASE3 closed 2026-08-30: v1 + v5 ACCEPTED (compressed SRO parse +51%
hot / +81% cold, hot full raw +84%; every verdict paired per D24/D25),
v2/v3/v4 REJECTED with recorded ceilings, final matrix + re-measured
ceilings + final profile recorded, ASK sweep Q14-Q16 written. Program
state: campaign F1-F30 all closed, PHASE2 instrument frozen, PHASE3
loop complete. Remaining for the user: answer Q11-Q16, file the
upstream drafts, cherry-pick per the phase3 report's upstreaming list.
