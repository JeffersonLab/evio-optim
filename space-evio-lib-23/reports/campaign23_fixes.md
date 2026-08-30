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

## F3 — v4 sequential getBlockCount returns 0

- Root cause: the C++ port declared blockCount uint32_t (Java: int,
  sentinel -1) and reset it to 0 — the `blockCount < 0` estimation
  branch for sequential reads was dead code, so every sequential v4
  file read reported 0 blocks.
- Fix: int32_t with the -1 sentinel, faithful to Java; the estimation
  branch (fileBytes/firstBlockSize) now runs; the event-position table
  clears the sentinel before counting. Commit 3926960b.
- Predicted flips: exactly one — `ctest/v4 getBlockCount reports the
  physical block count` XFAIL→PASS. Observed: exactly that; quick gate
  GREEN. golden v4_le: C++ now 1 (was 0), Java 1 — agreement restored.

## F4 — v6 record counts disagree across scan paths and libraries

- Root causes: (a) forceScanFile stored the trailer in recordPositions
  while the indexed scan stored data records only, so the same file
  reported 1 or 2 records by path — and Java always force-scans, so
  the libraries disagreed; (b) C++ EvioReader's v6 file constructor
  passed synced into the forceScan parameter, dropping the
  thread-safety request and tying scan mode to it.
- Fix: both forceScanFile implementations skip a zero-entry
  last-record header (the trailer); the ctor wires synced correctly
  and keeps the indexed scan. Semantic pinned by the Q8 answer:
  data-bearing records/blocks only. Commit 91e28490, jar c7766428.
- Test-first: new pin `ctest/record count agrees across scan paths`
  committed XFAIL (381991d3, signature 54f1593d919616f1), flipped by
  the fix. Observed: exactly that flip; gate GREEN (269 entries);
  Java golden regeneration 23/23; probes: basic_le 1/1 (was C++ 1,
  Java 2), manyrec_le 9/9, v4_le 1/1.
