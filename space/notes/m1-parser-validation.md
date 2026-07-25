# M1: evio_sro_parser validated against raw bytes (2026-07-24)

One line: parser decodes 20 blocks / 220 frames with zero structure errors; FADC decode
verified bit-exact against independent python decode; rocids 29/84 are 20x hotter than
known ECAL/PCAL crates.

## What was validated
- Library: jana4ml4fpga/src/libraries/evio_sro_parser (no JANA/ROOT deps).
  Tool: `sro_dump <file> [-n blocks] [-v]` (built by repo cmake or standalone g++).
- 20 blocks of file 00000: 220 frames (numbers 0..876, step 4), 1.94M FADC hits,
  6.16M DCRB hits, structure_errors=0, untranslated_hits=0 (cabling tables cover
  every ECAL/PCAL channel seen).
- Bit-exact check: first sample hit (roc7 slot10 ch13 q=24 t=3520) reconstructed as
  word 0x1b81a018 and found at the expected byte position in the raw file.

## Findings that matter downstream
- **rocids 29/84 dominate**: ~900k hits each per 20 blocks vs ~40-50k for each known
  ECAL/PCAL rocid. 20x rate difference says they are NOT ordinary second ECAL crates
  (or they run without zero suppression). They are stored as detector=UNKNOWN;
  analysis must plot their charge spectra separately (noise pedestal vs signal shape).
- **DCRB all-ones masks: false alarm.** Only 16 of 2.2M word-pairs have all 48 bits
  set. The hex-dump suspicion was coincidence. DCRB counts are usable.
- DCRB region asymmetry: rocids 44/53 (region 1) have 4-5x the hits of regions 2/3.
- ~8.8k FADC + 28k DCRB hits per frame on average: frames are never empty at hit
  level; "empty" can only mean "no coincident signal above noise".
- empty_payload_banks=906 in 20 blocks (the num=1 zero-length duplicates) - expected.
