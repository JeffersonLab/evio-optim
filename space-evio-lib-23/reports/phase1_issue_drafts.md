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

## 9. C++: "synced" EvioReader is not synchronized on the v6 path (F24) — UNFIXED

Four threads sharing one EvioReader built with synced=true race
throughout Reader::getNextEvent/RecordInput::getEvent, and the result
is wrong: 21 events delivered from an 18-event file under TSAN
scheduling. The v6 delegate appears to skip the mutex the v4 path
takes. Race signatures in space-evio-lib/tsan_baseline.txt. No fix
proposed — the locking design needs an upstream decision.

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

## 14. Both: getNumEventsRemaining off by one before the first read (F20) — UNFIXED

C++ and Java both compute `maxEvents - sequentialIndex` with the
sentinel -1: a fresh 18-event file reports 19 remaining. Faithful-port
defect; fixing either side alone breaks cross-library agreement.

## 15. Heads-up (branch evio-6-hallb-sro): checker -o mislabel (F6)

`evio_check_hallb_sro -o` writes EVIO6 output while its usage text
claims EVIO-4; the Evio6Converter usage text is unreachable for < 4
args (F7). Not on main — a note for the branch owner.
