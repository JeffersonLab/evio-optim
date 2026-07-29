# PHASE II experiment ledger (append-only, one entry per hypothesis)

Task: /work/evio6-phase2.md. Workload locked: sro_000791.evio.00000,
finder=coincidence bin_ticks=8 min_hits=6 hot_channels.csv; quick runs 500 blocks
hot cache, confirmation on full file. Bypass mode excluded.

## Done criterion & SSD ceiling (measured 2026-07-25, dd O_DIRECT 8 GB)

- /data = xfs on /dev/nvme1n1p1. Sequential read: **4.4 GB/s** @4MiB blocks
  (2.8 GB/s @256KiB, 2.3 GB/s @64KiB). Sequential write: **3.7 GB/s** @4MiB.
  Hot page-cache read (dd, no O_DIRECT): 15.5 GB/s.
- Chain baseline 95.4 MB/s = 2.2% of the SSD read ceiling. Phase done when
  chain throughput is a good fraction of SSD I/O throughput.

## Correctness reference (gate for every experiment)

/data/evio-optim/phase2/reference_500blk.root — current Phase-I code, 500 blocks,
filtered. 235 frames (frame_table_sha 1c861728d82d8902), 2 064 003 fadc_hits
(sha db8c3b4b07c4186d), 6 530 147 dcrb_hits (sha 7fd294c55f0ad40a).
Gate: `uv run python scripts/verify_output.py <ref> <candidate>` — exit 0 required.
Gate self-test passed vs independent run comp2-full-filtered.root (IDENTICAL).

## Baselines (perf/history.csv)

- `p2-coincfilter-full00000`: full file 163 s, **95.4 MB/s**, 533 frames scanned/s, 1T.
- `p2-ref-500blk`: 500 blocks 10.9 s, 90.6 MB/s (run-to-run ref for quick tries).
- Load split (comp2-*): parser+unfold+finder 91%, I/O 7%, RNTuple 2%.

---

## Experiments

### v1 lazy-parse — parser+unfold subsystem — 2026-07-25

**Hypothesis.** The finder consumes only ECAL FADC hits (rocids 7/25), but the
parser decodes every payload of every frame: DCRB bitmask expansion (27.7k
hits/frame = 74% of all hits) plus the rocid-29/84 FADC firehose (91% of FADC
hits), for the 95.7% of frames the finder rejects. Change: parse walks bank
structure and decodes ONLY ECAL ROC banks; every non-ECAL ROC bank is recorded
as a deferred word range; when the finder selects a frame the unfolder decodes
that frame's deferred banks into per-child vectors. Decoded hit volume drops to
~ECAL share + 4.3% of the rest ≈ 6-8% of today's. With parse+unfold at 9.5 s of
the 10.9 s / 500 blocks, expect parse → ~1.5-2.5 s, chain ≥ 2.5× (to ~250+ MB/s).
Within-frame hit ORDER changes (ECAL first, then deferred ROCs) — allowed, the
gate is order-insensitive by design; counts and values must be identical.

**Verdict: ACCEPTED.** Gate IDENTICAL (235 frames, same hit shas). 500 blocks:
10.9 s -> 3.3 s, 90.6 -> 296 MB/s (3.3x). Full file: 163 s -> 45.4 s,
95.4 -> **342.5 MB/s** (3.6x); same 3890 frames, same hit totals (34 349 644
fadc / 108 747 620 dcrb) as the eager run. Parse+unfold component collapsed
9.5 s -> 0.5 s (19x, better than hypothesized - skipping the stream-info walk of
deferred ROCs helps beyond the decode itself). New profile (comp2-*, 3.4 s /
500 blocks): **RNTuple write 2.2 s (65%)**, I/O 0.7 s (21%), parse 0.5 s (15%).
Production param set now includes `-Pevio6_file:lazy_parse=1` (default stays
false so bypass/eager diagnostics are unchanged; DECISIONS #23 updated).
Next subsystem by profile: the writer (per-hit Fill of ~143 M hits/file).
Commit: autoresearch/v1_lazy-parse (jana4ml4fpga).

### v2 writer-compression — RNTuple writer subsystem — 2026-07-25

**Hypothesis.** Writer is now 2.2 s / 500 blocks (65%) for 8.56 M hit Fills
(~257 ns/fill). Uncompressed hit volume is ~122 MB / 500 blocks; the default
RNTuple compression (zstd) should account for ~0.4-0.5 s of that at typical
zstd throughput. Change: expose `evio6_file:compression` (ROOT scheme; -1 =
ROOT default) and run with 0 (none) and 501 (zstd-1). Expected: writer
2.2 -> ~1.7-1.8 s, chain 3.4 -> ~3.0 s (~10-15%, to ~330 MB/s on 500 blocks).
Output size grows (~248 -> ~550 MB full file) - irrelevant against the 3.7 GB/s
write ceiling; compression is transparent to ROOT readers so downstream tools
see identical data.

**Verdict: ACCEPTED (compression=501, zstd-1).** Gate IDENTICAL for both
variants. 500 blocks: none 2.8 s / 347.8 MB/s, zstd-1 2.8 s / 356.7 MB/s vs
3.3 s / 296 MB/s after v1 (~17%). zstd-1 chosen: same speed as uncompressed but
16 MB output vs 117 MB (ROOT default gave 15 MB - the default zstd level buys
~nothing in size here and costs ~0.5 s / 500 blocks). Full file: 342.5 ->
**416.8 MB/s** (37.3 s). Production params += `-Pevio6_file:compression=501`.
New comp2 profile (2.8 s / 500 blocks): writer 1.6 s (57%), I/O 0.7 s (25%),
parse 0.5 s (18%) - writer still first target; remaining cost is per-hit Fill
machinery, not compression.
Commit: autoresearch/v2_writer-compression (jana4ml4fpga).

### v3 mmap-reader — reader (file I/O) subsystem — 2026-07-25

**Hypothesis.** Reader costs 0.7 s / 500 blocks hot-cache (25%) = fread's
kernel->user memcpy at ~1.5 GB/s plus body-buffer allocation churn. mmap the
input file (MADV_SEQUENTIAL), hand the parser pointers into the mapping, and
let blocks keep the mapping alive via shared_ptr instead of owning copied
body words (lazy mode needs raw bank ranges for deferred decode, so zero-copy
requires the mapping to outlive the block). Expected: I/O component 0.7 ->
~0.15-0.25 s (page-fault walk only), chain 2.8 -> ~2.3 s / 500 blocks (~+20%,
to ~430 MB/s). Writer floor + schema question parked in phase2_QUESTIONS.md Q1.

**Verdict: REJECTED (premise falsified) + methodology fix.** Gate IDENTICAL but
2.8 s / 350 MB/s = no change vs v2 (356.7). Isolation with a corrected loader
env showed why: process startup/shutdown (JANA + ROOT dlopen) is a constant
**0.65 s**, and hot-cache fread of 500 blocks adds only ~0.03 s (page cache
reads at 15.5 GB/s per dd - the "1.5 GB/s" figure was wrong). The comp2
"file I/O 0.7 s" bar was ~95% startup, so there was never an I/O copy to
eliminate. TRUE processing split / 500 blocks: **writer 1.6 s (74%),
parse+finder 0.55 s (26%), I/O ~0.06 s (3%)**; startup is 2% of a full-file
run. Reader subsystem is DONE single-thread. mmap code reverted (diff kept in
space/patches/v3-mmap-reader.patch - re-evaluate for the multithread/cold-cache
track); no commit. Component plots relabeled startup+I/O.

### v4 pipeline-overlap — JANA topology/threading subsystem — 2026-07-25

**Hypothesis.** Opening the multithread track (reader done; writer at its
flat-schema floor pending Q1). Processing is source-arrow work (read + lazy
parse + finder feed, ~0.6 s) and a serial writer tap (1.6 s). With nthreads=2
JANA pipelines the arrows: expected wall ~= startup + max(parse, writer) =
0.65 + ~1.7 = ~2.35 s vs 2.8 s (~+20%, to ~420 MB/s on 500 blocks). No code
change - pure -Pnthreads sweep (2, 4); thread count recorded per history row.
Unfold/deferred decode stays on the unfold arrow, writer stays sequential, so
no correctness risk; gate still applies.

**Verdict: ACCEPTED (no code change; production params += -Pnthreads=4).**
Gate IDENTICAL at nthreads=2 and 4. 500 blocks: 2.8 -> 2.3 s (nthreads=2,
429 MB/s) -> 2.2 s (nthreads=4, 437.9 MB/s) = startup + serial-writer floor.
Full file: 416.8 -> **580.0 MB/s** (26.8 s = almost exactly the writer's
~26.5 s serial cost - the pipeline now fully hides read+parse behind the
writer). 13% of the SSD read ceiling. Next: the serial writer itself -
parallel fill contexts (v5), then parallel parse (v6).

### v5 parallel-writer — RNTuple writer subsystem — 2026-07-25

**Hypothesis.** After v4 the wall IS the serial writer (26.5 s full file).
Switch SroRNTupleWriter from ProcessSequential to ProcessParallel with
RNTupleParallelWriter: per-thread RNTupleFillContext + REntry per table,
FillNoFlush on the hot path, FlushColumns (compression) outside the lock and
FlushCluster under a global file mutex (three writers share one TFile which is
not thread-safe). Same file layout, same schema; entry order becomes
cluster-interleaved - allowed, the gate orders by frame_number and hashes
order-insensitively. Expected: writer scales ~linearly until the serial source
(read + lazy parse, ~9.5 s full file) becomes the wall: full file ~26.8 ->
~10-12 s (~580 -> ~1300-1500 MB/s) at nthreads=8-16; 500 blocks 2.2 -> ~1.3 s.
Cluster size capped (32 MiB zipped) to bound per-context buffering across
threads x 3 tables.

**Verdict: ACCEPTED.** Gate IDENTICAL at nthreads=4 and 8. 500 blocks: 2.2 ->
1.3 s (781 MB/s; nthreads=4 already saturates - the serial source is the new
wall). Full file: 26.8 -> **9.4 s = 1658 MB/s** (2.9x; 38% of the SSD read
ceiling). Same 3890 frames / hit totals. Writer subsystem now scales with
threads; the profile inverts to: serial source (read + lazy parse ~8.8 s full
file) >> everything else. Next: v6 parallel parse (move parse out of the source
thread into the unfolder's Preprocess), then the serial deferred-decode in
Unfold if it surfaces.
Commit: autoresearch/v5_parallel-writer (jana4ml4fpga).

### v6 parallel-parse — parser/topology subsystem — 2026-07-25

**Hypothesis.** After v5 the wall is the serial source thread: fread (~0.06 s /
500 blocks hot) + lazy parse (~0.5 s) all on one thread = ~8.8 s serial on the
full file. Move the lazy parse into SroFrameUnfolder::Preprocess, which the
TimesliceMap1 arrow runs in parallel across timeslices (once per parent,
upstream of the sequential Unfold). Source keeps only the read; in lazy mode it
hands the raw body to the block (parse_pending) and the parse stats move to the
unfolder's Finish log. Expected: full file wall ~= startup + max(read ~1 s,
serial unfold incl. per-selected-frame deferred decode ~4 s, writer/N ~3.3 s)
~= ~5 s -> ~3 GB/s (~1.8x). The serial deferred decode inside Unfold likely
becomes the next wall (v7 candidate: move it to a parallel stage).

**Verdict: ACCEPTED (+6%, and it unblocks the real fix).** Gate IDENTICAL at
nthreads=8/16. 500 blocks: 1.3 s (unchanged - startup-dominated there). Full
file: 9.4 -> **8.9 s = 1752 MB/s**. The arrow table now shows the truth:
parse 22.6 s and writer 20.2 s busy-time both spread across threads, but two
serial arrows bound the wall - TimesliceUnfold 8.0 s (finder + per-selected-
frame deferred decode + child bookkeeping) and TimesliceSource 6.5 s
(0.82 ms/block: the 2 MB body vector is zero-filled by resize() then
overwritten by fread - double memory touch - plus per-block allocation).
Next: v7 move deferred decode out of the sequential Unfold into the parallel
writer stage; v8 uninitialized body buffer + reuse in the source.
Commit: autoresearch/v6_parallel-parse (jana4ml4fpga).

### v7 parallel-deferred-decode — topology subsystem — 2026-07-25

**Hypothesis.** TimesliceUnfold is the wall (8.0 s busy, sequential): it runs
the finder AND the per-selected-frame deferred decode (3890 frames x ~1.6 ms).
Move the decode downstream: Unfold emits the child with empty per-frame vectors
(finder only, ~0.9 s est.), and the writer's ProcessParallel - which runs on
the parallel PhysicsEventMap2 arrow - performs the deferred decode before
filling (single consumer per child event, so mutating the ref there is safe;
null writer does the same). Expected: unfold busy 8.0 -> ~1.5 s; wall becomes
the source (~6.5 s serial) -> full file ~7 s, ~2.2 GB/s (~+25%).

**Verdict: ACCEPTED.** Gate IDENTICAL. Full file: 8.9 -> **6.4 s = 2412 MB/s**
(+38%; 55% of the SSD read ceiling). 500 blocks: 1.3 -> 0.8 s. Unfold busy
dropped as hypothesized; the wall is now the serial TimesliceSource
(fread + per-block 2 MB vector zero-fill + allocation). v8 attacks that.
Commit: autoresearch/v7_parallel-deferred-decode (jana4ml4fpga).

### v8 mmap-reader-revisited — reader subsystem — 2026-07-25

**Hypothesis.** The wall is now the serial TimesliceSource: 0.70 ms/block =
2 MB fread copy + fresh 2 MB vector (zero-fill + page faults) per block, 5.6 s
serial on the full file. The v3 mmap reader (patch kept) eliminates copy,
allocation and memset: the source only walks headers; parse and deferred
decode read straight from the mapping, whose lifetime the blocks pin via
shared_ptr. Rejected in v3 only because startup dominated those measurements;
the topology has since changed (v5-v7). Expected: source 5.6 -> ~0.3 s; wall
becomes the parallel Map2 (~1.8 s at 16T) + startup -> full file ~2.5-3 s,
~5-6 GB/s hot-cache (above the O_DIRECT ceiling because input comes from page
cache; cold-cache runs will be device-bound).

**Verdict: ACCEPTED (production: reader=mmap, nthreads=20).** Gate IDENTICAL
(500 blk); full runs select the same 3890 frames. Source arrow 5.6 -> 0.06 s.
Full file HOT: 6.4 -> 4.4 s (nt16) -> **3.7 s = 4206 MB/s** at nt20 (96% of the
4.4 GB/s O_DIRECT ceiling). Full file COLD (fadvise DONTNEED, verified via
Cached drop): **5.1-5.2 s = ~3.0 GB/s** at nt16 and nt20 - identical to a cold
buffered dd of the same file (3.0 GB/s), i.e. the chain saturates the kernel's
buffered-read path 1:1; the residual gap to O_DIRECT is kernel readahead, not
chain compute. Cold runs are I/O-bound, hot runs compute-bound at ~4.2 GB/s.
Phase done-criterion reached: 31x (cold) / 44x (hot) over the 95.4 MB/s
phase-1 baseline.
Commit: autoresearch/v8_mmap-reader (jana4ml4fpga).
