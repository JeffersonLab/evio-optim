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

## F22 + F27 — misaligned loads/stores in composite swap and ByteBuffer

- F22: CompositeData::swapData swapped packed items through
  reinterpret-cast typed pointers (UB off 4/2-byte alignment). All
  seven sites (three element loops, four N-from-data reads) now use
  fixed-size memcpy helpers. Commit 2accb24d.
- F27 (new): ByteBuffer's absolute read template did a typed load;
  now memcpy like its write templates. Commit b2819b99.
- Evidence: UBSAN misaligned-address reports 16 before (14 composite,
  2 ByteBuffer), 0 after; suite verdicts unchanged (the 2 raw fails
  are the pinned F12/F19 XFAILs); quick gate GREEN. No ledger flips
  predicted or observed.

## F24 — synced readers never synchronized

- Root cause: every guarded method in EvioReaderV4/V6 used
  `if (synchronized) { lock_guard lock(mtx); }` — the guard dies at
  the closing brace. A real whole-method lock would have deadlocked
  parseNextEvent -> nextEvent, so it never worked. The F4 fix also
  found the v6 ctor dropped the synced flag entirely (arg-order bug).
- Fix: recursive mutex (Java's synchronized is reentrant) held for
  the whole method at all 20 sites; setBuffer/isClosed guards added
  to match Java's synchronized set. Commit 1658b608.
- Evidence: hidden shared-synced-reader test 18/18 events, 8/8 plain
  runs; 6/6 TSAN runs zero races (was 21/18 events and 7 baselined
  signatures). No ledger flips (hidden test); quick gate GREEN.

## F25 — writer shutdown race on the disruptor alert flag

- Root cause: ProcessingSequenceBarrier::m_alerted (plain bool) in the
  FETCHED JeffersonLab/disruptor-cpp — errorAlert() stores it from the
  closing thread while RecordWriter spins reading it.
- Fix: FetchContent patch making it std::atomic<bool>, applied
  idempotently at configure; fetch pinned to commit 9170268 (was
  unpinned master). Commit e23c0968. Upstream draft updated to carry
  the one-line patch for disruptor-cpp.
- Evidence: fresh configure fetches+patches; TSAN battery zero races.
- Ruler change D20: tsan_baseline.txt regenerated to empty.

## F19 — file-backed v6 compact reading (mmap) + F28 follow-on

- F19 fix: EvioCompactReaderV6's file ctor memory-maps read-only and
  hands the record region to the buffer machinery (Java parity; the
  C++ v4 compact reader already mmaps). ByteBuffer's isMappedMem mode
  munmaps in its destructor. Commit 84f0452f; ledger flip exactly as
  pinned (F19 entry XFAIL->PASS), quick gate GREEN.
- F28 (new, found by the 15.5 GB probe): buffer-scan positions
  lenIndex/recordEndPos were uint32_t and wrapped at 4 GiB. Fixed
  (size_t) in both scan variants; commit fbc20bdc. Large-file test
  extended to compact-read its 4.4 GB artifact (ruler change, verdict
  stays PASS).
- Scale evidence: corpus file 00000 (15.5 GB) serves 86794 events;
  first/middle/last byte-length-verified against the record reader.

## F16 — word-9 lint pinned (RESOLVED)

- Q5 answer: word 9 = padded event-region bytes, the convention both
  writers and every existing file follow. Lint L39 now enforces it
  strictly (was tolerant of the Format Guide sum); verdicts unchanged,
  gate GREEN. The FG text correction is in the upstream drafts.

## F29 — split files unreadable through the indexed path (found and fixed)

- Found by the Q10 split-naming test batch: a real splitting run lost
  215/216 events on indexed read-back (2 KB split). Root cause:
  CloseAsyncFChan shared splitFile()'s recordLengths vector, which is
  cleared and refilled for the next file right after hand-off — every
  intermediate split got an empty trailer index under a file header
  advertising trailer-with-index. Java always force-scans, so only
  index-trusting readers (the C++ default) saw the loss.
- Fix: deep copy at hand-off (also removes the data race on the
  vector). Commit 1bc8f8f2; pin commit 3ee10b5/381991d3-style two-step
  (pin 9a3f3d033adaf7e4, then flip). Conservation: 216/216 at 2 KB
  and 8 KB splits.

## Campaign verdict

Every fixable finding is FIXED (25), F8/F16 RESOLVED, F6/F7 stay
off-branch heads-ups, 0 OPEN. TSAN baseline empty. Final battery:
quick+full gates GREEN, selftest 7/7 red, --tsan-mt 0 observed.
