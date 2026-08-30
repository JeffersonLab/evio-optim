> Draft produced by an automated survey (2026-08-29) of the sro data, Jon Zarling's branch and the greenfield parser.
> Verify any load-bearing claim against the cited source before relying on it.
> Paths written as /home/romanov/dev/evio-optim/... correspond to /work/... in the container.


# Hall-B SRO data quirks & Jon Zarling's tooling — digest

Evidence tiers: **[probe]** = verified against `/data/sro_boyarinov_data_2026/sro_000791.evio.0000*` with read-only python; **[src]** = verified from source; **[inferred]** = interpretation. Branch files are cited as `evio@evio-6-hallb-sro:<path>:<line>`; library and jana4ml4fpga files are working-tree paths.

## 0. Corrections/refinements to the known context [probe]

- "~2MB blocks, 11 events/block" confirmed: file 00000 has 7892 complete blocks, sizes 1,854,164–2,045,412 bytes, evcount=11 for 7872 blocks and **10 for 20 blocks**. The "**2MB events**" phrasing in circulation is wrong: blocks are ~2MB, **events are 163,324–196,224 bytes** (measured over 11,000 events).
- Block header verified word-for-word: `{len, block#=1.., hdr_len=8, evcount, 0, version, 0, 0xc0da0100}`, little-endian, and the version word is **exactly 0x00000004 — no bitinfo bits at all**: no dictionary flag, and the EVIO4 **last-block bit is never set on any block, including the final one**.
- "Each file ends with one truncated tail block" holds for **00000–00002 only**; **00003 ends clean** (7894 complete blocks, 0 leftover bytes). Tails: 00000 block#7893 declares 1,967,400 bytes with 531,760 present; 00001: 1,939,708/1,960,136; 00002: 1,511,572/1,973,160.
- The AIS degenerate value is **not file-wide 0x001d0022**. Within every event all 24 words are identical, but the value varies per event: observed 0x00070021, 0x002c0021, 0x001d0022, 0x00370022 = `(rocid<<16)|status` for rocids 7, 44, 29, 55. So the aggregator bug is: instead of 24 distinct per-stream entries it replicates **one** stream's entry into all 24 slots [probe]; 24 = 12 rocids × 2 streams per crate, since each rocid appears exactly twice per event with disjoint payload-port maps (odd ports vs even ports) [probe + inferred].
- Round-robin striping confirmed: first frame numbers of the four files are 0,1,2,3; within a file frame delta is always 4 and timestamp delta 262,144 ticks (=4×65,536). Frame 0 with timestamp 0 exists and is real data — Jon first suppressed it (`evio` commit 71f5a918 "Add zero suppression to sro checker") then reverted (ab6d7557 "Frame 0 is fine, remove check").

## 1. The seg42/AIS issue — degenerate content, NOT a length bug

**What it is.** Each event (bank tag 0xFF60, dt=0x10, num=0) starts with a SIB bank (tag 0xFF31, dt=0x20 bank-of-segments, len always 30) containing two segments: a TSS (tag **0x32**, dt uint32, len 3 = `{frame#, ts_lo, ts_hi}`) and the Aggregation Info Segment (header always `0x42010018`: tag 0x42, dt uint32, **declared len 24, actual data 24 words**) [probe]. All length fields are self-consistent — SIB len 30 = TSS (1+3) + AIS (1+24) — so strict EVIO parsing succeeds everywhere. The defect is purely semantic: the 24 entries, which should identify the 24 aggregated ROC streams, are one entry copy-pasted 24 times (see §0). **Verdict: degenerate content; no parser is broken by it.**

**What the tools check/measure.** `evio@evio-6-hallb-sro:src/utils/java/evio_check_seg42_len.java` walks `EvioReader.parseNextEvent()`, requires child(0) to be a bank-of-segments (:19-25), requires its second child to be a SEGMENT with tag 0x42 (:47-56), then records `header.getDataLength()`, counting `len >= 4` as an "anomaly" (:58-63). On this data `len` is always 24, so *every* event trips the threshold — the C++ twin renamed the counter to `manyCrateTSCount` (`evio_check_hallb_sro.cpp:457-462`), i.e. "many crate timestamps present", which is simply true for a 12-crate aggregated file. `benchmark_seg42_len.sh` doesn't test correctness at all: it times the C++ (`libeviocc`) vs Java (`jevio-6.2.0-all.jar`, :8) versions of that identical scan and prints seconds + MB/s (:28-41) — a C++-vs-Java evio read-throughput benchmark using the seg42 walk as workload. **Note: the script is stale on the branch tip** — `CPP_SRC` (:6) points at `src/utils/cpp/evio_check_seg42_len.cpp`, which commit 27b3b73a renamed to `evio_check_hallb_sro.cpp`; the CMake glob (`CMakeLists.txt:110,156`) therefore no longer produces the `evio_check_seg42_len` target, and the fallback direct-compile (:48-63, with hardcoded `/home/jzarling` paths) fails too.

## 2. Other deviations from pure EVIO4/EVIO6, and stock-library tolerance

The files are EVIO4 containers carrying EVIO6/CODA-streaming *semantics* (tags 0xFF60 built-streaming event, 0xFF31 SIB, 0xFF30 stream-info, 0x31/0x32 TSS, 0x41 payload map, 0x42 AIS). `EvioReader` dispatches purely on the version word (`evio/src/libsrc++/EvioReader.cpp:68-76`), so the library reads them as plain v4; the "spirit is EVIO6" is invisible to it.

| Deviation | Evidence | Stock C++ `EvioReader` (v4 path) |
|---|---|---|
| Last-block bit never set (bitinfo = 0 on every block) | [probe] | **Tolerated** [src]: sequential v4 read stops via remaining-bytes checks, `lastBlock` (from `EvioReaderV4.cpp:797`) just never fires; EOF returned at `processNextBlock` (:732-734) |
| Truncated tail block (declared len > bytes remaining) | [probe], 3 of 4 files | **Tolerated silently** [src]: `EvioReaderV4.cpp:748-751` returns `END_OF_FILE` when the body doesn't fit — the whole partial block is dropped **without any error**, including the ~2 complete ~180KB events its 531KB (file 00000) still contains. `parseNextEvent()` just returns null |
| Payload (leaf) banks declare dt=0x00 (UNKNOWN32) — all 90,200 sampled | [probe] | Tolerated: parsed as opaque leaf, raw bytes accessible (this is what all Jon's decoders rely on via `getRawBytes()`) |
| Empty payload banks: len=1 (header-only), **num=1** while data banks have num=0; ~2.5% (2,253/90,200 in 50 blocks) | [probe] | Tolerated: legal zero-data bank. Note: the greenfield parser's comment "zero-length **duplicate** payload banks" (`SroData.h:77`) is **not borne out** — in 50 blocks every empty bank was the *first* occurrence of its tag inside its ROC bank (ports 14/16 etc. that were mapped but hitless); num=1 is their only marker |
| Same rocid appears as **two** top-level ROC banks per event (two VTP streams, odd/even payload ports) | [probe] | Tolerated structurally; purely a consumer-semantics issue (naive "one bank per crate" assumptions break) |
| Degenerate AIS (§1); TSS tag differs by level (0x32 in SIB vs 0x31 in stream-info) | [probe] | Tolerated; content-level only |
| Event num=0 everywhere, block evcount 10 or 11 | [probe] | Tolerated (v4 sequential read doesn't trust evcount for parsing) |
| Streams with empty payload map ("fake frames", counted by parser `SroFrameSetParser.cc:138-140`) | 0 occurrences in first 200 blocks [probe] | Tolerated (an empty segment is legal) |

Java jevio tolerance was **not verified** — presumed similar for the v4 path, but only the C++ library was read.

The greenfield parser handles each explicitly: truncated tail counted and skipped per-file, reading continues with the next file (`SroBlockReader.h:67-76`, `.cc:121-129` fread, `.cc:152-159` mmap); byte-swapped magic is an explicit *error*, not a supported case (`.cc:80-89`); AIS ignored by design (`SroFrameSetParser.h:9`, `.cc:216-217`); empty payloads / fake frames / unknown modules / bad lengths all become `ParseStats` counters instead of aborts (`SroData.h:75-85`, contrast with dac's `exit()` per `SroFrameSetParser.h:10`); the block-header `event_count` is cross-checked against parsed frame sets (`.cc:259-261`); every bank walk funnels through one bounds check (`.cc:26-40`).

## 3. How Jon's programs read the files

All of them — `evio_check_hallb_sro.cpp:423`, `evio_hallb_sro_dmp.cpp:1035`, both cluster_stats (`evio_hallb_sro_optimizedcluster_stats.cpp:1836`, `evio_hallb_sro_simplecluster_stats.cpp:877`), and the converter — use the stock high-level API: `evio::EvioReader(path)` + `parseNextEvent()` (full object-tree per event), then hand-navigate with `getChildAt()/getHeader()/getRawBytes()`. **It works** on these files with no format workarounds needed; the quirks are absorbed by defensive code:

- Per-event try/catch turning anything unexpected into a `malformed` counter rather than an abort (checker :435-472, dmp, cluster_stats).
- `readFrameInfo` accepts both INT32 and UINT32 typed data (`evio_hallb_sro_dmp.cpp:630-650`), and falls back from the top-level event-info to its first child segment (:815-836) — covering both a spec-shaped layout and the actual SIB-of-segments layout.
- `printAggregationInfo` decodes AIS entries as either USHORT16 (VTP payload-map style) or UINT32 (`rocid<<16|status`, the actual SIB AIS) (:676-724).
- Raw FADC decoding treats payload banks as opaque words, skipping any word with bit 31 set (:749-753) — consistent with dt=0 banks.

Performance-relevant behaviors, not worked around: `evio_hallb_sro_dmp.cpp:1040` calls `reader.getEventCount()`, which for a sequential v4 file is a **full-file pre-scan** (`EvioReaderV4.cpp:1394-1406` — `nextEvent()` over everything, then rewind), i.e. 15.5 GB read before event 1 prints. And `evio_check_hallb_sro` re-instantiates `EvioReader` per pass: main scan + coverage (:214-251) + duplicate details (:270-318) + cross-file timestamps (:320-348) + occurrence details (:368-416) — up to **5 full re-reads** of every input file.

**Bug found [src]:** the checker's `-o` option claims EVIO-4 output (usage :89, "Writing EVIO-4 output" :519, commit 4ff8e4a1 "Add evio-4 output file") but `createWriter` (:127-154) constructs `EventWriter`, which "does NOT write versions 1-4 data, only version 6!" (`EventWriter.h:68`). The v4 writer is a different class, `EventWriterV4` (`EventWriterV4.h:126`) — which Jon's own converter uses correctly. So `-o` actually emits an EVIO6 file mislabeled as v4.

## 4. `evio_convert_format.cpp` — state and what "finishing" needs

**Current state (confirmed):** single in/out file; `EvioReader` + version-vs-requested check (:85-91); dictionary XML copied if present (:93-99 — these files have none: dictionary bit unset [probe]); `EventWriter` (v6) or `EventWriterV4` chosen by target (:104-145); `parseNextEvent()` → `writeEvent()` loop (:147-156); uncompressed only; `ENDIAN_LOCAL`; record caps 1MB / 1000 events, 1MB buffer (:79-81); v6 path passes compressionThreads=0, ringSize=0 (:123-124); no firstEvent; `overWriteOK=true`; any exception aborts with a generic message (:168-170).

**Correctness gaps for a production 15.5GB pure-EVIO6 mirror:**
1. **Truncated tail is silently swallowed** — `EvioReaderV4.cpp:748-751` returns clean EOF, so conversion "succeeds" while dropping the partial block *and* the complete events inside it (~2 events × ~180KB in file 00000's 531KB tail). Needs: detect (Σ block lengths vs file size), report loudly, optionally salvage the complete leading events from the partial block (a trivial block-walk, as `SroBlockReader` proves).
2. **No verification** — `writeEvent` re-serializes a parsed tree; nothing checks the output. Needs a verify mode: re-read output, compare event count and per-event bytes/CRC against input.
3. **Endianness** — `ENDIAN_LOCAL` writes host order instead of propagating `reader.getByteOrder()`; correct on LE hosts with these LE files only by coincidence.
4. **Event order** — preserved trivially per file, but the run is striped over 4 files (frame ≡ file# mod 4 [probe]); production needs multi-file handling with either per-stripe outputs or a documented merge-by-frame-number, plus awareness that file 00003 is complete while 00000-02 are truncated.
5. **Memory/CPU footprint** — the loop builds a full shared_ptr `BaseStructure` tree per ~180KB event and re-serializes it; this is exactly the slow path (the seg42 benchmark exists because of it). Since payload banks are dt=0 opaque and event bytes are format-identical between a v4 block body and a v6 record payload, a production converter should stream-copy event byte ranges (raw block walk or `EvioCompactReader`) with no tree at all, and must never call `getEventCount()` (full extra 15.5GB pass). Memory is otherwise bounded (~2MB block / 1MB writer buffer) — footprint is a CPU/allocator problem, not RAM.
6. **Record sizing** — 1MB/1000-event caps yield ~5 events/record vs the source's 11/~2MB; should be configurable (and arguably match source blocking for comparability); v6 adds record header (14 words) + index array overhead per record.
7. **Metadata** — firstEvent never carried (none in these files, but a mirror tool should support it); run metadata/dictionary passthrough should be deliberate, not best-effort.

**Usability gaps:** multi-file/glob input and output naming (incl. optional use of `EventWriter`'s split machinery); progress + MB/s reporting (a 15.5GB tree-building pass runs many minutes silently); `--limit N` smoke-test mode; overwrite guard (currently clobbers silently); error context (which block/event failed) and meaningful exit codes; the `<in_fmt>` argument is redundant with auto-detection (already only used to cross-check).

## 5. `sro_stream_tools` (jana4ml4fpga/src/executables/sro_stream_tools) — relevant, on both sides

- **`sro_send`** is a third independent reader of exactly these files: its own fread walker of the 8-word block header (`sro_send.cc:200-217`), validating magic/hdr_len, extracting events from each block body and streaming them as VTP-style TCP records; it skips truncated tail blocks "like the offline reader does" (:217, summary :271-272).
- **`sro_recv`** is the only in-house **writer** of this exact format: packs received payloads into EVIO4-style blocks `{len, block#, 8, event_count, 0, version, 0, magic}` with a 2048 kB target block size "like the DAQ" (`sro_recv.cc:308-355`, `--block-kb` :243), explicitly so the output "the evio-optim / `evio6_file` chain reads directly" (README). Like the DAQ, it writes no last-block bit; a kill mid-write reproduces the truncated-tail signature.
- `sro_stream_common.h:81-93` documents the on-disk block header as the contract shared with `SroBlockReader`, noting version=4 "matches the observed sro_000791 files"; the record header carries `evio_version=0x204` from CODA senders, ignored by receivers (:76). Constraint: strict C++11 for RHEL gcc-4.8 (README). Net: the whole in-house toolchain treats the container as EVIO4 blocks and the "EVIO6" character of the data as purely the tag/semantic layer — consistent with everything above.