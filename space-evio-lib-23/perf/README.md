# PHASE2 performance instrument — run protocol

The measurement half of the program: fixed workloads, five benchmark
executables, one cell runner, recorded baselines. PHASE3's optimization
loop lives inside this instrument and may not move any part of it
silently (perf/FREEZE.manifest, verified by every run).

## Verdict metrics — fixed here, once

- Write benches are judged on **logical MB/s** (bytes_logical / wall).
  On-disk bytes and compression ratio are diagnostics.
- Compressed reads are judged on **decompressed MB/s** (bytes_logical is
  the uncompressed event-region byte count).
- bench_read_compact is judged on **logical bytes spanned** — the scan
  does not touch most payload bytes; its MB/s is a structure-walk rate,
  not an IO rate.
- Startup (total_s − wall_s, plus one recorded empty-input run per
  bench) is reported separately and never subtracted silently.

## The benches (evio repo, src/bench/, -DMAKE_BENCH=1)

| bench | path measured | digest flavor |
|---|---|---|
| bench_read_parse | EvioReader sequential full-tree parse | parse: per event index+len, then tree walk (tag/num/type/len + leaf raw bytes) |
| bench_read_raw | hipo Reader record-level event delivery | raw: per event index+len+raw bytes |
| bench_read_compact | EvioCompactReader node scan (mmap) | compact: per event index + node tag/num/type/len |
| bench_write | prepared in-memory set cycled through EventWriter/WriterMT | raw digest of the PREPARED INPUT (equals the quick set's raw digest) |
| bench_copy | EvioReader → EventWriter streaming pipeline | parse digest of the streamed input |

Digest rules: XXH3-64, chained (index, length) per event so an
event-boundary bug changes the digest even when the byte stream is
preserved. digest=off rows (--no-digest, for measuring digest overhead)
are barred from verdicts and quoted numbers. A digest or event-count
mismatch invalidates the run — no history row is written.

Write-side timing includes delivery: file-target regions end after
writer close AND fdatasync; buffer targets end at buffer completion and
say so. bench_write's bounded preparation (≤ --preload-cap, default
2 GiB) is untimed and named in the bench header; the bench reports
first-cycle and later-cycle throughput separately — later cycles beating
the first beyond the noise band flags the run.

## Thread topology per setting

- bench_read_* --threads N: N fully independent readers over the same
  file, each a complete pass; no shared state. The reported MB/s uses
  N × per-pass bytes over the slowest thread's wall.
- bench_write --writer ev --threads 0: single-threaded — the caller
  compresses and writes synchronously. This is the single-thread
  baseline cell of every MT series.
- bench_write --writer ev --threads N≥1: producer + N compression
  threads + 1 record-writer thread.
- bench_write --writer mt --threads N: WriterMT — producer + N
  compressors + 1 writer thread (its "1 thread" still runs 3 threads).

## Cache protocol

- hot: sync+writeback wait, one warmup pass, then a mincore residency
  probe; ≥ 95% resident required or the cell is recorded
  cache_state=partial (never "hot"). The measured fraction prints in
  the run log.
- cold: posix_fadvise DONTNEED before EVERY repeat, verified < 2%
  resident; a failed drop invalidates the repeat like a digest failure.
  Benches open and close the input per process invocation, so DONTNEED
  can act between repeats.
- Cell isolation: before each cell's setup the runner syncs and waits
  for /proc/meminfo Dirty < 500 MB; nothing else may run while a cell
  is timed. Write outputs go to /data/evio-lib/bench_out/ and are
  deleted after their checks; a write cell refuses to start with less
  than 2× the expected output free.

## Repeats and rows

Each cell: one discarded warmup invocation, then R (default 3) repeats,
each its OWN process invocation. history.csv gets ONE row per cell:
median wall, spread = (max−min)/median, MB/s, events/s, byte counts,
digest_ok, lib_git_sha, dirty_sha (sha256 of `git diff`, empty when
clean), build_flags, notes|extra. Numbers are quoted only from
history.csv rows.

## Acceptance (PHASE3 invokes before any ACCEPTED verdict)

`run_bench.sh --accept`: full sha256 workload verification, then every
accept-flagged workload is streamed through bench_copy per codec and the
output's canon CONTENT digest must equal the source's. This is distinct
from run_gate.sh --full, the correctness gate.

## Freeze

perf/FREEZE.manifest records sha256 of the bench sources, the runner,
this README, workload_manifest.yaml, ceilings.md and noise_bands.md
(hashed on every run), and each workload file's sha256+size+mtime
(size+mtime checked every run; full sha256 at freeze time, at PHASE3
Step 0 and in --accept — always before cache-state setup). The runner
refuses to run on any mismatch.

## The 10-minute experiment loop (D22)

A PHASE3 experiment iteration is `run_gate.sh --quick` (~2 min) plus
`scripts/bench_quick.sh <label>` (~4 min): 16 quick-set cells at 5
repeats. The full matrix, `--full` gate and `--accept` run only at
ACCEPT time. If an effect only exists at scale (cold-IO-only,
>4 GiB-only), the experiment measures that ONE full cell in iteration
and says so in its ledger entry — never the whole matrix. A quick-set
win inside its class band is a screen, not a verdict; the accept-time
full run is the arbiter.
