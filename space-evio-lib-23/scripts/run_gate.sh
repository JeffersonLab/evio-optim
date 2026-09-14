#!/bin/bash
# The PHASE1 correctness gate — one command, verdict against the ledger.
#
# Expected-results ledger: $SPACE/gate_expected.yaml
# (additive entries: gate_additive.yaml). See gate_compare.py for the
# comparison rules.
#
# Usage: run_gate.sh --quick | --full | --selftest | --tsan-mt
#   --quick    build + ctest + the quick harness tier; minutes.
#   --full     everything: hash-verified manifests, full harness tier.
#   --selftest planted-fault run: every fault must turn the gate red.
#   --tsan-mt  ThreadSanitizer build over the [mt] smoke set; race
#              signatures must match tsan_baseline.txt (PHASE3's MT
#              track reruns this and may add NO new signatures).
#
# Exit 0 = green (for --selftest: every fault caught); 1 = red.

set -u
SPACE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPTS=$SPACE/scripts
BUILD=/data/evio-lib/build/cpp
LOGS=/data/evio-lib/logs/phase1/gate
RESULTS=/data/evio-lib/tmp/phase1/gate_results
mkdir -p "$LOGS" "$RESULTS"

MODE=${1:---quick}
UV_RUN="uv run --with omegaconf python"

# The frozen net: refuse to run if any ruler file changed outside a
# recorded decision (item 7). Absent manifest = the net is not frozen
# yet (PHASE1 in progress) — noted, not fatal.
if [ -f "$SPACE/net_freeze.manifest" ]; then
    python3 "$SCRIPTS/net_freeze.py" verify > "$LOGS/net_freeze.log" 2>&1 \
        || { echo "GATE: NET FREEZE MISMATCH — $LOGS/net_freeze.log"; exit 1; }
else
    echo "note: net_freeze.manifest absent — net not frozen yet"
fi

build() {
    # The exact configure line every phase's gate runs share (ENVIRONMENT.md).
    cmake -S /work/evio -B "$BUILD" -DMAKE_EXAMPLES=1 -DCMAKE_BUILD_TYPE=RelWithDebInfo > "$LOGS/configure.log" 2>&1 \
        || { echo "GATE: configure failed — $LOGS/configure.log"; exit 1; }
    cmake --build "$BUILD" -j 22 > "$LOGS/build.log" 2>&1 \
        || { echo "GATE: build failed — $LOGS/build.log"; exit 1; }
}

run_ctest() {
    ( cd "$RESULTS" && ctest --test-dir "$BUILD" --output-junit "$RESULTS/ctest.xml" > "$LOGS/ctest.log" 2>&1 )
    # ctest exits non-zero on test failure; the ledger decides what that means.
    python3 "$SCRIPTS/ctest_collect.py" "$RESULTS/ctest.xml" "$RESULTS/ctest.tsv" > /dev/null
}

run_harness() { # $1 = tier
    $UV_RUN "$SCRIPTS/cross_check.py" --tier "$1" --out "$RESULTS/harness.tsv" > "$LOGS/harness.log" 2>&1 \
        || { echo "GATE: harness crashed — $LOGS/harness.log"; exit 1; }
}

run_lint() {
    # Framing lint over the golden evio files (buffer dumps have no file
    # framing; v1-3 comes back as a scoped SKIP).
    ( cd /data/evio-lib/golden/cases && \
      python3 "$SCRIPTS/lint_framing.py" cpp/*.evio java/*.evio java/split_le_1.evio.* v13_legacy.evio \
          --out "$RESULTS/lint.tsv" > /dev/null 2> "$LOGS/lint.log" ) \
        || { echo "GATE: lint crashed — $LOGS/lint.log"; exit 1; }
    # Freshly written write-equivalence outputs (created by the harness).
    ( cd /data/evio-lib/tmp/phase1/write_matrix && \
      python3 "$SCRIPTS/lint_framing.py" wm_*.evio \
          --out "$RESULTS/lint_wm.tsv" > /dev/null 2>> "$LOGS/lint.log" ) \
        || { echo "GATE: write-matrix lint crashed — $LOGS/lint.log"; exit 1; }
}

compare() { # $1 = tier
    python3 "$SCRIPTS/gate_compare.py" --tier "$1" "$RESULTS/ctest.tsv" "$RESULTS/harness.tsv" "$RESULTS/lint.tsv" "$RESULTS/lint_wm.tsv" | tee "$LOGS/compare.log"
    return "${PIPESTATUS[0]}"
}

case "$MODE" in
--quick)
    build
    python3 "$SCRIPTS/verify_manifests.py" --quick > "$LOGS/manifests.log" 2>&1 \
        || { echo "GATE: manifest check failed — $LOGS/manifests.log"; exit 1; }
    run_ctest
    run_harness quick
    run_lint
    if compare quick; then echo "GATE (--quick): GREEN"; else echo "GATE (--quick): RED"; exit 1; fi
    ;;
--full)
    build
    python3 "$SCRIPTS/verify_manifests.py" --hash > "$LOGS/manifests.log" 2>&1 \
        || { echo "GATE: manifest hash check failed — $LOGS/manifests.log"; exit 1; }
    run_ctest
    run_harness full
    run_lint
    if compare full; then echo "GATE (--full): GREEN"; else echo "GATE (--full): RED"; exit 1; fi
    ;;
--selftest)
    build
    bash "$SCRIPTS/gate_selftest/run_selftest.sh"
    exit $?
    ;;
--tsan-mt)
    TSAN_BUILD=/data/evio-lib/build/tsan
    cmake -S /work/evio -B "$TSAN_BUILD" -DMAKE_EXAMPLES=1 -DCMAKE_BUILD_TYPE=RelWithDebInfo \
        -DCMAKE_CXX_FLAGS="-fsanitize=thread -fno-omit-frame-pointer" \
        -DCMAKE_C_FLAGS="-fsanitize=thread -fno-omit-frame-pointer" \
        -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=thread" > "$LOGS/tsan_configure.log" 2>&1 \
        || { echo "GATE (--tsan-mt): configure failed — $LOGS/tsan_configure.log"; exit 1; }
    cmake --build "$TSAN_BUILD" -j 22 --target evio_catch_tests > "$LOGS/tsan_build.log" 2>&1 \
        || { echo "GATE (--tsan-mt): build failed — $LOGS/tsan_build.log"; exit 1; }
    EVIO_TEST_SCRATCH=/data/evio-lib/tmp/phase1/tsan_scratch \
        TSAN_OPTIONS="halt_on_error=0 history_size=7" \
        "$TSAN_BUILD/bin/evio_catch_tests" "[mt]" --rng-seed 1 > "$LOGS/tsan_mt.log" 2>&1
    tsan_rc=$?
    python3 "$SCRIPTS/tsan_signatures.py" "$LOGS/tsan_mt.log" > "$RESULTS/tsan_sigs.txt"
    # TSAN reports a scheduling-dependent SUBSET of races per run, so the
    # contract is "no NEW signatures": every observed signature must be
    # in the baseline; a quiet run is fine.
    if new_sigs=$(comm -13 <(sort "$SPACE/tsan_baseline.txt") <(sort "$RESULTS/tsan_sigs.txt")); [ -z "$new_sigs" ]; then
        echo "GATE (--tsan-mt): no new race signatures (tests rc=$tsan_rc, $(wc -l < "$RESULTS/tsan_sigs.txt") observed, baseline $(wc -l < "$SPACE/tsan_baseline.txt"))"
    else
        echo "$new_sigs" > "$LOGS/tsan_new_sigs.log"
        echo "GATE (--tsan-mt): NEW RACE SIGNATURES — $LOGS/tsan_new_sigs.log"
        exit 1
    fi
    ;;
*)
    echo "usage: run_gate.sh --quick | --full | --selftest | --tsan-mt"; exit 2
    ;;
esac
