# Deck measurement provenance

## Stock-library scan of the SRO file (slide "The library today")

Measured 2026-08-29 on this machine (the same NVMe + data as the prior
project's numbers). Program: bench_scan.cpp (this directory) — stock
`EvioReader` + `parseNextEvent` full-tree parse, single thread, consuming
tag sums so the parse cannot be elided. Built against evio @ 2c18236f
(main), cmake RelWithDebInfo.

```
./bench_scan /data/sro_boyarinov_data_2026/sro_000791.evio.00000 20000
events=20000 bytes=3581835700 wall_s=3.14 MB/s=1140    (first pass)
events=20000 bytes=3581835700 wall_s=2.27 MB/s=1581    (hot page cache)
```

Quoted on the slide as ~1.6 GB/s (hot, v4 block path — the SRO files carry
v4 headers; the evio6 record path is measured properly in PHASE2). Ceilings
for comparison from the prior project's dd measurements: 3.0 GB/s cold
buffered read, 15.5 GB/s hot page cache.

Caveat carried on the slide: ~180 KB single-bank events are the friendliest
possible profile for a DOM parser — per-event costs are diluted; the
small-event profile (typical physics DAQ) is unmeasured until PHASE2.
