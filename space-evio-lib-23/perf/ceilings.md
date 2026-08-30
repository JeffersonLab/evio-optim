# /data hardware ceilings — measured 2026-08-30T20:27:18+00:00

Probe size: 8589934592 bytes. Every number is MB/s (1e6).
Re-measure at PHASE3 Step 0 and before final claims: disk ceilings
drift as the filesystem fills.

Mount: /dev/nvme1n1p1 size 1.9T used 465G (25%)
MemTotal:       65731876 kB

| probe | block | MB/s |
|---|---|---|
| O_DIRECT write | 64K | 1098 |
| O_DIRECT read | 64K | 2153 |
| buffered write+fdatasync | 64K | 3640 |
| O_DIRECT write | 256K | 2420 |
| O_DIRECT read | 256K | 2564 |
| buffered write+fdatasync | 256K | 3624 |
| O_DIRECT write | 4M | 3520 |
| O_DIRECT read | 4M | 3003 |
| buffered write+fdatasync | 4M | 3655 |
| cold buffered read | 4M | 1534 |
| hot page-cache read | 4M | 18276 |
| memcpy (1 GiB x 8) | - | 11460 |

## PHASE4 Step 0 annotations (2026-08-30 evening, T-target denominators)

- Two earlier ceiling runs this evening were DISCARDED as contaminated:
  hot page-cache read measured 1.67 GB/s because ~40 GB of benchmark
  files sat in the page cache and MGLRU evicted the streaming probe's
  own pages during the read (mincore showed ~0.67 residency after a
  full pass). After fadvise-dropping the big files, hot restored to
  18.3 GB/s. Lesson for all hot cells: check residency, and normalize
  the cache when large files have accumulated (run_bench.py already
  probes residency per cell).
- REAL drift vs the PHASE3 close: cold buffered read 2.93 -> 1.53 GB/s
  (reproduced 3x: 1.53-1.69) while O_DIRECT 4M read holds at 3.00 GB/s
  and buffered writes hold at 3.66. The single-thread kernel buffered
  read path, not the device, is today's cold bottleneck — the exact
  wall p4v1 (mmap) attacks. T1 fractions will therefore be reported
  against BOTH same-day numbers: cold buffered read (the dd number,
  per the prompt) and O_DIRECT 4M read (the device capability).
- Host load average ~1.7 from outside the container all evening;
  memcpy 11.5-12.0 GB/s (was 12.7). Shared-machine contention is part
  of every same-day pairing tonight (rule 1 protects the verdicts).
