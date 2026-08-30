# /data hardware ceilings — measured 2026-08-30T14:23:34+00:00

Probe size: 8589934592 bytes. Every number is MB/s (1e6).
Re-measure at PHASE3 Step 0 and before final claims: disk ceilings
drift as the filesystem fills.

Mount: /dev/nvme1n1p1 size 1.9T used 443G (24%)
MemTotal:       65731876 kB

| probe | block | MB/s |
|---|---|---|
| O_DIRECT write | 64K | 1078 |
| O_DIRECT read | 64K | 2322 |
| buffered write+fdatasync | 64K | 3784 |
| O_DIRECT write | 256K | 2393 |
| O_DIRECT read | 256K | 2826 |
| buffered write+fdatasync | 256K | 3687 |
| O_DIRECT write | 4M | 3703 |
| O_DIRECT read | 4M | 4231 |
| buffered write+fdatasync | 4M | 3655 |
| cold buffered read | 4M | 3025 |
| hot page-cache read | 4M | 19089 |
| memcpy (1 GiB x 8) | - | 12703 |
