# Campaign 23 fix ledger — the post-PHASE1 bug campaign

User-directed campaign (D19): fix every remaining open finding under
the PHASE1 test-first protocol. Each entry records the predicted
ledger flips BEFORE the fix and the observed result after. Fix commits
live on evio branch `ai/phase1-tests`, one finding per commit.

## F20 — getNumEventsRemaining off by one before the first read

- Root cause: `eventIndex.getMaxEvents() - sequentialIndex` with the
  sentinel `sequentialIndex = -1` (set until the first sequential
  read). C++ Reader.cpp:404 is a faithful port of Java Reader.java:751;
  both return maxEvents + 1 for a fresh reader.
- Fix: clamp the sentinel to 0 in the subtraction, both libraries.
- Predicted flips: exactly one —
  `ctest/getNumEventsRemaining matches the event count` XFAIL→PASS.
  No other entry changes (no harness cell calls this API).
- Java evidence: no gate cell reaches the Java method; a one-off JVM
  check against the rebuilt jar is recorded below.
- Observed: exactly the predicted flip; quick gate GREEN (268/268),
  Java golden cases byte-identical 23/23 with the rebuilt jar, JVM
  check on golden basic_le: remaining 18 before the first read (was
  19), 17 after one read. Fix commit 35e61380, jar rebuild e8be4004.
