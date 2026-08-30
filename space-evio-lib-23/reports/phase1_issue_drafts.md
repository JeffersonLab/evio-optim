# Upstream issue drafts — JeffersonLab/evio

One draft per serious finding. Each cites its minimal reproducer and,
where a fix exists, the commit on branch `ai/phase1-tests` proposed as
the patch. File as separate issues; the finding entries
(reports/phase0_findings.md, phase1_findings.md) hold full detail.

---

## 1. C++: getDoubleData returns corrupted values on EVERY byte order (F18)

`BaseStructure::getDoubleData` walks the raw bytes through a `float *`
and widens each 4-byte read to double — every double bank read through
the object API returns garbage covering only half the bank, even for a
little-endian file on a little-endian host.

Reproduce: write a DOUBLE64 bank with EventWriter, read it back with
EvioReader, compare `getDoubleData()` bit patterns to what was written.

Fix: commit 9cdd5085 (read through `double *`).

## 2. C++: getFloatData/getDoubleData corrupt byte-swapped files (F2)

`SWAP_32(dat)`/`SWAP_64(dat)` applied to a float/double VALUE casts to
an integer first — a numeric conversion, not a byte reversal. Every
float or double bank read from an opposite-endian file decodes to
garbage.

Reproduce: write floats to a BIG_ENDIAN file on a LE host, read back,
compare bit patterns (NaN payloads and denormals show it immediately).

Fix: commit 4427a8d7 (decode via integer bit patterns + memcpy).

## 3. C++: no evio6 file >= 4 GiB can be read to the end (F11)

`Reader::scanFile`'s indexed path accumulates record positions in a
local `uint32_t`; it wraps at the 4 GiB offset and the reader throws
"Bad Magic Word" / "not in evio/hipo format" mid-file. Verified:
4.138 GB reads fully, 4.298 GB fails; files proven valid by Java and
by an independent record walk.

Reproduce: write ~4.4 GB of events with EventWriter, read sequentially.

Fix: commit a28f60d0 (one line, `size_t`).

## 4. C++: EventWriter file splitting crashes the process (F10)

Two null dereferences on the no-compression-ring path kill every
splitting run under single-threaded compression: the async FileCloser
thread releases a ring item through null supply/item pointers, and the
main thread's next write clears a null buffer after `splitFile` hands
its future to the closer.

Reproduce: EventWriter split=2048, recordBytes=4096, recordEvents=10,
write 200 small events, close → SIGSEGV.

Fix: commit 6c6e2530.

## 5. C++: gzip-less builds parse compressed records as garbage (F12/F21)

cmake builds never define USE_GZIP, and all three codec-3 dispatch
sites in RecordInput compile to EMPTY branches: the record body is
never read, parsing continues over uninitialized memory (ASAN reports
a heap-buffer-overflow) and surfaces as an unrelated "arg null" error.

Reproduce: read any gzip-compressed v6 file with a cmake build; under
ASAN the overflow is immediate.

Fix: commit 7bf3e5ac (throw naming the missing codec before parsing).

## 6. C++: Util::toIntArray crashes on inputs shorter than 4 bytes (F23)

`for (uint32_t i = 0; i < dataLen-3; i+=4)` underflows for
dataLen < 4 and scribbles until SIGSEGV. Reachable from the public
API: a v6 file whose header sets the trailer-with-index bit over an
empty trailer index (which EventWriter itself produces for a
zero-event file) crashes the reader scan.

Fix: commit 98a4b844 (guard).

## 7. C++: EvioNode::extractEventNode returns a reference to a local (F26)

Both overloads return `std::shared_ptr<EvioNode> &` bound to a
function-local — stack-use-after-return on the main v6 buffer-scan
path. Plain builds survive by stack layout; under ASAN the
buffer-backed compact reader fails functionally.

Fix: commit 6b0237fc (return by value).

## 8. C++: zero-event EventWriter writes no file, silently (F17)

File creation is lazy; with zero events close() writes the trailer
into a never-opened fstream (failbit, no exception) and exits cleanly
with NO file on disk. Fix: commit c75ac97d (deferred creation in
close). The Java EventWriter has the sibling defect — an NPE instead
of silence — fixed in commit 2c4a2ace (F9).

## 9. C++: "synced" EvioReader is not synchronized on the v6 path (F24) — FIXED

Four threads sharing one EvioReader built with synced=true race
throughout Reader::getNextEvent/RecordInput::getEvent, and the result
is wrong: 21 events delivered from an 18-event file under TSAN
scheduling. Two mechanical causes, both in the port: every guarded
method in EvioReaderV4 AND EvioReaderV6 wrote
`if (synchronized) { lock_guard lock(mtx); }` — the guard unlocks at
the closing brace and protects nothing — and the v6 file constructor
passed synced into EvioReaderV6's forceScan parameter, dropping the
flag entirely. Fix: commits 1658b608 (whole-method recursive-mutex
locks, matching Java's reentrant synchronized) and 91e28490 (the
argument wiring). After the fix a shared synced reader delivers 18/18
events with zero TSAN reports.

## 10. C: in-place composite swap segfaults (F5)

`swap_composite_t`'s in-place mode (dest == NULL) advances dest by
each element's word length anyway; from the second composite array
element the header swap writes through a small bogus address. Any
multi-element composite bank from an opposite-endian file crashes
evRead. Fix: commit 0b62563c (one line).

## 11. Java: composite write crashes on single-element trailing groups (F1)

`CompositeData.dataToRawBytes` resolves the end-of-format repeat to a
999999999 sentinel whose write loops walk the item list unbounded —
formats like `n(S)` throw IndexOutOfBoundsException at construction.
Fix: commit 774a2b77 (sentinel resolves to the remaining item count).

## 12. Java: Evio6Converter drops one event and strips bank headers (F14)

Both convert() variants use 1-based exclusive loop bounds (one event
lost), and the CLI variant writes `getRawBytes()` — the data region
without the bank header — so converted files are structurally
different and short. Fix: commit d557af49.

## 13. C++: ByteBuffer wrap constructor silently takes ownership (F8 investigation)

`ByteBuffer(ptr, len, isMappedMem=false)` delete[]s the pointer at
destruction despite its "wrap" doc — an invalid free for stack or
interior pointers, and the likely cause of converter crashes
attributed to writeEvent "retaining" buffers (retention was refuted:
writeEvent copies synchronously; two tests now pin that contract).
Doc fix: commit e7a0225c. Consider renaming the flag or flipping the
default in a major release.

## 14. Both: getNumEventsRemaining off by one before the first read (F20) — FIXED

C++ and Java both compute `maxEvents - sequentialIndex` with the
sentinel -1: a fresh 18-event file reports 19 remaining. Faithful-port
defect. Fix: commit 35e61380 clamps the sentinel in both libraries,
keeping cross-library agreement.

## 15. Heads-up (branch evio-6-hallb-sro): checker -o mislabel (F6)

`evio_check_hallb_sro -o` writes EVIO6 output while its usage text
claims EVIO-4; the Evio6Converter usage text is unreachable for < 4
args (F7). Not on main — a note for the branch owner.

## 16. C++: file splitting writes an empty trailer index — indexed readers lose events (F29)

Every intermediate split file's trailer carries index length 0 while
its file header sets trailer-with-index: the async file closer stores
the same shared recordLengths vector that splitFile() clears (and the
next file refills) right after hand-off. A 216-event run split at 2 KB
reads back 1 event through the C++ indexed scan; a forced scan — and
the Java reader, which always force-scans — recovers all 216, so the
loss is silent and reader-dependent.

Reproduce: EventWriter with split=2048, write 216 small events, close;
read each split with EvioReader (default scan).

Fix: commit 1bc8f8f2 (the closer deep-copies the lengths at hand-off,
which also removes a data race on the vector).

## 17. C++: file-backed EvioCompactReader is dead on v6 files (F19)

EvioCompactReaderV6's file constructor opens through Reader's file
mode, whose getEventNode throws for every file-backed call ("index too
large or reading from file"). The Java compact reader memory-maps
files and works. Fix: commit 84f0452f — the constructor maps the file
read-only and hands the record region to the buffer machinery (v4
compact reader parity). Needs commit fbc20bdc with it: the buffer
scans kept two positions in uint32_t and wrapped at the 4 GiB offset
(F28), the buffer-path sibling of the F11 file-path wrap.

## 18. C++/Java: record/block count APIs return 0 or disagree (F3/F4)

C++ v4 sequential reads returned 0 blocks (the Java `blockCount < 0`
estimation branch was dead behind an unsigned member); v6 counts
differed by scan path — forceScanFile stored the trailer in
recordPositions, the indexed scan did not — so Java (always forced)
said 2 where C++ said 1. Fixes: commits 3926960b and 91e28490. Chosen
semantic, applied to both libraries: the count of data-bearing
blocks/records (v4 empty terminator and v6 trailer excluded). Please
review the semantic; it keeps Java's v4 answer unchanged.

## 19. C++: misaligned typed loads in composite swap and ByteBuffer (F22/F27)

CompositeData::swapData walks the packed item stream with
reinterpret-cast int64/int32/int16 pointers (packing guarantees at
best 4-byte alignment), and ByteBuffer's absolute read template
returns `*(T*)&buf[index]`. Undefined behavior; UBSAN reports 16
misaligned accesses across an ordinary test set; faults on
strict-alignment platforms. Fixes: commits 2accb24d and b2819b99
(fixed-size memcpy, which compiles to plain moves on x86).

## 20. disruptor-cpp: ProcessingSequenceBarrier's alert flag is a data race (F25)

`bool m_alerted` is stored by alert() from one thread while consumers
spin reading it in checkAlert()/isAlerted() — TSAN flags it during
EventWriter shutdown. One-line fix for JeffersonLab/disruptor-cpp:
make it `std::atomic<bool>` (the header already includes <atomic>).
Until absorbed, evio pins the fetch to commit 9170268 and applies the
patch at configure time (evio commit e23c0968,
cmake/patches/0001-disruptor-atomic-alert.patch). Consider also
pinning GIT_TAG in FindDisruptor.cmake permanently — fetching
`master` makes builds irreproducible.

## 21. Format Guide: record word 9 text disagrees with both writers (F16)

Both reference writers emit word 9 = padded event-region bytes; the
Format Guide text sums index + user header + events. Readers ignore
the field, and every existing file follows the writers. Suggest fixing
the FG text to the writer convention rather than changing writers —
files already in the wild would otherwise become non-conforming.
