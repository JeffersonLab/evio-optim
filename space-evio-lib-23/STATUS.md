PHASE2 ACTIVE — Step 0 in progress (campaign DONE: all findings closed)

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
