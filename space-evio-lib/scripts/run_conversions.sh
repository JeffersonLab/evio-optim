#!/bin/bash
# Full SRO corpus conversion: all four stripes, uncompressed + LZ4.
# Sequential on purpose — each pass streams 15.5 GB; the summaries land
# in /data/evio-lib/logs/convert_*.log for the manifest generator.

set -u
B=/data/evio-lib/build/cpp/bin
SRC_DIR=/data/sro_boyarinov_data_2026
OUT_DIR=/data/evio-lib/corpus
LOGS=/data/evio-lib/logs
mkdir -p $OUT_DIR

for i in 00000 00001 00002 00003; do
    f=$SRC_DIR/sro_000791.evio.$i
    echo "=== $f uncompressed ==="
    $B/evio_convert_format --out-dir $OUT_DIR --force $f > $LOGS/convert_${i}_none.log 2>&1 || { echo "FAILED $i none"; exit 1; }
    tail -1 $LOGS/convert_${i}_none.log
    echo "=== $f lz4 ==="
    $B/evio_convert_format --compression lz4 --out-dir $OUT_DIR --force $f > $LOGS/convert_${i}_lz4.log 2>&1 || { echo "FAILED $i lz4"; exit 1; }
    tail -1 $LOGS/convert_${i}_lz4.log
done
echo "ALL CONVERSIONS DONE"
