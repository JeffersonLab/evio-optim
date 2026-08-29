> Draft produced by an automated survey (2026-08-29) of the repo, specs and tools.
> Verify any load-bearing claim against the cited source before relying on it.
> Paths written as /home/romanov/dev/evio-optim/... correspond to /work/... in the container.

# EVIO C++ Library Digest

Repo: `/home/romanov/dev/evio-optim/evio` (branch `main`, HEAD `2c18236f`). Library source: `src/libsrc++` (99 files, ~50k LOC incl. bundled pugixml). All paths below relative to repo root.

**Version: 6.2.0** (`CMakeLists.txt:5`, `project(evio VERSION 6.2.0)`), C++20 (`CMakeLists.txt:7`). The C++ library is a Java port (class docs credit "original java version"); design is Java-idiomatic throughout (ByteBuffer clone, shared_ptr everywhere, getters/setters).

## 1. Public API entry points

### Reading

| Class | Role | Versions |
|---|---|---|
| `EvioReader` | User-facing facade; sniffs version via `Util::findEvioVersion`, delegates to a `shared_ptr<IEvioReader>` — `EvioReaderV4` for v1-4, `EvioReaderV6` for v6 (`EvioReader.cpp:68-75`). DOM-style: `parseEvent()` returns full `EvioEvent` tree; SAX-style via `IEvioListener`/`EventParser`. | 1-4, 6 |
| `EvioReaderV4` | Direct block-oriented file/buffer reading of v4 (and old v1-3 via `BlockHeaderV2`). Own I/O + parse logic (~1460 lines). | 1-4 |
| `EvioReaderV6` | Thin wrapper: delegates all record I/O to `Reader`, parses bytes into `EvioEvent` trees via shared `EvioReader::getEvent` static + `EventParser`. Optional `synced` mutex mode (`EvioReaderV6.h:69`). | 6 |
| `EvioCompactReader` | Facade like `EvioReader` but returns lightweight `EvioNode` views into the backing buffer instead of deserialized trees (no data copy for payload access). Delegates to `EvioCompactReaderV4`/`V6`. Buffer-oriented; v6 side rejects files/compressed data for node access (`Reader.cpp:685-687`). | 1-4, 6 |
| `Reader` | The hipo-style record reader (`Reader.h:41` "reads files stored in the HIPO format"; `@since 6.0`). Scans file/buffer for records (`scanFile`, `scanBuffer`), builds `FileEventIndex` + `RecordPosition` list + (buffers only) `EvioNode` list; random (`getEvent(index)`) and sequential (`getNextEvent`) access; transparently uncompresses whole records/buffers on scan (`Reader.cpp:78-80`). Format-agnostic: also serves non-evio payloads. | v6 records only |

### Writing

| Class | Format | Compression | Split | Dict | First event | Append |
|---|---|---|---|---|---|---|
| `EventWriter` | v6 only (`EventWriter.h:68-69` "does NOT write versions 1-4") | LZ4/LZ4_BEST/GZIP via compressor threads + `RecordSupply` ring (`EventWriter.h:417,449`) | yes (base name, run#, stream#, auto-numbering) | yes | yes | yes (files; `EventWriter.h:484`) |
| `EventWriterV4` | v4 blocks, written directly into own buffer (`EventWriterV4.cpp:1617-1622`) | no | yes | yes | yes | yes (`EventWriterV4.h:310`) |
| `Writer` | v6/HIPO, single-threaded | yes (`Writer.h:101`), + optional trailer index | no | yes (`Writer.h:83`) | yes (`Writer.h:87`) | no |
| `WriterMT` | v6/HIPO, N compressor threads + 1 writer thread over Disruptor ring (`WriterMT.h:50-59`) | yes | no | yes | yes | no |

`EventWriter` is the CODA production writer (async file channel + `std::future` double-buffering, `EventWriter.h:571-578`); `Writer`/`WriterMT` are the lower-level hipo-style writers used when you already have serialized event bytes.

### Record/block level

- `RecordOutput` — builds one v6 record: accumulates events into `recordEvents` buffer + index into `recordIndex`, then `build()` assembles header+index+payload into `recordBinary`, compressing if requested (`RecordOutput.cpp:830-900`). Limits: `MAX_EVENT_COUNT` 1M, default 8MB data / 9MB record buffers (`RecordOutput.h:115-135`).
- `RecordInput` — mirror image: reads record, uncompresses whole payload into `dataBuffer`, serves per-event pointers/copies via the index.
- `RecordHeader` — 56-byte, 14-word v6 record header; magic `0xc0da0100`; bit-info flags for dictionary/last-record/first-event (`RecordHeader.h:196-236`).
- `FileHeader` — v6 file header + optional index array + user header (which itself holds dictionary/first-event record).
- `BlockHeaderV4` — 8-word v4 block header, dictionary/last-block/first-event masks (`BlockHeaderV4.h:110-122`); `BlockHeaderV2` for v1-3. Both implement `IBlockHeader`, the abstraction `EvioReader` exposes for either generation.

### Structures (DOM layer)

- `BaseStructure` (`BaseStructure.h:359`) — tree node: `enable_shared_from_this`, `weak_ptr` parent, `vector<shared_ptr<BaseStructure>>` children (`BaseStructure.h:426-429`), plus `rawBytes` **and** one lazily-filled typed vector per data type (`BaseStructure.h:561-585`). Subclasses: `EvioBank`, `EvioSegment`, `EvioTagSegment`, `EvioEvent` (top-level bank).
- `EventBuilder` — imperative tree assembly (addChild/setXData) for `EventWriter::writeEvent(EvioBank)`.
- `CompactEventBuilder` — writes bank/segment/tagseg structure directly into a `ByteBuffer` (open/close/addData), no tree, minimal copying.
- `CompositeData` — Hall-B composite type (tag 0xf): format-string-driven pack/swap of mixed payloads (`CompositeData.h:56-64`); biggest single class after pugixml.
- `EvioNode` — offset/length view into a buffer (compact reading); `shared_ptr` graph of children + `allNodes` list (`EvioNode.h:95-137`).
- `EvioXMLDictionary` — tag/num↔name mapping parsed with bundled pugixml (`EvioXMLDictionary.h:32,108`).

### Infrastructure

- `ByteBuffer` — Java ByteBuffer clone over `shared_ptr<uint8_t>` heap array (`ByteBuffer.h:77`); pos/lim/capacity, slices via `arrayOffset`, endian-aware scalar put/get with `isHostEndian` branch + `SWAP_32` (`ByteBuffer.cpp:1569-1576`), `expand()` reallocates+memcpys.
- `ByteOrder` — endian value type; `nativeOrder()`, swap templates, `EvioSwap.h` for full-event swapping.
- `Compressor` — singleton; LZ4 and LZ4_BEST (lz4 lib), GZIP only under `#ifdef USE_GZIP` (`Compressor.h:65-69,102`) — **no CMake option defines USE_GZIP, so default builds are LZ4-only**.
- `RecordSupply` / `RecordRingItem` / `RecordCompressor` — Disruptor-based ring of reusable records connecting producer → N compression threads → 1 writer thread (`RecordSupply.h:113-156`); used by `EventWriter` and `WriterMT`.
- `EventParser` — recursive byte→`BaseStructure`-tree parser + listener notification; `synchronized` mode takes a `recursive_mutex` (`EventParser.cpp:136`).

## 2. Shared v4/v6 code paths (optimization blast radius)

Changing these affects **both** generations:

- **Structure/DOM layer**: `BaseStructure` + subclasses, `BaseStructureHeader`, `EventParser`, `EventHeaderParser` — `EvioReaderV4` includes and uses `EventParser` (`EvioReaderV4.h:29`) exactly as `EvioReaderV6` does; every `parseEvent()` in either version lands here.
- **`BaseStructure::write` serialization** — used by `RecordOutput::addEvent(EvioBank&)` (`RecordOutput.cpp` addEvent: `event.write(recordEvents->array()+rePos, ...)`) *and* by `EventWriterV4` when writing banks.
- **`ByteBuffer` / `ByteOrder` / `Util.h`** — under literally everything, both versions, read and write.
- **`EvioNode`** — shared by `EvioCompactReaderV4`, `EvioCompactReaderV6`, and `Reader::scanBuffer` (`Reader.cpp:1102`).
- **Facades**: `EvioReader`, `EvioCompactReader`, `IEvioReader`, `IBlockHeader` — interface changes ripple to `EvioReaderV4`.
- **`CompositeData`, `EvioSwap`, `EvioXMLDictionary`** — version-independent.

v6-only (safe zone): `Reader`, `Writer`, `WriterMT`, `RecordOutput`, `RecordInput`, `RecordHeader`, `FileHeader`, `RecordSupply`/`RecordRingItem`/`RecordCompressor`, `FileEventIndex`. v4-only: `EvioReaderV4`, `EvioCompactReaderV4`, `EventWriterV4`, `BlockHeaderV2/V4`. (`EventWriterV4.h:46-49` includes Record* headers but declares no members of those types — vestigial includes; it writes block headers word-by-word itself, `EventWriterV4.cpp:1617-1622`.)

## 3. Performance-relevant observations (skim-level)

**Read-path copy cascade (v6, `parseEvent`)** — each event's bytes are copied ~4+ times:
1. `RecordInput::getEvent` heap-allocates a `shared_ptr<uint8_t>` and memcpys the event out of the record's `dataBuffer` (`RecordInput.cpp:207`).
2. `EvioReaderV6::getEventArray` does `vec.resize(len, 0)` (zero-fills) then memcpys again into the vector (`EvioReaderV6.cpp:243-246`).
3. `EvioReader::getEvent` copies into the event's `rawBytes` via `setRawBytes(src+8, dataBytes)` (`EvioReader.cpp:229`).
4. `EventParser::parseStruct` copies each child's payload into a fresh zero-filled `std::vector` per node, recursively — so nested data is re-copied once per tree level (`EventParser.cpp:66-70, 88-91`).
Plus per-node `make_shared` for header + structure at every level, and typed-data accessors (`getFloatData`) copy/convert `rawBytes` yet again into typed vectors (`BaseStructure.h:561-585`).

**Write-path double copy** — `RecordOutput::addEvent` serializes/copies into `recordEvents` (`RecordOutput.cpp:504-505` byte-buffer variant; bank variant `event.write()` into the same buffer), then `build()` copies index+events wholesale into `recordBinary` (uncompressed case: `RecordOutput.cpp:864-874`) or into `recordData` then compresses into `recordBinary` (`RecordOutput.cpp:854-855, 896-900`). Every byte transits at least two intermediate buffers before the file.

**shared_ptr-heavy graphs** — `BaseStructure` and `EvioNode` trees are all `shared_ptr` + `enable_shared_from_this` (`BaseStructure.h:359,426-429`; `EvioNode.h:46,95-137`); atomic refcount traffic on every child access; `ByteBuffer` itself carries a `shared_ptr<uint8_t>` (`ByteBuffer.h:77`).

**Virtual dispatch on hot paths** — `IEvioReader` declares ~32 virtuals (`IEvioReader.h`); every `EvioReader` call is facade → virtual → V4/V6 impl → (V6) `Reader`. Per-event cost, though minor next to the copies.

**Synchronization** — `EvioReaderV6` takes a `lock_guard` in every public method when `synced` (default false; `EvioReaderV6.cpp:75-349`); `EventParser` uses a `recursive_mutex` in synchronized mode (`EventParser.cpp:136`). Writer side uses Disruptor spin-backoff waits (`RecordSupply.h:33`), fine by design.

**Scalar buffer ops** — `ByteBuffer::putInt`/read are per-scalar `memcpy` + limit-check + swap branch (`ByteBuffer.h:234-253`, `ByteBuffer.cpp:1569-1576`); header assembly and index writes go through these one word at a time.

**Whole-record uncompression up front** — `Reader::setBuffer`/`scanBuffer` uncompresses the entire buffer before any event access (`Reader.cpp:78-80, 206-210`); fine for streaming, costly for selective access on compressed input.

## 4. Build system & CI

- CMake ≥3.22; targets: `eviocc` (C++ shared lib), `evio` (C shared lib), one executable per file in `src/utils/cpp`, plus per-file test/example executables under `-DMAKE_EXAMPLES=1` (`CMakeLists.txt:133-135, 176-192`). Doxygen targets `docCC`/`docC`.
- Options: `C_ONLY`, `MAKE_EXAMPLES`, `USE_FILESYSTEMLIB` (C++ `<filesystem>` vs Boost), `DISRUPTOR_FETCH` (auto-download Disruptor-cpp) (`CMakeLists.txt:21-24`). Deps: Boost (system/thread/chrono/filesystem), LZ4, Disruptor-cpp.
- Install: to `$CODA_INSTALL/<arch>` or `$CODA/<arch>` or `<srcdir>/<OS>-<cpu>` default; exports `evio::` CMake package (`CMakeLists.txt:42-64, 289-306`).
- Tests: single `add_test` registration — `EvioWriteAndReadBack_builder 10 etc/test_files` (`CMakeLists.txt:311`) — placed *outside* the `MAKE_EXAMPLES` guard, so ctest lists it even when the binary wasn't built; CI works because it configures `-DMAKE_EXAMPLES=1`.
- CI: `.github/workflows/c_tests.yml` (PRs to main: apt deps, cmake, build, ctest); `java_tests.yml` (Java side); `doc_generation-6.0.yml` (doxygen/javadoc to gh-pages on push to main).

## 5. Existing test coverage (src/test/cpp)

Three programs, all V6-uncompressed-single-file only, sharing `EvioTestHelper.h` (32MB record/buffer, no compression, no split, no append, XML dictionary configured, V4/HIPO writer calls commented out):

- `EvioWriteAndReadBack_simple.cpp` (42 lines): writes N flat float banks via `EvioBank::getInstance` + `EventWriter`. Write-only; no read-back.
- `EvioWriteAndReadBack_builder.cpp` (169 lines): writes N events via `EventBuilder`, then reads back with `EvioReader`: event count, dictionary presence, `parseEvent` of first 10 events, child traversal, float data printout. **The only test registered with ctest.**
- `EvioWriteAndReadBack_compact.cpp` (71 lines): builds an event with `CompactEventBuilder` but never writes that buffer — actually writes an unrelated flat `EvioBank` (`EvioWriteAndReadBack_compact.cpp:48-59`). CompactEventBuilder output is exercised for construction only.

None of the three contain assertions — success is exit code 0; correctness of read-back values is printed, not checked. Zero coverage of: v4 read/write, compression (any codec), append mode, file splitting, first events, `EvioCompactReader`, `Reader`/`Writer`/`WriterMT` direct use, `CompositeData`, byte-swapped data. Any optimization touching those paths currently has no regression net in CI.