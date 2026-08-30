# /data hardware ceilings — measured 2026-08-30T22:59:46+00:00

Probe size: 8589934592 bytes. Every number is MB/s (1e6).
Re-measure at PHASE3 Step 0 and before final claims: disk ceilings
drift as the filesystem fills.

Mount: /dev/nvme1n1p1 size 1.9T used 458G (25%)
MemTotal:       65731876 kB

| probe | block | MB/s |
|---|---|---|
| O_DIRECT write | 64K | 963 |
| O_DIRECT read | 64K | 2197 |
| buffered write+fdatasync | 64K | 3687 |
| O_DIRECT write | 256K | 2164 |
| O_DIRECT read | 256K | 2727 |
| buffered write+fdatasync | 256K | 3506 |
| O_DIRECT write | 4M | 3550 |
| O_DIRECT read | 4M | 4474 |
| buffered write+fdatasync | 4M | 3609 |
| cold buffered read | 4M | 3035 |
| hot page-cache read | 4M | 16207 |
| memcpy (1 GiB x 8) | - | 11158 |

## p4-final annotation (2026-08-31 ~00:30, same hour as the p4-final cells)

The evening's host contention cleared: cold buffered read recovered
1.53 -> 3.04 GB/s and O_DIRECT 4M reached 4.47 (its best measure).
Final target fractions in reports/phase4_report.md use THIS table.
The evening-drift story (and the discarded contaminated runs) is
preserved in the Step 0 annotations recorded in git history of this
file and in the experiment ledger.
