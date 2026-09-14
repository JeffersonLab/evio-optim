#!/usr/bin/env bash
# Thin wrapper for the benchmark cell runner; see run_bench.py --help.
# Kept as a shell entry point so the phase documents can say
# "scripts/run_bench.sh" and because the freeze manifest names it.
#   run_bench.sh cell --label L --bench read_parse --workload w-small-quick ...
#   run_bench.sh --accept            (alias for: accept)
#   run_bench.sh freeze
set -u
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ "${1:-}" = "--accept" ]; then shift; set -- accept "$@"; fi
exec python3 "$DIR/run_bench.py" "$@"
