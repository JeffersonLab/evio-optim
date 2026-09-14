# /data hardware ceilings — measured 2026-08-31T02:22:34+00:00

Probe size: 8589934592 bytes. Every number is MB/s (1e6).
Re-measure at PHASE3 Step 0 and before final claims: disk ceilings
drift as the filesystem fills.

Mount: /dev/nvme1n1p1 size 1.9T used 458G (25%)
MemTotal:       65731876 kB

| probe | block | MB/s |
|---|---|---|
| O_DIRECT write | 64K | 1007 |
| O_DIRECT read | 64K | 2291 |
| buffered write+fdatasync | 64K | 3640 |
| O_DIRECT write | 256K | 2278 |
| O_DIRECT read | 256K | 2744 |
| buffered write+fdatasync | 256K | 3594 |
| O_DIRECT write | 4M | 3594 |
| O_DIRECT read | 4M | 3003 |
| buffered write+fdatasync | 4M | 3146 |
| cold buffered read | 4M | 3068 |
| hot page-cache read | 4M | 18674 |
| memcpy (1 GiB x 8) | - | 12427 |
