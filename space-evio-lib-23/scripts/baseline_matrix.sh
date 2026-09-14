#!/usr/bin/env bash
# The PHASE2 baseline matrix: every bench x supported workload cell.
# Runs cells sequentially (nothing else may run beside a timed cell);
# each cell appends one history.csv row. ~45-60 min total.
set -eu
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LABEL=${1:-baseline}

QUICK_U="w-sro-quick w-small-quick"
ALL="w-sro-full w-sro-full-lz4 w-sro-quick w-sro-quick-lz4 w-small-full w-small-full-lz4 w-small-quick w-small-quick-lz4"
FULL="w-sro-full w-sro-full-lz4 w-small-full w-small-full-lz4"
UNCOMP="w-sro-full w-sro-quick w-small-full w-small-quick"
FULL_UNCOMP="w-sro-full w-small-full"

# Read benches: hot everywhere, cold on the full workloads.
for w in $ALL; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_raw   --workload $w --cache hot
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_parse --workload $w --cache hot
done
for w in $FULL; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_raw   --workload $w --cache cold
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_parse --workload $w --cache cold
done
# Compact scan: uncompressed only (structure walk), cold on full sets.
for w in $UNCOMP; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_compact --workload $w --cache hot
done
for w in $FULL_UNCOMP; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_compact --workload $w --cache cold
done
# MT read points on the quick uncompressed sets.
for w in $QUICK_U; do
    for t in 2 4; do
        bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_raw   --workload $w --cache hot --threads $t
        bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_parse --workload $w --cache hot --threads $t
    done
done
# Digest overhead: one digest-off series per read bench (quick sets).
for w in $QUICK_U; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_raw     --workload $w --cache hot --no-digest --notes digest-off
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_parse   --workload $w --cache hot --no-digest --notes digest-off
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench read_compact --workload $w --cache hot --no-digest --notes digest-off
done

# Write benches: quick sets cycled to the full workloads' logical size.
declare -A TARGET=( [w-sro-quick]=15549210152 [w-small-quick]=4009000000 )
for w in $QUICK_U; do
    tb=${TARGET[$w]}
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --threads 0 --codec none --target-bytes $tb
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --threads 0 --codec lz4  --target-bytes $tb
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --threads 1 --codec none --target-bytes $tb
    for t in 1 2 4; do
        bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --threads $t --codec lz4 --target-bytes $tb
        bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --writer mt --threads $t --codec lz4 --target-bytes $tb
    done
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench write --workload $w --threads 0 --codec none --target buffer --target-bytes $tb
done

# Copy: quick sets both codecs, full uncompressed once.
for w in $QUICK_U; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench copy --workload $w --codec none
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench copy --workload $w --codec lz4
done
for w in $FULL_UNCOMP; do
    bash "$DIR/run_bench.sh" cell --label "$LABEL" --reps 3 --bench copy --workload $w --codec none
done

echo "BASELINE MATRIX COMPLETE"
