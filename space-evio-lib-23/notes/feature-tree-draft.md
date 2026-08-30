> Draft produced by an automated survey (2026-08-29) of the repo, specs and tools.
> Verify any load-bearing claim against the cited source before relying on it.
> Paths written as /home/romanov/dev/evio-optim/... correspond to /work/... in the container.

# EVIO Format Digest — extracted from the evio repository spec documents

Sources:
- **UG** = `/home/romanov/dev/evio-optim/evio/doc/users_guide/evio_Users_Guide.pdf` (EVIO 6.0 User's Guide, 15-Apr-2025, 101 pp.; doc page = PDF page)
- **FG** = `/home/romanov/dev/evio-optim/evio/doc/format_guide/evio_Formats.pdf` (CODA Online Data Formats, Mar 26 2025, 43 slides; cites are slide numbers)

---

## 1. EVIO6 FILE FORMAT

### 1.1 File layout (UG p. 74; FG 16)

```
File Header (14 words, always uncompressed, appears once)
Index Array        (optional, uncompressed)
User Header + Pad1 (optional, uncompressed, padded to 4-byte boundary)
Data Record 1 … Data Record N
[last record may be a Trailer]
```

- The **file-level index array** holds, per record, a pair of 4-byte ints: record length in **bytes** followed by that record's **event count** — "same format as file trailer index" (UG p. 74; FG 16 footnote). *Source discrepancy:* UG p. 75 item 5 says only "all record lengths in order," and FG 17's gloss "record count = index array length in 32-bit words" fits one word per record; the pairs reading (UG p. 74 + FG 16) is the majority/consistent-with-trailer reading. In practice **evio never writes a file-level index (length 0); HIPO files use it** — a reader must still handle nonzero (UG p. 75).
- The file **user header** holds user data in HIPO; in evio it holds **only the dictionary and/or first event, packaged as a record** (UG p. 74).

### 1.2 File header, word-by-word (UG pp. 75–76; FG 17)

| Word | Field | Meaning |
|---|---|---|
| 1 | File Type ID | EVIO = **0x4556494F** ("EVIO" ascii); HIPO = **0x43455248** (hex spells "CERH"; UG p. 75 glosses it "HIPO", FG 17 says "CERH in ascii" — the hex value is authoritative and agrees in both docs) |
| 2 | File (split) Number | split number when splitting, starting at 1 (FG 17) |
| 3 | Header Length | 32-bit words in this header, **always 14** |
| 4 | Record Count | number of records in file |
| 5 | Index Array Length | in **bytes**; 0 for evio-written files |
| 6 | Bit Info (bits 8–31) \| Version (bits 0–7 = 6) | see §1.3 |
| 7 | User Header Length | in **bytes** |
| 8 | Magic Number | **0xc0da0100** — endianness check |
| 9–10 | User Register (64 bits) | evio: always 0 |
| 11–12 | Trailer Position (64 bits) | **byte offset from file start to trailer**; 0 = no trailer or position unavailable when written (UG p. 76) |
| 13 | User Integer 1 | evio: 0 |
| 14 | User Integer 2 | evio: 0 |

**Extended file header** (header type 2/6): header length > 14, words 15+ are extra user integers — **defined but never implemented** (UG p. 76; FG 18).

### 1.3 File header bit-info word (UG p. 76; FG 14–15)

| Bits | Meaning |
|---|---|
| 0–7 | version = 6 |
| 8 | dictionary included |
| 9 | file has a **"first" event** (goes into every split) |
| 10 | file has **trailer with index array** of record lengths |
| 11–19 | reserved |
| 20–21 | pad 1 (user-header padding) |
| 22–27 | reserved |
| 28–31 | **header type**: 1 = evio file, 2 = evio extended file, 5 = HIPO file, 6 = HIPO extended file |

### 1.4 Record layout (UG pp. 77–78; FG 10–11)

```
Record Header (14 words, NEVER compressed)
Index Array of event lengths  (NOT optional; 1 word per event; byte lengths)
User Header + Pad1            (optional)
Events + Pad2
```
- If compression is on, the region **index array + user header + events** is compressed as a unit (+ Pad3 to 4-byte boundary); the header stays uncompressed so files can be scanned without decompressing (UG p. 78). Decompression happens record-by-record on read.
- An evio event always ends on a 4-byte boundary ⇒ **Pad2 = 0 for evio**; HIPO events can be any size ⇒ Pad2 ∈ 0–3 (UG p. 77; FG 11).
- Writing to a **file**: dictionary/first event go in the *file* header's user header; record user headers are empty. Writing to a **buffer**: dictionary/first event go in the first (only) record's user header, formatted as a record-within-a-record (UG p. 77).

### 1.5 Record header, word-by-word (UG pp. 78–79; FG 13)

| Word | Field | Meaning |
|---|---|---|
| 1 | Record Length | 32-bit words, inclusive; if compressed = header length + compressed data length (incl. Pad3) (FG 13) |
| 2 | Record Number | id from 1; from ROC: −1 if payload banks not being built (FG 13); readers may use it to check ordering (UG p. 79) |
| 3 | Header Length | always 14 |
| 4 | Event Count | events in record, **not** counting dictionary; = index array length in words |
| 5 | Index Array Length | **bytes** of the following event-length index |
| 6 | Bit Info \| Version(=6) | see §1.6 |
| 7 | User Header Length | bytes (0 when writing files) |
| 8 | Magic Number | 0xc0da0100 |
| 9 | Uncompressed Data Length | bytes. *Source conflict:* UG p. 78 says "padded length of the entire uncompressed record"; FG 13 says "index + user header + events, does **not** include padding (pad 2)". The format guide is the format reference — prefer FG's definition; a robust reader should tolerate both. |
| 10 | CT (bits 28–31) \| Compressed Data Length (bits 0–27) | compression type in top 4 bits; padded compressed length (index+user header+events, incl. Pad3) in **32-bit words** |
| 11–12 | User Register 1 (64 bits) | |
| 13–14 | User Register 2 (64 bits) | |

### 1.6 Record header bit-info word (UG p. 80; FG 14–15)

| Bits | Meaning |
|---|---|
| 0–7 | version = 6 |
| 8 | dictionary included (**first record only**) |
| 9 | **last record** in stream or file |
| 10–13 | CODA event type: ROC Raw=0, Physics=1, Partial Physics=2, Disentangled=3, User=4, Control=5, Mixed=6, **ROC Raw Streaming=8, Physics Streaming=9**, Other=15 (CODA-online use only; one type per record) |
| 14 | record has "first event" (first record only; in every split file) |
| 15–19 | reserved |
| 20–21 / 22–23 / 24–25 | **Pad1 / Pad2 / Pad3** |
| 26–27 | reserved |
| 28–31 | header type: **0 = evio record, 3 = evio file trailer, 4 = HIPO record, 7 = HIPO file trailer** |

Bit-info/version word layout is shared between file and record headers; bits 8–19 ("data info") differ by header type (FG 14–15).

### 1.7 Trailer (UG pp. 81–82; FG 12)

- The last record of a file may be a plain record **or** a trailer: a regular 14-word record header, header-type bits = 3, bit 9 (last record) set, optionally followed by an **uncompressed index**: (record length in bytes, event count) pairs — 2 words per record, all records except the trailer itself. This index sits where the normal event-length index would.
- Example trailer header (UG p. 82): word 3 = 14, word 6 = 0x30000206 (type 3, last-record bit, version 6), magic at word 8, **everything after magic = 0** (no index case).
- **Reader discovery order** (UG p. 82 "FILE READING"): (1) file header index array → record positions; (2) else trailer position → jump, read trailer's index; (3) else **sequentially scan the whole file**.

### 1.8 Endianness, version detection, append, splitting

- Magic number **0xc0da0100 at word 8** of v1–3/v4 block headers and v6 file/record headers alike; reader byte-swaps if it reads 0x0001dac0. Version is in the low 8 bits of word 6. All rows 32-bit; 64-bit fields split by endianness (FG 2; UG pp. 72, 75).
- **Append mode** exists since v4: writing mode appends to end of an existing file or buffer (UG p. 7 §1.3.10); the C++/Java EventWriter takes an append/overwrite flag (UG p. 36). Trailer position 0 signals "unavailable when originally writing" (UG p. 76). No further reader-side append mechanics are specified in these docs.
- **File splitting & auto-naming** (UG pp. 38–40; same scheme in C, C++, Java, and same for EventWriter and EventWriterV4): split only if `split > 0`; base filename supports `$(ENV)` substitution (blank if unset), `%s` → runType, and up to 3 C-style integer specifiers (`d` or `x`, auto-zero-padded if no `0` flag). Substitution rules: split + 0/1/2/3 specifiers place runNumber, streamId, splitNumber per an 8-case algorithm (e.g., no specifiers, one stream → `name.<splitNumber>`; multiple streams → `name<streamId>.<splitNumber>`; unsplit files get `.<streamId>` for multiple streams). splitNumber advances by **splitIncrement** per new file; example: `myFile_myExperiment_3_7.001.ext / .003 / .005` (UG p. 40). Split number is recorded in file header word 2.
- **Streaming-related container fields**: streamId / streamCount / splitIncrement writer parameters (UG p. 38); v4 bit-info bit 15 "streaming data" (UG p. 73); v6 record event types 8/9 (UG p. 80).

---

## 2. COMPRESSION (v6-only)

| Value (word 10 bits 28–31) | Codec |
|---|---|
| 0 | none |
| 1 | **LZ4 (fast)** |
| 2 | **LZ4 (best compression)** |
| 3 | **gzip** |

(UG p. 79; FG 13.)

- **What is compressed**: only the record payload — index array + user header + events (+Pad3). Record headers, the file header, file index array, file user header, and trailer index are **never compressed** (UG pp. 74, 78).
- **Where the bookkeeping lives**: compression type = high 4 bits of record word 10; compressed length (words, padded) = low 28 bits of word 10; uncompressed length (bytes) = word 9 (UG pp. 78–79).
- Compression type is **per record** — a file can mix compressed/uncompressed records.
- v4 has **no data compression** (UG p. 37). Multithreaded compression is provided by `WriterMT` (ring buffer of records, N compressing threads, one writing thread; UG p. 66); trailer with index written via `addTrailerWithIndex(true)` (UG p. 67).

---

## 3. DICTIONARY AND "FIRST EVENT"

Placement:
- **v6 file**: dictionary and/or first event are packaged **as a record** and written as the *file header's user header*; flagged by file bit-info bits 8 (dictionary) and 9 (first event) (UG pp. 74, 76–77).
- **v6 buffer**: they go into the first record's *user header* in record-within-record format; record bits 8 and 14 (UG pp. 77, 80).
- **v4**: dictionary is the **first bank of the first block** (bit-info bit 8, first block only); block event count does *not* include it (UG pp. 7, 72–73). First event = first non-dictionary event flagged by bit 14, re-written at the start of **every split file** (UG pp. 7, 73, 47).
- First event semantics: same event repeated in each split (e.g., config event); set via writer constructor or `setFirstEvent()` before any events (UG pp. 7, 47).

Dictionary format (v4 and later; XML — UG pp. 91–96):
- Root `<xmlDict>`; elements **`dictEntry`** (flat name↔tag/num map), **`bank`** and **`leaf`** (hierarchical; parser flattens to dotted names `CLAS12.DC.xpos`); attributes **name, tag, num, type** — everything else ignored; case-insensitive; dictionary may be embedded in a larger XML doc; only the first dictionary found is used; `leaf` may not have children (UG pp. 92–96).
- Valid `type` values: int32, uint32, long64, ulong64, short16, ushort16, char8, uchar8, charstar8, float32, double64, bank, segment, tagsegment, composite, unknown32 (UG p. 92).
- Tag **ranges** (`tag="5-9"`, no num allowed with a range), num ranges (require `%n` in name), **`%t` / `%n`** name substitutions, duplicate entries ignored (UG pp. 92–93).
- `<description format="...">` sub-element carries composite-data format info (UG p. 95).
- Matching priority: exact tag+num → single tag only → tag range (UG p. 95). Segments/tagsegments are matched as num = 0 (UG p. 91). Pre-v4 hierarchical dotted tag/num format (`xmldumpDictEntry`, tag="500.2.5") is legacy (UG pp. 90–91).

---

## 4. EVIO DATA STRUCTURES (shared v4/v6)

### 4.1 Structure headers (UG p. 83; FG 3)

```
BANK (2 words):        [ length (32, exclusive: words to follow) ]
                       [ tag(16) | pad(2) | type(6) | num(8) ]
SEGMENT (1 word):      [ tag(8) | pad(2) | type(6) | length(16) ]
TAGSEGMENT (1 word):   [ tag(12) | type(4) | length(16) ]     ← NO pad field
```
- Lengths are exclusive (bank length = total − 1) in 32-bit words; every structure occupies an integral number of words.
- Contents immediately follow the header; a structure holds either child structures **or** a data array, never both; the first structure in a buffer/event **must be a BANK** (UG pp. 5, 84).
- **Padding** (v4+): pad = unused bytes at end of data; 0/2 for 16-bit types, 0–3 for 8-bit types (types 0x4–0x7). Tagsegment stores no pad — don't use it for 8/16-bit data (UG pp. 7, 85; FG 3).

### 4.2 Content type codes (UG p. 84; FG 4)

| Code | Type | Code | Type |
|---|---|---|---|
| 0x0 | unknown 32-bit (**never swapped**) | 0x9 | int64 |
| 0x1 | uint32 | 0xa | uint64 |
| 0x2 | float32 | 0xb | int32 |
| 0x3 | char8 (string) | 0xc | **TAGSEGMENT** |
| 0x4 | int16 | 0xd | **SEGMENT** |
| 0x5 | uint16 | 0xe | **BANK** |
| 0x6 | int8 | 0xf | **COMPOSITE** |
| 0x7 | uint8 | 0x10 | BANK (alias) |
| 0x8 | double64 | 0x20 | SEGMENT (alias) |

Composite-internal only: 0x21 Hollerit, 0x22 N (32-bit), 0x23 n (16-bit), 0x24 m (8-bit) (UG p. 84). Type **0x40** (redundant TAGSEGMENT) was removed in v4 — its bits are used by pad (UG p. 85).

### 4.3 String data (type 0x3), v4+ rules (UG pp. 84–85)

Array of strings, each null-terminated; final termination of **at least one `\4`** (ASCII 4) distinguishes from the old single-string format and marks the array end; self-padded to the 32-bit boundary (pad with `\4`). Pre-v4: single null-terminated string, undefined padding.

### 4.4 Composite type (UG pp. 85–87; FG 5)

- Layout: a **TAGSEGMENT** holding a data-format string, immediately followed by a **BANK** holding the actual data; a bank of type 0xf may contain an array of such composites (lengths are what matter; inner tags/nums currently unused).
- Format-string characters: `( )`, `i`(uint32), `F`(float32), `a`(ascii char), `S`/`s`(short/ushort), `C`/`c`(char/uchar), `D`(double), `L`/`l`(int64/uint64), `I`(int32), `A`(Hollerit), `N`/`n`/`m`(multiplier read from data as 32/16/8-bit int) (UG p. 86).
- Rules: any char except N/n/m may be preceded by an integer multiplier **2–15**; items comma-separated; if format is exhausted before data, repeat from last parenthesis (or whole format if none); `N` multiplier is read from the data stream as `I` format (UG p. 87).
- Byte-swapping composite data requires parsing the format string item-by-item (UG p. 87). Example: `i,L,2(s,2D,mF)`; strings inside composite via DATACHAR8 packaging (`stringsToFormat`) (UG p. 88).

---

## 5. EVIO4 BLOCK FORMAT (UG pp. 72–73; FG 7–8)

8-word block header; each block contains an **integral number of events** (variable block size, nominal target; a single oversized event exceeds it — UG p. 6):

| Word | Field |
|---|---|
| 1 | Block Length (words, inclusive) |
| 2 | Block Number (from 1; ROC sends −1 if payload banks not built — FG 7) |
| 3 | Header Length = 8 |
| 4 | Event Count (excludes dictionary) |
| 5 | Reserved 1 (= source CODA id when bit-info 10–13 = ROC Raw) |
| 6 | Bit Info (bits 8–31) \| Version=4 (bits 0–7) |
| 7 | Reserved 2 |
| 8 | Magic 0xc0da0100 |

v4 bit-info: 8 = dictionary (first block only); 9 = **last block**; 10–13 = CODA event type (ROC Raw=0 … Other=15); 14 = first event; 15 = streaming data; 16–31 reserved (UG p. 73; FG 8).

v1–3 (for contrast, UG pp. 71–72; FG 6): fixed-size blocks (8192 words), events **span** block boundaries; header words: Block Length, Block Number, Header Length(8), **Start** (offset to first event header), **End** (valid words), Version, Reserved, Magic.

Differences v4 → v6: no file header/trailer/index/user header in v4; 8-word vs 14-word header; no compression; no per-event index; dictionary as first bank vs user header; same network-transfer format as file format in v4 (UG p. 6 §1.3.2; FG 19).

---

## 6. FEATURE TREE (coverage-matrix checklist)

Tags: **[v6]** = evio6-only, **[v4]** = evio4-only, **[sh]** = shared v4/v6, **[all]** = v1–v6. Leaves numbered sequentially.

**A. Version & endianness detection**
- 1. Detect byte order from magic 0xc0da0100 at word 8 (swapped = 0x0001dac0) [all] (UG pp. 72, 75; FG 2)
- 2. Detect format version from low byte of word 6 after endian fix (v4 block vs v6 file/record share magic position) [sh] (UG pp. 73, 75)
- 3. Read both big- and little-endian files; 64-bit fields split per endianness [sh] (FG 2)
- 4. Distinguish header species via bits 28–31: evio record 0 / evio file 1 / extended file 2 / trailer 3 / HIPO 4–7 [v6] (FG 14)
- 5. EVIO vs HIPO file type ID word (0x4556494F / 0x43455248) [v6] (UG p. 75; FG 17)

**B. v6 file header**
- 6. 14-word file header parse, all fields (§1.2) [v6] (UG p. 75; FG 17)
- 7. Header length fixed 14; reject/handle other values [v6] (UG p. 75)
- 8. Record count word [v6]
- 9. File bit 8: dictionary present [v6] (UG p. 76)
- 10. File bit 9: first-event present [v6]
- 11. File bit 10: trailer-with-index present [v6]
- 12. File bits 20–21: pad1 of file user header [v6] (UG p. 76)
- 13. User register / user integers 1–2 (0 for evio, arbitrary for HIPO) [v6]
- 14. 64-bit trailer position; value 0 = absent/unknown [v6] (UG p. 76)
- 15. Extended file header (len > 14, extra user ints) — defined, never implemented; tolerate [v6] (UG p. 76; FG 18)
- 16. File-level index array: absent (evio) [v6]
- 17. File-level index array: present with (byte-length, event-count) pairs (HIPO-style) — skip or use [v6] (UG p. 74; FG 16; see §1.1 discrepancy)
- 18. File user header present + pad1; parse as embedded record holding dictionary/first event [v6] (UG pp. 74, 77)

**B'. v6 record structure**
- 19. 14-word record header parse, all fields (§1.5) [v6] (UG p. 78; FG 13)
- 20. Mandatory per-event index array (1 word/event, byte lengths); use for random access [v6] (UG p. 77)
- 21. Event count vs index length consistency (count excludes dictionary) [v6] (UG p. 79)
- 22. Optional record user header + pad1 (buffer case: contains dictionary/first-event record) [v6] (UG p. 77)
- 23. Events region + pad2 = 0 (evio) [v6]
- 24. Pad2 ≠ 0 (HIPO events, arbitrary byte sizes) [v6] (UG p. 77; FG 11)
- 25. Record bit 8: dictionary in first record [v6]
- 26. Record bit 9: last-record flag [v6]
- 27. Record bits 10–13: CODA event types incl. streaming values 8, 9 [v6] (UG p. 80)
- 28. Record bit 14: first event flag [v6]
- 29. Pad1/2/3 bits (20–25) round-trip [v6] (UG p. 80)
- 30. Record number sequence checking (reader option) [v6] (UG pp. 40, 79)
- 31. User registers 1–2 (64-bit) preserved [v6]
- 32. Multiple records per file; varying record lengths [v6]
- 33. Record-within-record format (dictionary/first-event packaging in user headers) [v6] (UG p. 77)

**C. Compression**
- 34. Compression type 0 (none) [v6] (UG p. 79)
- 35. LZ4 fast (1) [v6]
- 36. LZ4 best (2) [v6]
- 37. gzip (3) [v6]
- 38. Compressed region = index + user header + events (+pad3); header stays readable uncompressed [v6] (UG p. 78)
- 39. Word 9 uncompressed length vs word 10 low-28-bit compressed length (words) + top-4-bit type; handle the UG/FG word-9 definition discrepancy tolerantly [v6] (UG pp. 78–79; FG 13)
- 40. Mixed compression types across records of one file [v6]
- 41. Record length arithmetic when compressed (header + compressed payload incl. pad3) [v6] (FG 13)
- 42. Multithreaded compression writing (WriterMT ring; output must be format-identical) [v6] (UG p. 66)

**D. Trailer & file reading**
- 43. Trailer with index: header type 3, bit 9 set, (record length, event count) pairs [v6] (UG pp. 81–82; FG 12)
- 44. Trailer without index (all-zero after magic; example word 6 = 0x30000206) [v6] (UG p. 82)
- 45. File ending in a plain record instead of a trailer [v6] (UG p. 81)
- 46. Three-tier record discovery: file index → trailer position → full sequential scan [v6] (UG p. 82)
- 47. Random event access via indexes; sequential access as fallback [sh] (UG pp. 7, 40, 67)

**E. Append, splitting, streaming (writer/file-set semantics)**
- 48. Append mode to existing file/buffer [sh] (UG pp. 7 §1.3.10, 36)
- 49. File splitting at byte threshold `split > 0` [sh] (UG pp. 6, 38)
- 50. Auto-naming: `$(ENV)` substitution (blank if unset) [sh] (UG p. 39)
- 51. Auto-naming: `%s` → runType [sh]
- 52. Auto-naming: up to 3 `%d`/`%x` specifiers, auto zero-padding insertion; extra specifiers untouched [sh] (UG pp. 39–40)
- 53. Substitution algorithm: 8 cases (split × specifier count) placing runNumber / streamId / splitNumber [sh] (UG pp. 39–40)
- 54. splitNumber start + splitIncrement stepping; streamId/streamCount for multi-stream DAQ [sh] (UG pp. 38–40)
- 55. Split number recorded in file header word 2 [v6] (UG p. 75; FG 17)
- 56. Dictionary + first event replicated into every split file [sh] (UG pp. 7, 47, 73, 80)
- 57. v4 bit 15 "streaming data" flag [v4] (UG p. 73)
- 58. Buffer/network output = same container format as file (v4: block format incl. over-socket; v6: EventWriter one-record buffer) [sh] (UG pp. 6, 77; FG 19)

**F. Dictionary content (XML)**
- 59. `<xmlDict>` with `dictEntry` name/tag/num [sh] (UG p. 92)
- 60. Hierarchical `bank`/`leaf` elements → dotted-name flattening; leaf must be childless [sh] (UG pp. 94, 96)
- 61. `type` attribute with the 16 valid values, case-insensitive [sh] (UG p. 92)
- 62. Tag ranges (num forbidden with them); num ranges (require `%n`) [sh] (UG pp. 92–93)
- 63. `%t`/`%n` name substitution; range multiplication into many entries [sh] (UG pp. 92–93)
- 64. Duplicate entries ignored; unique name↔tag/num mappings enforced [sh] (UG pp. 93–94)
- 65. `<description format=...>` sub-element (composite metadata) [sh] (UG p. 95)
- 66. Matching priority exact → tag-only → tag-range; segments/tagsegments matched with num=0 [sh] (UG pp. 91, 95)
- 67. Dictionary embedded in larger XML; only first dictionary used; irrelevant elements ignored [sh] (UG p. 96)
- 68. Legacy v2/3 `xmldumpDictEntry` dotted tag/num format (read-only awareness) [v4-era legacy] (UG p. 90)

**G. Event data structures**
- 69. BANK 2-word header: length(exclusive) + tag16/pad2/type6/num8 [sh] (UG p. 83; FG 3)
- 70. SEGMENT 1-word header tag8/pad2/type6/len16 [sh]
- 71. TAGSEGMENT 1-word header tag12/type4/len16, no pad [sh]
- 72. First structure of event/buffer must be a BANK [sh] (UG p. 84)
- 73. Container-or-leaf rule (banks of banks vs banks of data); arbitrary nesting depth [sh] (UG p. 5)
- 74. All primitive leaf types 0x0–0xb (incl. unknown 0x0 never swapped) [sh] (UG p. 84; FG 4)
- 75. Container type codes 0xc/0xd/0xe and aliases 0x10 (BANK), 0x20 (SEGMENT) [sh]
- 76. Removed type 0x40 (v1–3 alt TAGSEGMENT) — must not be produced; pad bits occupy it [v4+ change] (UG p. 85)
- 77. Padding: 0/2 bytes for 16-bit, 0–3 for 8-bit types, recorded in bank/segment pad field [sh, v4+] (UG pp. 7, 85)
- 78. No pad in tagsegments — even shorts / ×4 chars only [sh] (FG 3)
- 79. Odd-count short/char banks round-trip exactly (pad discriminates 3-vs-4 shorts) [sh] (UG p. 85)
- 80. v4+ string arrays: null-separated, ≥ one `\4` terminator, self-padded [sh] (UG pp. 84–85)
- 81. Legacy single null-terminated string reading (v1–3 data) [v4-era legacy] (UG p. 84)
- 82. Byte-swapping structure trees per type codes (wrong type code ⇒ swap fails) [sh] (UG p. 83)

**H. Composite data**
- 83. Composite = TAGSEGMENT(format string) + BANK(data) glued [sh] (UG p. 85; FG 5)
- 84. Arrays of composite items inside one 0xf bank [sh] (UG p. 86)
- 85. All format chars i,F,a,S,s,C,c,D,L,l,I,A,N,n,m and parentheses [sh] (UG p. 86)
- 86. Fixed multiplier 2–15; N/n/m multiplier values read from data (types 0x22/0x23/0x24, Hollerit 0x21) [sh] (UG pp. 84, 87)
- 87. Format-repeat rule (last parenthesis / whole format) until data exhausted [sh] (UG p. 87)
- 88. Strings inside composite via DATACHAR8 packaging (`stringsToFormat`) [sh] (UG p. 88)
- 89. Composite byte-swap driven by parsed format [sh] (UG p. 87)

**I. EVIO4 container (for v4-compat mode / EventWriterV4)**
- 90. 8-word block header, all fields incl. Reserved1 = CODA id for ROC Raw [v4] (UG pp. 72–73; FG 7)
- 91. Integral events per block; variable block sizes; nominal size/events-per-block limits; oversized single event [v4] (UG p. 6)
- 92. v4 bit 8 dictionary-in-first-block (first bank, excluded from event count) [v4] (UG pp. 72–73)
- 93. v4 bit 9 last-block flag [v4]
- 94. v4 bits 10–13 event type, bit 14 first event [v4] (UG p. 73)
- 95. v1–3 legacy blocks: fixed 8192-word size, events spanning blocks, Start/End words [v1–3 legacy] (UG pp. 71–72; FG 6)
- 96. Writing v4 format from the v6 library (EventWriterV4; no compression in v4) [v4] (UG p. 37)

**J. CODA payload conventions — payload-level, informational (not required of a container implementation; needed to interpret CODA online data)** (FG 19–40)
- 97. Control events 0xFFD0–0xFFD4 (Sync/Prestart/Go/Pause/End; 4-word bank of uints; time/A/B fields) (FG 20, 29)
- 98. ROC Raw records: status(4)/ROC-id(12) tag word, trigger bank 0xFF10/0xFF11 of segments (event#, 48-bit timestamps low-32-first, misc), data block banks (FG 21, 34)
- 99. Trigger bank tags 0xFF10–0xFF27, 0xFF4F; built trigger bank layout (EB segments: 64-bit first event #, avg timestamps, run#/type; event-type shorts segment; per-ROC segments) (FG 26, 31)
- 100. Physics event tags 0xFF50/58/70/78 (PEB/SEB, sync-bit variant); partially-built (DC) events 0xFF2X (FG 27, 29–30, 32)
- 101. 16-bit CODA tag convention: 4 status bits (single-event/big-endian/error/sync) + 12-bit ROC/EB id (FG 35)
- 102. Streaming payloads: SIB 0xFF30/31/32, TSS 0x31/0x32 (frame # + 64-bit timestamp), AIS 0x41/0x42, aggregated 0xFF60/61/68 (+0xFF62/64/66), stream-status bits (err/total-streams/stream-mask), payload-port words (FG 22–25, 28)
- 103. Entangled↔disentangled event structure; data block banks (starting event #, timestamp, raw data), 0xFF30 disentangled data bank (FG 33–34, 36–39)
- 104. FADC250 internal word format (type-defining bit + 4-bit type: block header/trailer, event header, raw/pulse data, filler) (FG 40)
- 105. Proposed Heyes streaming format (source id, magic, total/payload/compressed lengths, 128-bit timestamp) — proposal only, not evio6 (FG 42–43)

---

### Known source discrepancies (flagged above)
1. **Record word 9**: "padded entire record" (UG p. 78) vs "index+user header+events, no pad2" (FG 13) — prefer FG.
2. **File index array granularity**: pairs (UG p. 74; FG 16) vs lengths-only (UG p. 75) vs FG 17's words=count gloss — prefer pairs (matches trailer index).
3. **0x43455248 gloss**: "HIPO" (UG p. 75) vs "CERH" (FG 17) — hex value is what matters; it spells CERH.