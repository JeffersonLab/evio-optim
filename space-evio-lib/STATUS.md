PHASE1 DONE — report at space-evio-lib/reports/phase1_report.md

Completed 2026-08-30 on branch `ai/phase1-tests` (/work from
ai/phase0-gold-set @ 2d026ef; /work/evio tip carries 15 per-finding
fix commits — cherry-pick table in the report).

Done criteria, all met:
- run_gate.sh --quick / --full GREEN against the frozen ledger
  (284 entries), --selftest red on all 7 planted faults, --tsan-mt
  clean against tsan_baseline.txt (8 signatures, no new).
- Coverage map: 96 leaves, 0 gaps (31 test / 44 harness / 21 waived
  with finding-or-question numbers; Q10 invites waiver vetoes).
- Fix ledger reports/phase1_fixes.md: 15 FIXED/RESOLVED, 2 DEFERRED
  (Q6/Q7), 2 WON'T FIX (Q8 + branch tools), races baselined (Q9).
- net_freeze.manifest written (34 ruler files) and verified by every
  gate run; tamper detection proven both directions.
- Upstream issue drafts: reports/phase1_issue_drafts.md (Q4 answer).

Resume pointers for PHASE1.5: branch from this tip; move the ctest
tier + ledger into CI; Q10 waivers are the depth boundary.
For PHASE2: F11 fixed — large-file C++ reads benchmarkable; copy the
freeze mechanism for the perf ruler.
QUESTIONS.md: Q3, Q5-Q10 open (all plain, none blocking).
Environment: notes/ENVIRONMENT.md; sanitizer trees in
/data/evio-lib/build/{asan,tsan}; gradle wrapper builds the jar.
