CAMPAIGN23 ACTIVE — bug-fix campaign, then PHASE2, then PHASE3, in this space

This space (/work/space-evio-lib-23) is a carried-forward copy of
/work/space-evio-lib, which stays as the frozen PHASE0/PHASE1 record.
User directive 2026-08-30: fix ALL remaining open findings the
recommended way (strategic, production-library horizon; behavior fixes
yes, gratuitous API breaks no), answer open questions with the same
delegation, then run PHASE2 and PHASE3 here. PHASE1.5 is skipped.

Plan of record:
1. Setup: space copy, prompt {space} updates, net_freeze.manifest
   regenerated for the new paths (D18), gate proven green unchanged.
2. Bug campaign on evio branch ai/phase1-tests (PHASE1 protocol:
   test-first, XFAIL pin, predicted flips, one finding per commit):
   F20 (both libs), F22, F3/F4, F24, F25, F19, F16 lint pin,
   TSAN baseline regeneration after the race fixes.
3. Questions Q3, Q5-Q10 answered under the user delegation (recorded
   in QUESTIONS.md with rationale).
4. PHASE2 per /work/evio-lib-phase2.md (branch ai/phase2-benchmarks
   from the post-campaign PHASE1 tip).
5. Adjust /work/evio-lib-phase3.md to PHASE2 reality, run PHASE3.

Progress: setup in progress.
