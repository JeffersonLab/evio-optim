# Findings index — F1–F27

One line per finding, status first. Full entries with reproducers:
F1–F14 in reports/phase0_findings.md, F15–F26 in
reports/phase1_findings.md. Verdict detail and risk notes:
reports/phase1_fixes.md. Fix commits live on evio branch
`ai/phase1-tests`.

Status legend:
- **FIXED** — fix committed, test flipped XFAIL→PASS, full gate verified.
- **RESOLVED** — no code defect after investigation; contract pinned by tests.
- **WON'T FIX** — recorded reason; needs an upstream decision or lives off-branch.
- **OPEN** — recorded, unfixed; the ledger pins today's behavior.
- **BLOCKING(...)** — soft-blocks the named future work until its question is answered.

| status | # | finding | lib | fix commit / question |
|---|---|---|---|---|
| FIXED | F1 | composite write crashes on single-element parenthesized formats (`n(S)`) | Java | 774a2b77 |
| FIXED | F2 | getFloatData/getDoubleData corrupt byte-swapped values (value-converting swap) | C++ | 4427a8d7 |
| FIXED | F3 | getBlockCount returns 0 on v4 reads (sequential path) | C++ | 3926960b |
| FIXED | F4 | record/block counts disagree across libraries and with the file | all | 91e28490 |
| FIXED | F5 | in-place composite swap segfaults on multi-element arrays | C | 0b62563c |
| WON'T FIX | F6 | `evio_check_hallb_sro -o` writes EVIO6, claims EVIO-4 | branch tool | heads-up in issue drafts |
| WON'T FIX | F7 | Evio6Converter usage text unreachable | branch tool | heads-up in issue drafts |
| RESOLVED | F8 | writeEvent buffer "retention" — refuted; real trap is ByteBuffer wrap-ctor ownership, now documented | C++ | e7a0225c |
| FIXED | F9 | EventWriter.close() NPE on zero-event files | Java | 2c4a2ace |
| FIXED | F10 | file splitting segfaults (two null derefs on the no-ring path) | C++ | 6c6e2530 |
| FIXED | F11 | v6 reader fails past the 4 GiB file offset | C++ | a28f60d0 |
| FIXED | F12 | gzip-less builds fail gzip files with an unrelated error — now a naming throw before parsing | C++ | 7bf3e5ac |
| FIXED | F13 | hasFirstEvent/getFirstEvent segfault on v1-3 files (missing return) | C++ | b7d982dd |
| FIXED | F14 | Evio6Converter drops one event and strips bank headers | Java | d557af49 |
| FIXED | F15 | libevio.so exports main() (eviocopy.c in the library glob) | C | 1251458e |
| OPEN | F16 | writers set record word 9 to the event region only; spec text says more | spec | Q5 (lint stays tolerant) |
| FIXED | F17 | zero-event EventWriter writes NO file, exits cleanly | C++ | c75ac97d |
| FIXED | F18 | getDoubleData decodes double banks as float arrays — corrupt on EVERY byte order | C++ | 9cdd5085 |
| OPEN, BLOCKING(PHASE3 compact-path work) | F19 | file-backed EvioCompactReader::getEvent always throws | C++ | Q6 (mmap design choice) |
| FIXED | F20 | getNumEventsRemaining off by one before the first read — fixed in both libraries | both | 35e61380 |
| FIXED | F21 | unsupported-codec read overreads the heap (ASAN; extends F12) | C++ | 7bf3e5ac (with F12) |
| FIXED | F22 | composite swap does misaligned 64/32-bit loads (UB; x86-benign) | C++ | 2accb24d |
| FIXED | F27 | ByteBuffer absolute read template does misaligned typed loads (UB) | C++ | b2819b99 |
| FIXED | F23 | Util::toIntArray underflows for inputs < 4 bytes (reader crash on empty trailer index) | C++ | 98a4b844 |
| OPEN, BLOCKING(PHASE3 MT track) | F24 | "synced" EvioReader not synchronized on v6 — wrong event counts under contention | C++ | Q9 (races baselined in tsan_baseline.txt) |
| OPEN, BLOCKING(PHASE3 MT track) | F25 | writer shutdown race in RecordSupply::errorAlert | C++ | Q9 |
| FIXED | F26 | extractEventNode returns a reference to a local (stack-use-after-return on the buffer-scan path) | C++ | 6b0237fc |

Counts: 15 FIXED, 1 RESOLVED, 4 WON'T FIX, 6 OPEN (3 of them
soft-blocking PHASE3 tracks via open questions Q6/Q9 — plain
questions, nothing frozen).
