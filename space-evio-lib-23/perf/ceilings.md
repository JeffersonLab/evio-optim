# /data hardware ceilings — measured 2026-08-30T17:19:18+00:00

Probe size: 8589934592 bytes. Every number is MB/s (1e6).
Re-measure at PHASE3 Step 0 and before final claims: disk ceilings
drift as the filesystem fills.

Mount: /dev/nvme1n1p1 size 1.9T used 452G (25%)
MemTotal:       65731876 kB

| probe | block | MB/s |
|---|---|---|
| O_DIRECT write | 64K | 992 |
| O_DIRECT read | 64K | 2164 |
| buffered write+fdatasync | 64K | 3687 |
| O_DIRECT write | 256K | 2272 |
| O_DIRECT read | 256K | 2701 |
| buffered write+fdatasync | 256K | 3520 |
| O_DIRECT write | 4M | 3671 |
| O_DIRECT read | 4M | 2993 |
| buffered write+fdatasync | 4M | 3671 |
| cold buffered read | 4M | 2932 |
| hot page-cache read | 4M | 19089 |
| memcpy (1 GiB x 8) | - | 11768 |
