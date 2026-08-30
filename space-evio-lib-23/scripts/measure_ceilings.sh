#!/usr/bin/env bash
# Hardware-ceiling measurement for /data — the denominators of every
# "fraction of ceiling" claim. Writes perf/ceilings.md. Run on a QUIET
# machine (nothing else timed or building); takes ~4 minutes with the
# default 8 GiB probe size.
#
# Probes:
#   - O_DIRECT sequential read and write at 64 KiB / 256 KiB / 4 MiB
#   - buffered sequential write TIMED THROUGH fdatasync at the same block
#     sizes (the write benches are buffered — like-for-like denominator)
#   - cold buffered read (fadvise DONTNEED first)
#   - hot page-cache read
#   - a memcpy bandwidth probe
#   - MemTotal, free space, mount info
set -eu
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$DIR/perf/ceilings.md"
SCRATCH=/data/evio-lib/ceilings_scratch
PROBE_BYTES=${PROBE_BYTES:-8589934592}    # 8 GiB
mkdir -p "$SCRATCH" "$DIR/perf"

bench_dd() {  # bs, count, ofile/ifile args...; echoes MB/s
    local line
    line=$( { /usr/bin/time -f "%e" dd "$@" 2>&1 >/dev/null; } | tail -1 )
    python3 -c "print(f'{$PROBE_BYTES/1e6/$line:.0f}')"
}

{
echo "# /data hardware ceilings — measured $(date -Is)"
echo
echo "Probe size: $PROBE_BYTES bytes. Every number is MB/s (1e6)."
echo "Re-measure at PHASE3 Step 0 and before final claims: disk ceilings"
echo "drift as the filesystem fills."
echo
df -h /data | tail -1 | awk '{print "Mount: " $1 " size " $2 " used " $3 " (" $5 ")"}'
grep MemTotal /proc/meminfo
echo
echo "| probe | block | MB/s |"
echo "|---|---|---|"

for bs in 64K 256K 4M; do
    count=$(python3 -c "u={'64K':65536,'256K':262144,'4M':4194304}['$bs']; print($PROBE_BYTES//u)")
    # O_DIRECT write
    mbps=$(bench_dd if=/dev/zero of=$SCRATCH/dd_direct bs=$bs count=$count oflag=direct conv=fsync)
    echo "| O_DIRECT write | $bs | $mbps |"
    # O_DIRECT read (of the file just written)
    mbps=$(bench_dd if=$SCRATCH/dd_direct of=/dev/null bs=$bs count=$count iflag=direct)
    echo "| O_DIRECT read | $bs | $mbps |"
    # buffered write timed through fdatasync
    mbps=$(bench_dd if=/dev/zero of=$SCRATCH/dd_buf bs=$bs count=$count conv=fdatasync)
    echo "| buffered write+fdatasync | $bs | $mbps |"
done

# cold buffered read: drop the buffered file from cache first
python3 - << 'PYEOF'
import os
fd = os.open("/data/evio-lib/ceilings_scratch/dd_buf", os.O_RDONLY)
os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
os.close(fd)
PYEOF
mbps=$(bench_dd if=$SCRATCH/dd_buf of=/dev/null bs=4M count=$(($PROBE_BYTES/4194304)))
echo "| cold buffered read | 4M | $mbps |"

# hot read: warm then read
dd if=$SCRATCH/dd_buf of=/dev/null bs=4M > /dev/null 2>&1
mbps=$(bench_dd if=$SCRATCH/dd_buf of=/dev/null bs=4M count=$(($PROBE_BYTES/4194304)))
echo "| hot page-cache read | 4M | $mbps |"

# memcpy probe
python3 - << 'PYEOF'
import time
size = 1 << 30
src = bytearray(size)
dst = bytearray(size)
t0 = time.perf_counter()
reps = 8
for _ in range(reps):
    dst[:] = src
dt = time.perf_counter() - t0
print(f"| memcpy (1 GiB x {reps}) | - | {size*reps/dt/1e6:.0f} |")
PYEOF
} > "$OUT"

rm -rf "$SCRATCH"
echo "wrote $OUT"
cat "$OUT"
