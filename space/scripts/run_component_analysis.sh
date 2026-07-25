#!/bin/bash
# Per-component performance analysis of the evio6_file chain.
#
# Strategy: three differential 500-block runs on the same input (page-cache hot,
# so I/O differences are CPU-side only) -
#   comp-io-only      reader only (parse off, null writer) -> file I/O cost
#   comp-parse-null   reader + parser + unfolder + null writer -> + decode cost
#   comp-full-rntuple whole chain -> + RNTuple write cost
# plus one run with the JANA2 janarate profiler plugin (rate-vs-time tree) and
# JANA's built-in per-arrow latency table (printed in every log, extracted with
# scripts/arrow_stats.py).
#
# Run AFTER any long measurement is finished - tries must not compete for the disk.

set -e -u
cd /work/space
FILE=/data/sro_boyarinov_data_2026/sro_000791.evio.00000
N=-Pjana:nevents=500

bash scripts/run_perf.sh comp-io-only      "component: reader only (parse off, null writer), 500 blocks hot cache" ${N} -Pevio6_file:parse=0 -Pevio6_file:writer=null -- ${FILE}
bash scripts/run_perf.sh comp-parse-null   "component: parse + unfold + null writer, 500 blocks hot cache"        ${N} -Pevio6_file:writer=null -- ${FILE}
bash scripts/run_perf.sh comp-full-rntuple "component: full chain with RNTuple write, 500 blocks hot cache"       ${N} -- ${FILE}

# janarate: instantaneous + integrated rate tree (janarate.root) for rate-vs-time
cd /data/evio-optim/perf
export LD_LIBRARY_PATH="/data/evio-optim/build/install/lib:/app/jana2/lib:${LD_LIBRARY_PATH:-}"
export JANA_PLUGIN_PATH="/data/evio-optim/build/install/plugins:/app/jana2/lib/JANA/plugins"
/data/evio-optim/build/install/bin/jana4ml4fpga -Pplugins=evio6_file,janarate ${N} -Pnthreads=1 \
    -Pevio6_file:output_file=/data/evio-optim/perf/janarate_run.root ${FILE} \
    > /work/space/logs/perf/comp-janarate.log 2>&1
echo "janarate tree: /data/evio-optim/perf/janarate.root"

echo; echo "=== per-arrow tables ==="
python3 /work/space/scripts/arrow_stats.py /work/space/logs/perf/comp-full-rntuple.log /work/space/logs/perf/comp-parse-null.log
