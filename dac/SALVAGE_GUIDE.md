# sbdaq — Salvage / Orientation Guide

**Audience:** an LLM (or engineer) tasked with salvaging this code toward three goals:
1. **Correct EVIO parsing** of the streaming data
2. **Correct "finding stuff" in the streaming time window** (hit-finding + event/coincidence finding)
3. **Reconstruction of calorimeter data** (ECAL/PCAL, plus DCRB drift chambers)

This file is a map of *where things are* and *what is real vs. broken/absent*. Read it before touching code. Line numbers are anchors, not contracts — verify with `grep` since files may drift.

---

## 0. What this repo actually is

`sbdaq` is a **fork of `JeffersonLab/clas12-coda/src/dac`** — one component directory of JLab's CODA DAQ, configured for **Hall B streaming readout (SRO)** of CLAS12 detectors. `MAIN = dac` in the [Makefile](Makefile).

Two source areas:
- **`main/`** — CODA *component* executables (each is a run-control-driven process): `coda_roc` (front-end readout), `coda_sro` (stream aggregator), `coda_ebc`/`coda_er`/`coda_et` (builder/recorder/transport), and the **offline tools** `srobuild`/`srodump`.
- **`dac.s/`** — the support library (`libdac`): `sroLib.c` (decode + event build), `coda_sro`'s helpers, buffers (`srobuf`, `circbuf`, `bigbuf`), `CODA_format.c`, translation-table headers.

**The decode/reconstruction brain is `dac.s/sroLib.c` + `dac.s/sroLib.h`.** Everything for the three goals lives there or is reachable from there.

---

## 1. The data formats (read this first — the whole task is format-driven)

There are **three nested wire formats**. Do not confuse them.

### 1a. Raw per-stream record (what a VTP emits / what `coda_sro` input threads read)
Defined by `EVIO_Record_Header_t` — [sroLib.h:75-85](dac.s/sroLib.h). Each record on the wire is:
```
[ 2 cMsg framing words ]   <-- only present on the socket; see coda_sro.c:512-516
[ 8-word record header  ]  <-- EVIO_Record_Header_t, ends with magic 0xc0da0100
[ payload_length words  ]  <-- payload_length = total_length - 8
```
- Magic check: `codasro_msg.magic != MAGIC` at [coda_sro.c:530](main/coda_sro.c).
- **Frame number lives in the payload:** `frame_counter = payload[5]` at [coda_sro.c:575](main/coda_sro.c).
- Gaps are filled with **"fake frames"** (payloads with ROC-bank length < 9) — [coda_sro.c:586-637](main/coda_sro.c).
- ⚠️ **UNKNOWN until you see a real file:** whether the user's 4 raw files include the 2 cMsg words per record or are payload-only, and endianness. `od -A d -t x4 -N 64 <file>` and look for `c0da0100`. This gates the parser.

### 1b. Aggregated set (output of `coda_sro`'s frame builder; input to `sroEventBuilder`)
Defined by `EVIO_Aggregated_Header_t` — [sroLib.h:93-113](dac.s/sroLib.h). One buffer = **all streams for one frame set**, laid out as:
```
buf[0]           total_length (exclusive)         -> totlen = buf[0]+1
buf[1]           0xff60 aggregation 2nd word
buf[2..3]        SIB (0xff31)
buf[4..7]        TSS: len, frame#, timestamp_l_avg, timestamp_h_avg
buf[8]           AIS header (0xff42), len1 = #ROC/stream words
buf[9..9+len1-1] one word per ROC/stream
<then>           concatenated per-stream Time-Slice Banks
```
`sroEventBuilder` parses exactly this header at [sroLib.c:787-810](dac.s/sroLib.c). The header is produced by the `FILL_AGGREGATED_HEADER` macro at [sroLib.c:280](dac.s/sroLib.c).

### 1c. Per-stream Time-Slice Bank (the innermost, where hits live)
Nested descent, identical in `sroGetSet` and `sroEventBuilder`:
`ROC bank → Stream bank → Timestamp segment (frame#, ts_l, ts_h) → AIS/payload map → per-slot payload banks`.
See [sroLib.c:448-515](dac.s/sroLib.c) (`sroGetSet`) and [sroLib.c:820-997](dac.s/sroLib.c) (`sroEventBuilder` pass 1).
- **payload id → physical VME slot:** `payload2slot[17]` at [sroLib.c:62](dac.s/sroLib.c).
- **FADC250 hit word** (`module_id==0`): `q=val&0x1FFF` (charge), `ch=(val>>13)&0xF`, `t=((val>>17)&0x3FFF)` in 4 ns ticks — [sroLib.c:877-881](dac.s/sroLib.c).
- **DCRB hit word** (`module_id==1`): 48-bit channel bitmask + `t=(val>>19)&0x7FF` in 32 ns ticks — [sroLib.c:939-950](dac.s/sroLib.c).

### 1d. Human-readable reference dumps (USE THESE AS THE SPEC)
Annotated hex dumps with hand comments are the de-facto spec:
- [a.txt](a.txt), [vme.txt](vme.txt), [vtp.txt](vtp.txt) — small, annotated (TI bank `0xe10a`, VTP magic `0xc0da0100`, stream bank `0xff11`). **Keep these.**
- `2.txt`, `2_vtp_events.txt`, `gem1gem2.txt`, `zz1/zz2/zzz` — larger raw captures / text logs (verify format before trusting; `zz1/zzz` are ASCII logs, not EVIO).

### Goal-1 entry points (EVIO parsing)
- Outer EVIO bank/fragment headers: `CODA_decode_frag` [CODA_format.c:52](dac.s/CODA_format.c), `CODA_decode_spec` [CODA_format.c:107](dac.s/CODA_format.c).
- SRO stream decode (the real work): `sroGetSet` [sroLib.c:301](dac.s/sroLib.c), and `sroPrintSet` [sroLib.c:548](dac.s/sroLib.c) (dump helper).
- File-level EVIO I/O uses CODA's `evOpen/evRead/evWrite` (libevio) — see `srodump.c`/`srobuild.c`.

---

## 2. Finding stuff in the streaming window (Goal 2)

**Single function: `sroEventBuilder()` — [sroLib.c:671](dac.s/sroLib.c).** Three passes:

1. **Pass 1 — bin all hits in time** ([sroLib.c:818-997](dac.s/sroLib.c)). Walk every time-slice bank, unpack hits, bin by `ibin = hit_time / TICKS_PER_BIN`. Fills occupancy arrays: `adcs[]`, `dcrbs[]`, and per-plane `ecadcs_per_plane[]`, `pcadcs_per_plane[]`, `dcrbs_sec_sl[]`. Also records each stream's buffer offset in `roc_stream_ii[roc_id][stream_id]` for pass 3.
2. **Pass 2 — find coincidence peaks = candidate events** ([sroLib.c:1243-1314](dac.s/sroLib.c), the `#else` branch). **`PEAK_FINDER` is `#undef`** ([sroLib.c:58](dac.s/sroLib.c)), so the live algorithm is the **multiplicity** one: open a "peak" when detectors coincide in a time window (e.g. PCAL U/V/W > 30, ECALinner U/V/W > 300, DCRB ≥6 superlayers) — [sroLib.c:1270-1276](dac.s/sroLib.c). The alternative per-strip "Dalitz" cluster finder ([sroLib.c:1038-1319](dac.s/sroLib.c)) is disabled.
3. **Pass 3 — cut the event out of the frames** ([sroLib.c:1350+](dac.s/sroLib.c)). For each accepted peak (`peakadc >= HIT_THRESHOLD`, [sroLib.c:1368](dac.s/sroLib.c)), compute window `[peak1 - WINDOW_BEFOR_IN_BINS, peak2 + WINDOW_AFTER_IN_BINS]`, re-read each stream via `roc_stream_ii`, copy in-window hits into per-ROC fragments with corrected timestamps via `evOpenEvent`/`evOpenFrag`.

**Tunable knobs — all in [sroLib.h:54-71](dac.s/sroLib.h):** `TICKS_PER_BIN=8` (32 ns/bin), `NARRAY=65536/4/8` (bins per 65 µs frame), `WINDOW_BEFOR/AFTER_IN_BINS`, `MIN_HITS_IN_BIN`, `MIN_DCRBS_IN_BIN`.
⚠️ The pass-2 thresholds (`>30`, `>300`, `>=6`) are **hard-coded, experiment/run-specific magic numbers** ([sroLib.c:1270-1276](dac.s/sroLib.c)), plus `STRIP_THRESHOLD`/`HIT_THRESHOLD` ([sroLib.c:1024-1025](dac.s/sroLib.c)). Treat them as the first thing to re-derive/parameterize.

---

## 3. Calorimeter (and DCRB) reconstruction (Goal 3)

**All geometry translation tables are in [sroLib.h:323-479](dac.s/sroLib.h)** (static arrays, indexed `[slot][channel]`, slot 0-21, channel 0-15):

- **ECAL:** `adcioecal_full` (inner/outer) [sroLib.h:326](dac.s/sroLib.h), `adclayerecal_full` (U/V/W) [:352], `adcstripecal_full` (strip #) [:378].
- **PCAL:** `adclayerpcal_full` (U/V/W) [:407], `adcstrippcal_full` (strip #) [:432].
- **ROC → sector maps:** `ecal_rocid2sector` [sroLib.c:70](dac.s/sroLib.c), `pcal_rocid2sector` [sroLib.c:77](dac.s/sroLib.c).
- **DCRB (drift chambers):** `board_layer[96]` / `board_wire[96]` [sroLib.h:462/472](dac.s/sroLib.h); runtime tables `dcrb_*` built by `initDcrbTranslationTable()` [sroLib.c:116](dac.s/sroLib.c); `dcrb_rocid2sector`/`dcrb_rocid2region`/`dcrb_slot2sl` [sroLib.c:95-112](dac.s/sroLib.c).

Reconstruction (energy-summing into planes/strips) happens **inside pass 1** of `sroEventBuilder`: FADC hits are translated `slot/ch → sector/io/layer/strip` and summed into `ecadcs[ibin][sec][io][uvw][strip]` / `pcadcs[...]` ([sroLib.c:894-927](dac.s/sroLib.c)). DCRB bit patterns → `dcrbs_sec_sl[ibin][sec][sl]` ([sroLib.c:954-976](dac.s/sroLib.c)).
⚠️ Note the hard-coded HACK `rocid 84 → 11` ([sroLib.c:891](dac.s/sroLib.c), also [:1403](dac.s/sroLib.c)) — experiment-specific; verify against the real run.

---

## 4. Offline processing — the practical path

### What exists
- **`srodump <file.evio>`** — [main/srodump.c](main/srodump.c). Opens one EVIO file, `sroPrintSet` on each record → readable decode dump. **Use for Goal-1 verification.**
- **`srobuild <dir>`** — [main/srobuild.c](main/srobuild.c). Reads a directory of EVIO files, runs `sroEventBuilder` per record, writes `<name>.events.evio`. Stubs out `codaInit/Download/...` ([srobuild.c:38-44](main/srobuild.c)) so it needs **no run-control/DB** — only libevio. **This is the offline event builder.**

### The gap (critical)
`srobuild`/`sroEventBuilder` expect **already-aggregated** buffers (§1b). Raw **un-merged per-stream** files are NOT directly consumable. The aggregation (§1b) is done by **`coda_sro`'s frame builder**, which is *not* available as an offline tool:
- `sro_input_thread` [coda_sro.c:308](main/coda_sro.c) — parses raw records (§1a).
- `sro_fb_thread` [coda_sro.c:778](main/coda_sro.c) + `FB_SEND` macro [coda_sro.c:750](main/coda_sro.c) — **k-way merge of streams by frame number** ([coda_sro.c:843-848](main/coda_sro.c)).

**To process 4 raw streams offline you must reproduce this merge.** Recommended (no CODA needed): a standalone tool that `fread`s the 4 files, parses records by magic, k-way-merges by `frame_number=payload[5]`, wraps each frame's streams in the aggregated header (§1b), then runs `sroEventBuilder`. Reuse the decode logic from `sroLib.c`; replace threads/sockets/circbuf with a plain loop.

---

## 5. Build & run reality (do not assume it compiles)

- **`$CODA` is unset and there is no `evio.h`/`libevio.a` on this machine.** You **cannot rebuild** the CODA-linked binaries here as-is.
- Missing CODA headers referenced by the sources: `evio.h`, `evioBankUtil.h`, `et_private.h`, `libdb.h`, `libtcp.h`, `jvme.h`. Local headers that DO exist: `rc.h`, `rolInt.h`, `da.h`, `circbuf.h`, `srobuf.h`, `sroLib.h`, `LINK_support.h` (all in `dac.s/`).
- **To get the framework:** clone **`JeffersonLab/clas12-coda`** (its `src/` has `evio-4.3`, `et-14.0`, `ipc`, `codautil`, `rol` — and a `dac/` that is this project's upstream). Point `$CODA` at it and build the libs. `jvme` is a separate repo (only `coda_roc` needs it, for real VME hardware).
- **Prebuilt binaries** exist under `Linux_x86_64_RHEL9/bin/` etc., but they are **git-ignored** ([.gitignore](.gitignore)) and the CODA-component ones (`coda_sro`, `coda_roc`) fail `ldd` here (missing `libmysqlclient`, `libactivemq-cpp`, `libapr-1`, `libXm`). `srobuild`/`srodump` are more self-contained but still linked against CODA `.a` at build time.
- **Recommended salvage strategy:** don't fight the framework. Lift the pure decode/reconstruction logic (§1-3) into a standalone `gcc` tool per §4. Only `sroLib.h`'s structs/tables and ~a few hundred lines of `sroLib.c` are actually needed; the rest is CODA plumbing.

---

## 6. Gotchas / landmines

- **Many `.c_1`, `.c_33`, `_old`, `_save`, `~` files are manual backups** (git-ignored). The live files are `sroLib.c`, `coda_sro.c`, `coda_roc.c`, `srobuf.c`, `circbuf.c`, `srobuild.c`, `srodump.c`.
- `sroEventBuilder` uses **large stack arrays** (`ecadcs[NARRAY][6][2][3][36]` etc.); `srobuild` bumps the stack rlimit to 64 MB ([srobuild.c:60-75](main/srobuild.c)). Any standalone port must do the same or heap-allocate.
- `sroEventBuilder` calls `exit()` on format surprises (timestamp mismatch, `ibin>=NARRAY`, unknown module_id) — [sroLib.c:931-932, 985-987](dac.s/sroLib.c). Robust salvage should replace these with error returns.
- Hard-coded, run-specific constants to parameterize: the pass-2 multiplicity thresholds, `HIT_THRESHOLD`/`STRIP_THRESHOLD`, the `rocid 84→11` hack, and all translation tables (they encode a specific CLAS12 cabling).
- `TICKS_PER_BIN` mixes 4 ns (FADC) and 32 ns (DCRB) hit-time units — DCRB times are multiplied by 8 to normalize ([sroLib.c:952](dac.s/sroLib.c)). Preserve this when refactoring.
- Endianness: CODA `read_socket`/`evRead` swap; a `fread`-based standalone tool must handle byte order explicitly (check the magic word).

---

## 7. Suggested order of attack

1. **Get one real raw file**, `od` it, confirm §1a layout (cMsg words? endianness? magic present?).
2. **Goal 1:** write/port a record parser + `sroGetSet`-style stream decoder; validate against [vme.txt](vme.txt)/[vtp.txt](vtp.txt) and `srodump` output.
3. **Aggregation:** port the `sro_fb_thread` k-way frame merge (§4) → produce §1b buffers.
4. **Goal 2:** run `sroEventBuilder` pass-1/2 logic; re-derive the coincidence thresholds against known events.
5. **Goal 3:** validate calorimeter translation (sector/layer/strip sums) against expected detector geometry; parameterize the tables.

Keep the CODA framework at arm's length: the value is in `sroLib.c` + `sroLib.h`, not the run-control machinery.
