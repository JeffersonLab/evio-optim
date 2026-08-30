#!/bin/bash
# Gate negative controls — prove the gate can go red.
#
# Each planted fault mutates a scratch copy of a golden file and runs the
# gate check that must catch it; a fault the checks accept is a selftest
# failure. Faults grow through PHASE1 (item 5); the ledger records which
# check fired per fault in the selftest log.

set -u
SPACE=/work/space-evio-lib
SCRIPTS=$SPACE/scripts
GOLDEN=/data/evio-lib/golden
SCRATCH=/data/evio-lib/tmp/phase1/selftest
UV_RUN="uv run --with omegaconf python"
mkdir -p "$SCRATCH"

fails=0
caught=0

expect_red() { # expect_red <fault-label> <check-command...>
    local label=$1; shift
    if "$@" > "$SCRATCH/$label.log" 2>&1; then
        echo "SELFTEST MISS: fault '$label' was NOT caught"
        fails=1
    else
        local fired
        fired=$(grep -m1 -oE "harness/[^ 	]+|ctest/[^ 	]+|lint/[^ 	]+" "$SCRATCH/$label.log" || echo "?")
        echo "SELFTEST OK: fault '$label' caught by $fired"
        caught=$((caught+1))
    fi
}

check_cell_fails() { # runs one harness cell on a file; succeeds only if the cell FAILs
    local kind=$1 file=$2
    $UV_RUN "$SCRIPTS/cross_check.py" --kind "$kind" --files "$file" | tee /dev/stderr | grep -q "	FAIL	" \
        && return 1 || return 0
}

# Fault 1 — payload byte flip. Two readers agree on the mutated bytes, so
# the read-equivalence cell cannot see it; the manifest-digest cell must.
# The mutator walks the v6 layout to a byte INSIDE the first event's
# payload — a trailer or header byte would be legally outside the
# content digest and prove nothing.
cp "$GOLDEN/cases/cpp/basic_le.evio" "$SCRATCH/basic_le.evio"
python3 - "$SCRATCH/basic_le.evio" <<'EOF'
import struct, sys
path = sys.argv[1]
data = bytearray(open(path, "rb").read())
fh = struct.unpack_from("<14I", data, 0)
assert fh[7] == 0xC0DA0100
rec_off = fh[2] * 4 + fh[4] + ((fh[6] + 3) & ~3)          # first record
rh = struct.unpack_from("<8I", data, rec_off)
assert rh[7] == 0xC0DA0100
events_off = rec_off + rh[2] * 4 + rh[4] + ((rh[6] + 3) & ~3)
target = events_off + 8 + 2                                # past the bank header, into payload
data[target] ^= 0xFF
open(path, "wb").write(bytes(data))
print(f"flipped payload byte at offset {target}")
EOF
expect_red "payload-byte-flip" check_cell_fails manifest-digest "$SCRATCH/basic_le.evio"

check_lint_fails() { # succeeds only if the lint FAILs on the file
    python3 "$SCRIPTS/lint_framing.py" "$1" 2>/dev/null | tee /dev/stderr | grep -q "	FAIL	" \
        && return 1 || return 0
}

# Fault 2 — framing violation the readers forgive: clear the last-record
# bit on the trailer (readers ignore it; leaf 26 forbids a file without
# it). The lint must catch what the digest comparison cannot.
cp "$GOLDEN/cases/cpp/basic_le.evio" "$SCRATCH/basic_le_frame.evio"
python3 - "$SCRATCH/basic_le_frame.evio" <<'EOF'
import struct, sys
path = sys.argv[1]
data = bytearray(open(path, "rb").read())
fh = struct.unpack_from("<14I", data, 0)
offset = fh[2] * 4 + fh[4] + ((fh[6] + 3) & ~3)
while True:
    rh = struct.unpack_from("<8I", data, offset)
    assert rh[7] == 0xC0DA0100
    if (rh[5] >> 28) & 0xF in (3, 7):                       # the trailer
        struct.pack_into("<I", data, offset + 20, rh[5] & ~(1 << 9))
        break
    offset += rh[0] * 4
open(path, "wb").write(bytes(data))
print(f"cleared last-record bit on trailer at {offset}")
EOF
expect_red "framing-last-record-bit" check_lint_fails "$SCRATCH/basic_le_frame.evio"

echo "SELFTEST: $caught faults caught, verdict $([ $fails -eq 0 ] && echo 'ALL RED AS REQUIRED' || echo 'BROKEN GATE')"
exit $fails
