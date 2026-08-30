#!/usr/bin/env bash
# Remaining baseline cells after the F30 fix. All write cells rerun at
# the fixed library tip (the five pre-fix write rows carry the old
# lib_git_sha and are superseded); read cells were untouched by F30.
set -eu
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
run() { bash "$DIR/run_bench.sh" cell --label baseline "$@"; }

declare -A TARGET=( [w-sro-quick]=15549210152 [w-small-quick]=4009000000 )
for w in w-sro-quick w-small-quick; do
    tb=${TARGET[$w]}
    run --bench write --workload $w --threads 0 --codec none --target-bytes $tb
    run --bench write --workload $w --threads 0 --codec lz4  --target-bytes $tb
    run --bench write --workload $w --threads 1 --codec none --target-bytes $tb
    for t in 1 2 4; do
        run --bench write --workload $w --threads $t --codec lz4 --target-bytes $tb
        run --bench write --workload $w --writer mt --threads $t --codec lz4 --target-bytes $tb
    done
    run --bench write --workload $w --threads 0 --codec none --target buffer --target-bytes $tb
done
for w in w-sro-quick w-small-quick; do
    run --bench copy --workload $w --codec none
    run --bench copy --workload $w --codec lz4
done
for w in w-sro-full w-small-full; do
    run --bench copy --workload $w --codec none
done
echo "BASELINE RESUME COMPLETE"
