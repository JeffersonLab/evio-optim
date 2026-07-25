# Phase I — assessment, plan, and questions

Written 2026-07-24 before starting work. Answer the questions at the bottom; the rest is
context for why they are asked.

## Assessment of what exists

**The data (measured, not assumed).** `/data/sro_boyarinov_data_2026/sro_000791.evio.0000[0-3]`
(4 files, ~15 GB each) are **EVIO v4 files**, not raw per-stream captures:

- Block headers: 8 words, `header_length=8`, version word = 4, magic `0xc0da0100`. Little-endian.
- Each block holds 11 events; each event is one **already-aggregated SRO frame set**
  (`0xff60` bank → `0xff31` SIB → TSS with frame#/timestamp → `0xff42` AIS with 24
  ROC/stream words → per-stream Time-Slice Banks). This is exactly the §1b
  "aggregated set" format from `dac/SALVAGE_GUIDE.md`.
- Frame numbers in file 00000 step by 44 = 4 files × 11 sets/block → files were written
  round-robin per block by the event recorder. Each frame set is self-contained.

A: Sergey Boyarinov said that he maybe made a mistake in header part but even if the header is from EVIO v4, 
the spirit of the data format is EVIO6. This is the data we will work with and this means that 
we will use our own coda reader not evio 6.2.0. We use the simplest and naive implementation for that. 

**Consequence 1:** the "critical gap" in SALVAGE_GUIDE.md §4 (offline k-way merge of raw
per-stream files) **does not apply**. `coda_sro` already did the aggregation; the offline
chain starts at `sroEventBuilder`-style parsing of aggregated sets.

A: Yes, some aggregation is made. 

**Consequence 2:** the evio 6.2.0 library (submodule at /work/evio) reads v4 files through
its standard API, so the `evio6_file` plugin can use it directly — the naive baseline is
"evio library opens file, hands one event (= one frame set) buffer to the parser".

A: we write our own plugin. 

**The salvage source.** All needed decode logic is in `dac/dac.s/sroLib.{c,h}`:
aggregated-header walk (`sroEventBuilder` pass 1, sroLib.c:787-997), FADC250 hit word
unpack (q/ch/t), DCRB bitmask unpack, and the ECAL/PCAL/DCRB translation tables
(sroLib.h:323-479). CODA framework, sockets, circbuf are not needed.

A: GOOD!

**The destination.** `jana4ml4fpga` builds with CMake + FetchContent (JANA2, spdlog),
ROOT 6.38 (RNTuple API is production there), C++20, g++ 13. The CDAQfile plugin +
rawdataparser library pair is the organizational template, as the task specifies.

## Plan (pending answers)

1. **Build baseline**: build evio submodule + jana4ml4fpga in the container; log any
   system packages needed.
   A: NO, we don't use evio submodule, we write our own plugin. In the spirit of naive DAQfile. 
   BUT WE USE MODERN JANA UNFOLDER
   Moreover, JANA2 wise since we anticipate a lot of empty frames we maybe put whole evio block. Then JANA2 Unfolder will look 
   at frames for signals and form events from frames with a signal. 
   
   
2. **`evio_sro_parser` library** (src/libraries/): plain C++ structs + parser lifted from
   sroLib — walks one aggregated-set buffer → frame info + FADC hits + DCRB hits, with
   translation tables applied (slot/ch → detector/sector/layer/strip). `exit()` calls
   replaced with error returns; magic thresholds parameterized. Validated first by a
   standalone dump tool against `dac` reference dumps (vme.txt/vtp.txt) and the PDF.

   A: The problem with HDEVIO was that every event it spawns a lot of small objects and then performance dies at deletion. 
   New delete becomes costly operations for such thing. So try to stick to less granular and more flat tables looking like data. 
   Look at particular data and decide. 

3. **`evio6_file` plugin** (src/plugins/): JANA event source, evio-library reader,
   one JANA event = one frame set (one evio event). Single-threaded, naive, no
   optimization.
   A: again no evio-library reader. And I answered in p1 about frames/events

4. **Processing + RNTuple output** in the same plugin: flat RNTuple layout with
   relational indices — `frames` (frame_number, timestamp, n_hits, ...),
   `fadc_hits` (frame_index, roc, slot, channel, charge, time_ticks, + translated
   detector/sector/io/layer/strip), `dcrb_hits` (frame_index, sector, superlayer, layer,
   wire, time). Written with RNTupleWriter (single writer thread for now).
   A: yes, something like this. 


5. **Python analysis** (uv + OmegaConf/YAML config): read RNTuples (uproot supports
   RNTuple), produce ECAL/PCAL occupancy maps (sector × layer × strip), charge spectra,
   hit-time-in-frame distributions, hits-per-frame (most frames empty → confirm),
   written up in space/reports/ with plots in space/plots/.
   A: We are interested in ECAL only

6. **Report** phase1 results; update STATUS.md and notes as work proceeds.

## Questions

**Q1 — Scope of "processing" in Phase I.** dac's `sroEventBuilder` does (a) hit
unpacking + detector translation, and (b) coincidence/peak event finding (pass 2/3) with
hard-coded run-specific thresholds. Proposal: Phase I ports only (a) — every hit in every
frame goes to RNTuple, and analysis shows calorimeter data from the full hit stream.
Event finding (b) becomes Phase II, since its thresholds need re-derivation anyway.
OK, or do you want pass-2/3 coincidence finding in Phase I too?

A: I believe event finding must be a part of phase I. But initially we can set event finder to bypass
and then it will save everything. But we will have unfolder in the chain. 

**Q2 — Translation tables.** The sroLib tables encode a specific CLAS12 cabling
(ECAL/PCAL/DCRB, plus a `rocid 84→11` hack). Is run sro_000791 the same setup those
tables were written for, i.e. trust them as-is? If unknown: proposal is to apply them,
and let the occupancy plots judge (garbage maps ⇒ wrong tables; raw slot/channel are
kept in the RNTuple either way, so nothing is lost).

A: Must be. Will be glad to see the consistency. 

**Q3 — Detectors to keep.** Keep DCRB (drift chamber) hits alongside ECAL/PCAL in the
output? It is nearly free in the same parsing pass. Proposal: yes, but analysis report
focuses on calorimeters (the success criterion).

A: GOOD PLAN

**Q4 — Input scope.** Files were written round-robin and order does not matter for
Phase I. Proposal: the plugin accepts a list of files and reads them sequentially;
validation runs use file 00000 only, the final Phase-I analysis pass reads whatever is
needed for clear plots (likely one file is plenty — ~2750 blocks × 11 frames). OK?

A: YES. And don't run on all files, you just need as much as to test. 

**Q5 — evio API flavor.** The evio 6.2.0 submodule offers the C API (`evOpen/evRead`)
and the C++ API (`evio::Reader`). Proposal: C++ `Reader` in the plugin, since it is the
library the future optimization phases will compare against, and it reads v4 files.
Any reason to prefer the C API (e.g. closer to what CDAQfile/HDEVIO does)?

A: We don't use evio submodule for now

**Q6 — Spec precedence.** Where dac code, its annotated dumps (a.txt/vme.txt/vtp.txt),
and JLAB_SRO_DataFormat.pdf disagree, proposal: the real bytes of sro_000791 decide,
with the PDF as tie-breaker over dac code (dac may predate format tweaks). OK?

A: real bytes decide

**Q7 — Anything known-broken?** Any known issues with this run's data (dead channels,
corrupt files, partial last block) or with the jana4ml4fpga build in this image that
would save time to know up front?

No. The data is from CLAS12 ECAL with DC. No one knows if this is from beam or just cosmics

---

# Refined plan (v2, after answers above)

Changes from v1: evio submodule dropped entirely (own naive reader); JANA2
timeslice→event topology with `JEventUnfolder`; parser outputs flat tables, no per-hit
heap objects (the HDEVIO delete-storm lesson); event finder is in Phase I with a bypass
mode as default; analysis focuses on ECAL.

Verified: jana4ml4fpga pins JANA2 master @ v2026.03.00 (`f815961e`), which has
`JEventLevel::Timeslice` + `JEventUnfolder`. No dependency bump needed.

## Chain

```
evio6_file source (Timeslice level)          one timeslice = one evio block (11 frame sets)
  └─ naive reader: fread 8-word header, magic/endian check, fread body
     → EvioBlockBuffer { std::vector<uint32_t> words; block metadata }   (one allocation)
evio_sro_parser (src/libraries/, plain functions + POD structs)
  → SroBlockData: flat vectors
      frames[]    {frame_number, ts_low, ts_high, word_offset, n_fadc, n_dcrb}
      fadc_hits[] {frame_idx, roc, slot, channel, charge, time_ticks,
                   detector, sector, io, layer, strip}   (translation applied)
      dcrb_hits[] {frame_idx, sector, superlayer, layer, wire, time}
JEventUnfolder (in the same evio6_file plugin)
  bypass mode (Phase-I default): every frame → one physics event with its hit slices
  finder mode (knob):  per-frame/time-bin ECAL signal test → event windows
RNTuple writer (JEventProcessor, physics-event level, single-threaded)
  → /data/evio-optim/phase1/…rntuple.root : frames / fadc_hits / dcrb_hits tables,
    linked by frame index (events table added when finder mode is exercised)
Python analysis (uv, OmegaConf+YAML: process → store → analysis)
  → ECAL occupancy (sector × layer × strip), charge spectra, hit-time-in-frame,
    hits-per-frame emptiness. DCRB stored but only sanity-checked.
```

## Milestones

- **M1 parser correct**: standalone `sro_dump` CLI (uses evio_sro_parser, no JANA)
  decodes the first blocks of file 00000; frame numbers, set lengths, and a few
  hand-decoded FADC hit words cross-checked against the raw bytes and the PDF.
- **M2 chain runs**: source → unfolder(bypass) → RNTuple on a limited number of blocks
  of file 00000 (knob, ~500 blocks ≈ 5500 frames); files readable from Python.
- **M3 analysis + report**: ECAL plots show detector structure; Phase-I report in
  space/reports/; finder mode exercised once with data-derived thresholds if M3 leaves
  budget.

## Remaining questions (defaults will be used unless you object)

**Q8 — Timeslice unit.** Default per your P1 answer: one JANA timeslice = one evio
block (11 frame sets), so empty frames cost almost nothing at the source level; the
unfolder does the frame-level work. Config knob `evio6_file:sets_per_timeslice` kept in
case one-frame-per-timeslice is wanted later.

**Q9 — Finder-mode signal definition.** dac's pass-2 coincidence (PCAL U/V/W>30,
ECALinner>300, ≥6 DCRB superlayers) is run-specific and PCAL-centric. Default for the
Phase-I finder mode: per-time-bin **ECAL total charge / hit multiplicity above a
threshold derived from the data itself** (histogram first, then set knobs). The dac
triple-coincidence is not ported.

**Q10 — Empty frames in output.** In bypass mode every frame gets a `frames`-table row
(hits tables stay empty). Default: yes — cheap, and quantifies the "most frames are
empty" claim.

---

# Round 3 — after probing the real data (2026-07-24)

Q8-Q10 defaults stand (no objections received). Before coding, the actual bank tree of
file 00000 was probed (space/scripts/probe_sro_structure.py); full measured format is in
space/notes/data-format-observed.md. Findings that refine the plan:

- Structure confirmed: 0xff60 set → 0xff31 SIB (frame#, ts) → 24 ROC banks
  (12 rocids × streams 33/34) → 0xff30 stream info → payload banks.
- The stream payload map (u16 words) carries `module_id` per payload:
  0 = FADC250 (1-word hits), 1 = DCRB (2-word hits). The parser dispatches on it —
  no hardcoded ROC→detector-type list.
- AIS is degenerate (all 24 words identical) — aggregator bug. Parser ignores AIS and
  enumerates ROC banks directly.
- ROCs: ECAL 7/25 (16 FADC payloads), PCAL 9/27 (12 payloads), DC 44-46/53-55
  (regions 1-3), i.e. CLAS12 sectors 2 and 5 (1-based) — plus rocids 29 and 84, see Q11.
- Timestamps advance 65536 ticks/frame; frame numbers step 4 per file (round-robin at
  frame granularity, not block).
- "Most frames empty" is false at the byte level: every set carries ~45k words. The
  emptiness question becomes "how many frames have real signal above noise" — the
  finder/analysis will answer it.

## Questions (round 3)

**Q11 — What are FADC rocids 29 and 84?** Both have the exact PCAL-like payload pattern
(12 boards: 1-9,11,13,15) and module_id=0. dac effectively DROPS both: 29 is in no
translation table, and the `84→11` "hpsrun hack" remaps to an index that is -1 in every
table. Hypothesis: they are each sector's second ECAL FADC crate (ECAL needs ~27 boards
= 16 in roc 7/25 + 12 in roc 29/84; PCAL needs exactly 12 = rocs 9/27). If you know the
cabling, say so. Default: parse and store their hits with detector=UNKNOWN (raw
roc/slot/channel kept), and let occupancy correlations vs known ECAL/PCAL decide; note
that if the hypothesis is right, dac-derived ECAL plots miss ~4/9 of ECAL channels
until the second-crate translation table is obtained or reverse-engineered.

A: I don't know the answer. And this is not the data we will use in the end. In the end we will have our own ECAL prototype. 
Do whatever so we can test things on HallB data before we get our data. 

**Q12 — Setup confirmation.** Data shows CLAS12 sectors 2 and 5 (1-based) instrumented:
ECAL + PCAL + DC regions 1-3 each. Does that match what you expect for this test stand?
A: Something like this, yes

**Q13 — Time units for plots.** Assume 1 ns timestamp ticks (⇒ 65.536 µs frames,
matching the stated 64-65 µs) and 4 ns FADC hit-time ticks (14-bit field spans exactly
one frame). OK to label plots with these units? (Knob either way.)
Yep

**Q14 — Charge units.** Phase-I charge = raw FADC ADC integral, no pedestal subtraction
or gain calibration. OK?
OK

**Q15 — FYI, no answer needed.** Parser will: skip rare empty duplicate payload banks
(num=1); count-and-skip unknown module_ids; treat the frequent all-ones DCRB bitmask
words as suspect until quantified in M1 (marker/sync pattern vs real hits).
YES
