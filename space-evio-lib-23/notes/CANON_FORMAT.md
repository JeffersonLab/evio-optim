# Canonical digest format — the comparable form of an evio file

One-line summary: every canon tool reduces an evio file (or record-stream
buffer dump) to the deterministic text form defined here; two files are
equivalent under a profile when the profile's digest lines match.

STATUS: **FROZEN 2026-08-29** — all three tools agree on the validation
set (scripts/canon_check.sh: ALL CHECKS PASS; no digest was persisted
before this freeze). Changing this file is now a gate change.

Agreement scope recorded at the freeze:
- C++ ↔ Java: byte-identical on every validation file × every profile,
  plus the buffer dump (CONTENT).
- C tool (SHARED only): byte-identical with C++ on every file the C
  library can read. Excluded, as library holes rather than tool
  disagreements: byte-swapped files containing composite banks (the C
  library segfaults — finding F5) and dictionary/firstEvent surfacing
  (no C API).
- CONTENT digests verified invariant across byte order, v4/v6 container
  and file/buffer framing on identical logical content.

## Profiles

- **CONTENT** — logical content: event count, dictionary, first event,
  per-event structure-tree digests. Invariant to byte order as written
  and to container framing (v4 blocks vs v6 records, record sizing,
  compression).
- **FULL** — CONTENT plus container facts (version, endianness as
  written, record/block count). Equivalence of the same physical file.
- **SHARED** — the C-library-compatible subset: event count plus a
  per-event digest of the event byte array in local byte order with pad
  bytes masked. Compares libraries on the SAME file only; makes no
  cross-byte-order claim.

Every comparison in this project names its profile.

## Output text form

UTF-8, LF line endings, exactly these lines in this order. `<64hex>` is
lowercase SHA-256 hex. Event indexes count from 0 in read order.

```
canon 1
profile <CONTENT|FULL|SHARED>
container version=<int> endian=<le|be> records=<int>    # FULL only
dictionary <none | sha256=<64hex>>                      # CONTENT, FULL
firstevent <none | sha256=<64hex>>                      # CONTENT, FULL
eventcount <int>
event <index> sha256=<64hex>                            # CONTENT, FULL
event <index> evbytes=<64hex>                           # SHARED
...node lines when --dump is on (see below)...
digest <PROFILE> sha256=<64hex>
```

- `container`: `version` from the file/record headers; `endian` as
  written on disk; `records` = v6 record count (trailer excluded) or v4
  block count (empty blocks included; an incomplete trailing block not
  counted). `records` is counted by a direct walk of the container
  headers, not by the library record-count APIs — those disagree with
  each other and with the file (findings F3/F4). For buffer input:
  version and endian from the first record header, records counted by
  walking the stream.
- `dictionary`: SHA-256 over the dictionary XML text normalized as:
  UTF-8 bytes after removing every trailing NUL (0x00) and EOT (0x04)
  byte and trailing ASCII whitespace. `none` when the file has no
  dictionary.
- `firstevent`: the event digest (below) of the first-event structure;
  `none` when absent. The first event and dictionary are excluded from
  `eventcount` and from the event sequence wherever the reading library
  identifies them as such.
- `eventcount`: data events delivered by the library's read loop.

## Event digest (CONTENT, FULL)

SHA-256 over the UTF-8 bytes of the event's node lines, each terminated
with `\n`, in DFS pre-order starting at the event's top-level bank
(depth 0). Node line format:

```
node <depth> tag=0x<hex> num=<int|-> type=0x<2-digit hex> len=<int> pad=<int>[ payload=<64hex>]
```

- `tag`: lowercase hex, no leading zeros (`0xff60`, `0x1`).
- `num`: decimal for banks; `-` for segments and tagsegments (they
  carry no num field).
- `type`: the 2-digit lowercase hex content type code (`0x0b`, `0x0f`).
- `len`: payload length in BYTES, excluding pad bytes for padded types;
  for containers, the byte length of the children region.
- `pad`: the header pad value (0, 1, 2, 3); 0 for containers.
- `payload=<64hex>`: leaves only — SHA-256 over the leaf's serialized
  payload (next section). Container nodes have no payload field.

`--dump` prints each event's node lines directly under its `event`
line. Node lines are never part of the profile digest input — the
`event` line already commits to them via its hash — so digests are
identical with and without `--dump`.

## Leaf payload serialization — normalized bit patterns

Payload digests are computed over byte-order-normalized bit patterns of
the decoded values, never over text renderings. Normalized order is
**little-endian**. Pad bytes are excluded everywhere.

| type | serialization |
|---|---|
| 0x01 uint32, 0x0b int32 | each value as 4 bytes LE |
| 0x02 float | the 32-bit IEEE bit pattern as 4 bytes LE (NaN, -0.0, denormals digest by bit pattern) |
| 0x08 double | the 64-bit IEEE bit pattern as 8 bytes LE |
| 0x09 int64, 0x0a uint64 | each value as 8 bytes LE (digest the bit pattern — Java signedness is invisible) |
| 0x04 short16, 0x05 ushort16 | each value as 2 bytes LE, trailing pad (0 or 2 bytes) excluded |
| 0x06 char8, 0x07 uchar8 | raw bytes, trailing pad (0–3 bytes) excluded |
| 0x03 string | decoded string list under the `\4` termination rule; each string's UTF-8 bytes followed by one 0x00 separator |
| 0x00 unknown32 | raw bytes AS STORED in the file — the spec says unknown32 is never swapped, so no normalization; byte-order invariance does not apply to this type |
| 0x0f composite | per composite item, in order: the format string's UTF-8 bytes, one 0x00, then every decoded value serialized per its row above in parse order (N/n/m counts are data and are serialized where they occur: N as 4 bytes LE, n as 2 bytes LE, m as 1 byte) |
| 0x0c tagsegment, 0x0d/0x20 segment, 0x0e/0x10 bank | containers — no payload digest |

## SHARED event digest

`evbytes` = SHA-256 over the complete event byte array — top-level bank
header included — in LOCAL byte order after the library's own
type-aware swap, with every pad byte overwritten with 0x00 before
digesting ("masked"). Pad positions come from a minimal structure-header
walk; for the C tool this walk exists solely for pad masking —
independence applies to the event-byte delivery path (ev_read).
The C++ and Java tools emit SHARED by re-serializing the parsed event
to local-order bytes, which must equal the C delivery byte-for-byte on
the same file and host.

## Profile digests

- `digest CONTENT sha256=` SHA-256 over the UTF-8 concatenation, each
  line `\n`-terminated, of: the `dictionary` line, the `firstevent`
  line, the `eventcount` line, and every `event` line in order.
- `digest FULL sha256=` — same input with the `container` line
  prepended.
- `digest SHARED sha256=` — the `eventcount` line and every `event`
  line.

## Tool command lines

All three tools share this interface (the C tool supports only
`--profile shared`):

```
evio_canon_cpp [--profile content|full|shared] [--dump] [--buffer] [--max-events N] <file>
EvioCanon      (same flags)
evio_canon_c   [--max-events N] <file>
```

- Default profile: `content` (C tool: `shared`).
- `--buffer`: input is a raw record-stream/buffer dump (no file
  header) — the layout the library's buffer-target write path produces.
  C++ and Java only.
- `--max-events N`: stop after N events (smoke use only; a truncated
  canon never lands in a manifest).
- Output goes to stdout; errors to stderr with a nonzero exit.
