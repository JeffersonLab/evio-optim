#!/bin/bash
# Gate negative controls — prove the gate can go red.
#
# Each planted fault mutates a scratch copy of a golden file and runs the
# gate check that must catch it; a fault the checks accept is a selftest
# failure. Faults grow through PHASE1 (item 5); the ledger records which
# check fired per fault in the selftest log.

set -u
SPACE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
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

# Faults 3-6 — more content mutations, each layout-walked into the field
# it corrupts, each caught by the manifest-digest cell.
plant() { # plant <label> <python-mutation-body over sys.argv[1]>
    local label=$1 body=$2
    cp "$GOLDEN/cases/cpp/basic_le.evio" "$SCRATCH/$label.evio"
    python3 -c "
import struct, sys
path = sys.argv[1]
data = bytearray(open(path, 'rb').read())
fh = struct.unpack_from('<14I', data, 0)
rec_off = fh[2] * 4 + fh[4] + ((fh[6] + 3) & ~3)
rh = struct.unpack_from('<8I', data, rec_off)
events_off = rec_off + rh[2] * 4 + rh[4] + ((rh[6] + 3) & ~3)
$body
open(path, 'wb').write(bytes(data))
" "$SCRATCH/$label.evio"
    expect_red "$label" check_cell_fails manifest-digest "$SCRATCH/$label.evio"
}

# change the first event's bank tag (word 2 of the bank header: tag in bits 16-31 LE)
plant "tag-change" "
w = struct.unpack_from('<I', data, events_off + 4)[0]
struct.pack_into('<I', data, events_off + 4, w ^ (1 << 16))"

# corrupt the first event's pad field (bank header word 2 bits 14-15)
plant "pad-corrupt" "
w = struct.unpack_from('<I', data, events_off + 4)[0]
struct.pack_into('<I', data, events_off + 4, w ^ (1 << 14))"

# drop the last event coherently: shrink the record, its index and every
# count/offset that names it — a well-formed file with 17 events must
# still fail the digest comparison.
cp "$GOLDEN/cases/cpp/basic_le.evio" "$SCRATCH/drop-event.evio"
python3 - "$SCRATCH/drop-event.evio" <<'EOF'
import struct, sys
path = sys.argv[1]
data = bytearray(open(path, "rb").read())
fh = list(struct.unpack_from("<14I", data, 0))
rec_off = fh[2] * 4 + fh[4] + ((fh[6] + 3) & ~3)
rh = list(struct.unpack_from("<14I", data, rec_off))
n = rh[3]
index = list(struct.unpack_from(f"<{n}I", data, rec_off + rh[2] * 4))
drop = index[-1]                                    # bytes of the last event
events_off = rec_off + rh[2] * 4 + rh[4] + ((rh[6] + 3) & ~3)
last_ev_off = events_off + sum(index[:-1])
# remove the event bytes and its index word
del data[last_ev_off:last_ev_off + drop]
del data[rec_off + rh[2] * 4 + 4 * (n - 1):rec_off + rh[2] * 4 + 4 * n]
removed = drop + 4
rh[0] -= removed // 4                               # record length words
rh[3] = n - 1                                       # event count
rh[4] -= 4                                          # index bytes
rh[8] -= removed                                    # word 9 shrinks with the region
struct.pack_into("<14I", data, rec_off, *rh)
trailer_off = rec_off + rh[0] * 4
th = list(struct.unpack_from("<14I", data, trailer_off))
assert th[7] == 0xC0DA0100
# trailer index pairs: (record length bytes, event count)
if th[4] >= 8:
    struct.pack_into("<2I", data, trailer_off + th[2] * 4, rh[0] * 4, rh[3])
fh[12] = trailer_off & 0xFFFFFFFF                   # trailer position (LE split)
fh[13] = trailer_off >> 32
struct.pack_into("<14I", data, 0, *fh)
open(path, "wb").write(bytes(data))
EOF
expect_red "drop-event" check_cell_fails manifest-digest "$SCRATCH/drop-event.evio"
python3 "$SCRIPTS/lint_framing.py" "$SCRATCH/drop-event.evio" > /dev/null 2>&1 \
    && echo "SELFTEST NOTE: drop-event file is well-formed (lint clean) — red came from the digest, as intended" \
    || echo "SELFTEST WARN: drop-event mutation is not lint-clean; red may come from framing, not content"

cp "$GOLDEN/cases/cpp/dict_le.evio" "$SCRATCH/dict-edit.evio"
python3 - "$SCRATCH/dict-edit.evio" <<'EOF'
import sys
path = sys.argv[1]
data = bytearray(open(path, "rb").read())
i = data.find(b"traps")
assert i > 0
data[i:i+5] = b"traqs"          # one byte inside the dictionary text
open(path, "wb").write(bytes(data))
EOF
expect_red "dictionary-edit" check_cell_fails manifest-digest "$SCRATCH/dict-edit.evio"

# Fault 7 — one-line library sabotage in a scratch build: getUIntData
# perturbs the first value. The Catch2 tier must catch it. Expensive
# (a scratch copy of the tree + a build) and selftest-only.
SAB_SRC=/data/evio-lib/tmp/phase1/sabotage_src
SAB_BUILD=/data/evio-lib/build/sabotage
echo "building sabotaged library (scratch copy)..."
rm -rf "$SAB_SRC"
cp -r --reflink=auto /work/evio "$SAB_SRC" 2>/dev/null || cp -r /work/evio "$SAB_SRC"
rm -rf "$SAB_SRC/.git"
python3 - "$SAB_SRC/src/libsrc++/BaseStructure.cpp" <<'EOF'
import sys
path = sys.argv[1]
src = open(path).read()
target = """                for (uint32_t i=0; i < numInts; ++i) {
                    uint32_t dat = *(pInt++);
                    if (needSwap()) {
                        dat = SWAP_32(dat);
                    }"""
assert target in src, "sabotage anchor not found"
src = src.replace(target, target + "\n                    if (i == 0) dat += 1;   // planted sabotage", 1)
open(path, "w").write(src)
EOF
cmake -S "$SAB_SRC" -B "$SAB_BUILD" -DMAKE_EXAMPLES=1 -DCMAKE_BUILD_TYPE=RelWithDebInfo > "$SCRATCH/sabotage_configure.log" 2>&1 \
    && cmake --build "$SAB_BUILD" -j 22 --target evio_catch_tests > "$SCRATCH/sabotage_build.log" 2>&1
if [ $? -ne 0 ]; then
    echo "SELFTEST MISS: sabotage build failed — $SCRATCH/sabotage_build.log"
    fails=1
else
    if EVIO_TEST_SCRATCH=/data/evio-lib/tmp/phase1/sabotage_scratch \
       "$SAB_BUILD/bin/evio_catch_tests" "v6 LE file round-trips every leaf type*" --rng-seed 1 > "$SCRATCH/sabotage_tests.log" 2>&1; then
        echo "SELFTEST MISS: fault 'library-sabotage' was NOT caught by the test tier"
        fails=1
    else
        echo "SELFTEST OK: fault 'library-sabotage' caught by the v6 LE round-trip test"
        caught=$((caught+1))
    fi
fi

echo "SELFTEST: $caught faults caught, verdict $([ $fails -eq 0 ] && echo 'ALL RED AS REQUIRED' || echo 'BROKEN GATE')"
exit $fails
