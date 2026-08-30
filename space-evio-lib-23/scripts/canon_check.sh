#!/bin/bash
# Canon-tool agreement harness: regenerates the validation set, runs all
# three canon tools over it, and prints one verdict per comparison.
# This is the CANON_FORMAT.md freeze gate — every line must end in MATCH
# (or a documented SKIP for library holes F5/C-library limits).
#
# Usage: canon_check.sh [validation-dir]

set -u
V=${1:-/data/evio-lib/golden/validation}
JH=$(ls -d /data/evio-lib/tools/jdk-*)
JAR=/work/evio/java/jars/jevio-6.2.0-all.jar
SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
B=/data/evio-lib/build/cpp/bin
CPP=$B/evio_canon_cpp
CTOOL=/data/evio-lib/build/evio_canon_c
JAVA_CANON="$JH/bin/java -cp $SCRIPTS/java:$JAR EvioCanon"

fail=0

check() { # check <label> <fileA> <fileB>
    if diff -q "$2" "$3" > /dev/null 2>&1; then echo "MATCH  $1"; else echo "DIFF   $1"; fail=1; fi
}

echo "== regenerate validation set =="
rm -f $V/val_*.evio $V/val_*.dump
"$JH/bin/java" -cp $SCRIPTS/java:$JAR ValidationGen $V > /dev/null || { echo "generator FAILED"; exit 1; }

W=$V/work
mkdir -p $W
rm -f $W/*

echo "== run canon tools =="
for f in val_le val_be val_be_nocomp val_v4_le val_v4_be val_v4_be_nocomp val_dict_first_le; do
    for p in content full shared; do
        $CPP --profile $p $V/$f.evio  > $W/cpp_${p}_$f.txt  2> $W/cpp_${p}_$f.err
        $JAVA_CANON --profile $p $V/$f.evio > $W/java_${p}_$f.txt 2> $W/java_${p}_$f.err
    done
    $CTOOL $V/$f.evio > $W/c_shared_$f.txt 2> $W/c_shared_$f.err
done
$CPP --profile content --buffer $V/val_buffer_le.dump > $W/cpp_content_buf.txt 2> $W/cpp_content_buf.err
$JAVA_CANON --profile content --buffer $V/val_buffer_le.dump > $W/java_content_buf.txt 2> $W/java_content_buf.err

echo "== cross-library agreement (same file, C++ vs Java) =="
for f in val_le val_be val_be_nocomp val_v4_le val_v4_be val_v4_be_nocomp val_dict_first_le; do
    for p in content full shared; do
        check "$p $f cpp==java" $W/cpp_${p}_$f.txt $W/java_${p}_$f.txt
    done
done
check "content buffer cpp==java" $W/cpp_content_buf.txt $W/java_content_buf.txt

echo "== C tool agreement (SHARED; F5 scope: no composite on swapped files) =="
for f in val_le val_v4_le val_be_nocomp val_v4_be_nocomp; do
    check "shared $f c==cpp" $W/c_shared_$f.txt $W/cpp_shared_$f.txt
done
echo "SKIP   shared val_be / val_v4_be for C tool — composite swap segfault, finding F5"
echo "SKIP   dict/firstevent for C tool — C library has no v6 dictionary/firstEvent read API"

echo "== CONTENT invariance (byte order, container version, framing) =="
check "content val_le==val_be"        $W/cpp_content_val_le.txt $W/cpp_content_val_be.txt
check "content val_le==val_v4_le"     $W/cpp_content_val_le.txt $W/cpp_content_val_v4_le.txt
check "content val_v4_le==val_v4_be"  $W/cpp_content_val_v4_le.txt $W/cpp_content_val_v4_be.txt
check "content val_le==buffer"        $W/cpp_content_val_le.txt $W/cpp_content_buf.txt
check "shared  val_le==val_be"        $W/cpp_shared_val_le.txt $W/cpp_shared_val_be.txt

if [ $fail -eq 0 ]; then echo "ALL CHECKS PASS"; else echo "FAILURES PRESENT"; exit 1; fi
