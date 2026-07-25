# Measured on-disk format of sro_000791 (ground truth for the parser)

One line: EVIO4-style blocks of aggregated frame sets; 12 ROCs × 2 streams; payload-map
u16 words carry module_id that selects FADC (1-word) vs DCRB (2-word) hit decoding.

Measured with space/scripts/probe_sro_structure.py on file 00000 (real bytes decide,
per phase1_QUESTIONS Q6). All numbers below are observations, not assumptions.

## File level
- Block: 8-word header `{len_exclusive, block#, hdr_len=8, event_count=11, 0, version=4, 0, magic 0xc0da0100}`, little-endian. ~2 MB, 11 events/block.
- Event = one aggregated frame set. Frame numbers step by 4 within a file
  (4 files round-robin at frame granularity); order across files ignored in Phase I.
- Set sizes ~42k-48k words (~180 kB); "most frames empty" is FALSE at set level —
  every set carries ~45k words (noise/occupancy fills every frame).

## Frame set (bank tree; bank=2-word hdr, segment=1-word hdr; type = contents type)
```
0xff60 bank (set)                                  len ~45k words
├─ 0xff31 bank (SIB, contents=segments, 31 words)
│  ├─ 0x32 seg u32[3]: frame_number, ts_low, ts_high
│  └─ 0x42 seg u32[24]: AIS — DEGENERATE: all 24 words identical (0x001d0022).
│                        Aggregator bug; ignore AIS, enumerate ROC banks instead.
└─ 24 × ROC bank: tag=rocid, num=stream_id (33 or 34), contents=banks
   ├─ 0xff30 bank (stream info, contents=segments, num=stream_id, 10 words)
   │  ├─ 0x31 seg u32[3]: frame_number, ts_low, ts_high (per-stream copy)
   │  └─ 0x41 seg u16[N]: payload map, one u16 per payload bank that follows:
   │        payload_id = w & 0x1F     (bank tag below matches this)
   │        module_id  = (w>>8) & 0xF   0=FADC250, 1=DCRB
   │        line_id    = (w>>5) & 0x3
   │        slot       = payload2slot[payload_id]   (sroLib.c:62)
   └─ N × payload bank: tag=payload_id, type=0x00 raw u32, num=0
        (rare num=1 duplicates with 0 words — skip empties)
```
- Streams 33/34 split payloads odd/even; the payload map makes this explicit, do not
  hardcode.

## ROC inventory (module_id census, 5 blocks)
| rocid | module | payloads | dac mapping |
|-------|--------|----------|-------------|
| 7, 25 | 0 FADC | 1-16 (16) | ECAL sectors idx 1, 4 (sectors 2, 5 1-based) |
| 9, 27 | 0 FADC | 1-9,11,13,15 (12) | PCAL sectors idx 1, 4 |
| 29, 84 | 0 FADC | 1-9,11,13,15 (12) | **NOT in dac tables.** dac remaps 84→11 ("hpsrun hack", sroLib.c:891) which also maps to -1 ⇒ dac drops both. Hypothesis: second ECAL FADC crate per sector (ECAL needs ~27 boards = 16+12; PCAL needs exactly 12). See phase1_QUESTIONS Q11. |
| 44,45,46 | 1 DCRB | 3-16 (14) | DC sector idx 1, regions 0,1,2 |
| 53,54,55 | 1 DCRB | 3-16 (14) | DC sector idx 4, regions 0,1,2 |

## Timing
- TSS timestamp advances 65536 ticks per frame ⇒ frame length 2^16 ticks;
  assuming 1 ns ticks ⇒ 65.536 µs frames (matches the stated 64-65 µs).
- FADC hit t field: 14 bits × 4 ns = 65.536 µs ⇒ spans exactly one frame. Consistent.

## Hit words (from dac sroLib.c, to verify in M1 against PDF + bytes)
- FADC (module 0), 1 word/hit: q = w & 0x1FFF, ch = (w>>13) & 0xF, t = (w>>17) & 0x3FFF (4 ns).
- DCRB (module 1), 2 words/hit: 48-bit channel bitmask + t = (w2>>19) & 0x7FF (32 ns; ×8 to 4 ns units).
- DCRB payloads show frequent all-ones masks (0x1fffffff 0x0007ffff at t=0) — looks
  like a marker/sync or noise pattern; quantify in M1 before trusting DCRB counts.
