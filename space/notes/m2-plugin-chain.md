# M2: evio6_file plugin chain runs end to end (2026-07-24)

One line: source(block=timeslice) -> unfolder(frame=event, bypass) -> RNTuple writer
verified on 50 blocks; uproot reads the output; ~90 frames/s single-thread baseline.

## How to run
```
export LD_LIBRARY_PATH=/data/evio-optim/build/install/lib:/app/jana2/lib:$LD_LIBRARY_PATH
export JANA_PLUGIN_PATH=/data/evio-optim/build/install/plugins
jana4ml4fpga -Pplugins=evio6_file -Pjana:nevents=<blocks> -Pnthreads=1 \
  -Pevio6_file:output_file=<out.root> /data/sro_boyarinov_data_2026/sro_000791.evio.00000
```
Knobs: evio6_file:finder = bypass|ecal, evio6_file:finder_min_ecal_charge.

## Verified on 50 blocks (smoke50.root, 35 MB)
- 550 timeslice frames -> 550 physics events (bypass), exit 0.
- uproot readback: frames=550, fadc_hits=4.85M, dcrb_hits=15.3M;
  sum(frames.n_fadc_hits) == fadc row count exactly.
- FADC hits by detector: UNKNOWN(roc 29/84)=4.41M, ECAL=231k, PCAL=209k.
- Baseline throughput: ~90 frames/s = ~8 blocks/s (~16 MB/s). This is the number
  future optimization phases must beat.

## Gotchas for future runs
- jana4ml4fpga needs LD_LIBRARY_PATH for libEVIO.so (repo lib) and libJANA.so.
- uv in this container: set UV_CACHE_DIR=/data/evio-optim/uv-cache
  (/myhome/.cache is not writable). Python project lives in /work/space
  (pyproject.toml; uv add already done: uproot awkward numpy matplotlib omegaconf hist).
