#!/usr/bin/env bash
# The PHASE3 per-experiment perf loop — quick cells only, hard budget
# ~4 minutes (measured; see D22). Combined with run_gate.sh --quick
# (~2 min) an experiment iteration decides keep/kill in under 10.
# The full matrix, run_gate.sh --full and run_bench.sh --accept run
# ONLY when an experiment is being recorded ACCEPTED.
#
# Usage: bench_quick.sh <label> ["notes"]
set -eu
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LABEL=${1:?usage: bench_quick.sh <label> [notes]}
NOTES=${2:-}
run() { bash "$DIR/run_bench.sh" cell --label "$LABEL" --notes "$NOTES" "$@"; }

# Reads: both quick sets, uncompressed + lz4, hot. Tiny walls are the
# noisiest cells, so quick cells run 5 repeats instead of 3.
for w in w-sro-quick w-small-quick; do
    run --bench read_raw     --workload $w --cache hot --reps 5
    run --bench read_parse   --workload $w --cache hot --reps 5
    run --bench read_compact --workload $w --cache hot --reps 5
done
for w in w-sro-quick-lz4 w-small-quick-lz4; do
    run --bench read_raw   --workload $w --cache hot --reps 5
    run --bench read_parse --workload $w --cache hot --reps 5
done

# PHASE4 view cells: borrowed-view streaming on all four quick sets,
# scan+select on the uncompressed pair (compact tier is uncompressed-only).
for w in w-sro-quick w-small-quick w-sro-quick-lz4 w-small-quick-lz4; do
    run --bench read_view --workload $w --cache hot --reps 5
done
for w in w-sro-quick w-small-quick; do
    run --bench scan_select --workload $w --cache hot --reps 5
done

# Writes: one uncompressed + one lz4 point per profile, single cycle
# (target-bytes defaults to the preloaded quick set), plus copy.
for w in w-sro-quick w-small-quick; do
    run --bench write --workload $w --threads 0 --codec none --reps 5
    run --bench write --workload $w --threads 2 --codec lz4  --reps 5
    run --bench copy  --workload $w --codec none --reps 5
done

echo "QUICK LOOP COMPLETE for label=$LABEL"
