#!/bin/bash
# Run one measured performance try of the evio6_file chain and record it in
# space/perf/history.csv. This is the standard way to run optimization tries -
# every run through this script lands in the history and in the tries plot.
#
# Usage: run_perf.sh <label> "<notes>" [extra -P jana params...] -- <input files...>
# Example:
#   run_perf.sh p1-baseline-full "phase1 naive baseline, full file" -- /data/.../sro_000791.evio.00000
#   run_perf.sh mmap-reader "mmap instead of fread" -Pjana:nevents=500 -- <file>
#
# Output root file goes to /data/evio-optim/perf/<label>.root
# Log goes to /work/space/logs/perf/<label>.log

set -e -u

LABEL="$1"; NOTES="$2"; shift 2
EXTRA_PARAMS=()
while [[ "$1" != "--" ]]; do EXTRA_PARAMS+=("$1"); shift; done
shift # the --
INPUTS=("$@")

OUT_ROOT="/data/evio-optim/perf/${LABEL}.root"
LOG="/work/space/logs/perf/${LABEL}.log"
mkdir -p /data/evio-optim/perf /work/space/logs/perf

export LD_LIBRARY_PATH="/data/evio-optim/build/install/lib:/app/jana2/lib:${LD_LIBRARY_PATH:-}"
export JANA_PLUGIN_PATH="/data/evio-optim/build/install/plugins"

THREADS=1
for p in ${EXTRA_PARAMS[@]+"${EXTRA_PARAMS[@]}"}; do
    [[ "$p" == -Pnthreads=* ]] && THREADS="${p#-Pnthreads=}"
done

START=$(date +%s.%N)
/data/evio-optim/build/install/bin/jana4ml4fpga \
    -Pplugins=evio6_file -Pnthreads=${THREADS} \
    -Pevio6_file:output_file="${OUT_ROOT}" \
    ${EXTRA_PARAMS[@]+"${EXTRA_PARAMS[@]}"} "${INPUTS[@]}" > "${LOG}" 2>&1
END=$(date +%s.%N)
WALL=$(echo "${END} ${START}" | awk '{print $1-$2}')

python3 /work/space/scripts/record_perf.py "${LABEL}" "${LOG}" "${WALL}" "${OUT_ROOT}" "${THREADS}" "${NOTES}" "${INPUTS[@]}"
