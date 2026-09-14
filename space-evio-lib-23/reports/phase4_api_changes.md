# PHASE4 API change register

One-line summary: the maximum-capacity phase shipped ZERO breaking
API changes — every gain came from additions (new methods, internal
machinery, environment knobs) behind the untouched public surface;
the API-change rider procedure was never needed.

## Additions (all covered by catch_additive tests + gate_additive.yaml)

| addition | kind | introduced by |
|---|---|---|
| `Reader::getEventPtr(index, &len)` / `Reader::getNextEventPtr(&len)` | new methods: borrowed zero-copy event views | Step 0 (revived v3 patch), evio 99f2e14b |
| `RecordInput::getEventPtr(index, &len)` | new method, same contract | Step 0 |
| `RecordInput::readRecordMapped(base, size, pos)` | new method (mapped record ingest; view mode) | p4v1, 5c6791a7 |
| `Compressor::setLz4Acceleration(int)` / `getLz4Acceleration()` | new methods; default 1 emits byte-identical output | p4v5, ed5c675d |

The borrowed-view validity contract (who may hold a view, until when)
is stated in reports/phase4_architecture.md and enforced by the
[borrow] additive tests.

## Environment knobs (behavior selectors, no signatures touched)

| knob | default | effect |
|---|---|---|
| `EVIO_MMAP=0` | mapped | disable file mapping — restores the stream machinery wholesale (PHASE3 behavior) |
| `EVIO_PIPELINE_WORKERS=N` | 3 | record-pipeline worker count; 0 disables the pipeline |
| `EVIO_PIPELINE_DIRECT=0` | direct | keep cold files on the cache-shared mapped backend instead of O_DIRECT (Q17) |
| `EVIO_DECODE_AHEAD=0` | on | disable the v5 decode-ahead prefetcher (Q14's requested knob) |
| `EVIO_LZ4_ACCELERATION=N` | 1 | seed the LZ4 acceleration at startup (benchmark convenience; the setter is the API) |

## Behavior notes that are NOT contract changes

- Default read behavior for files changed internally (mapping +
  pipeline instead of plain stream reads); every public call returns
  identical bytes — enforced by the pinned canon/flavor digests,
  --accept, and the 294-entry gate at every accepted commit.
- Never-amendable items (canon digests, flavor digests, --accept,
  writer output bytes) were never amended.

## Fix shipped alongside (not an API change)

- F31: `RecordInput` copy constructor dereferenced a null `header`
  (crash on any copy); copy-assignment onto a moved-from object had
  the same fault. Fixed with a regression test.
