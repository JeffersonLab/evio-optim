#!/bin/bash
# Corpus validation per phase0 item 6: counts, prefix equivalence,
# salvaged-tail digests, and Java cross-conversion, using the frozen
# canon CONTENT profile. Run after run_conversions.sh and the Java
# cross-conversions finish.
#
# Scope per the phase spec: files 00000-00002 have a truncated tail the
# stock readers silently drop, so source↔converted comparison covers the
# complete-block prefix plus salvage accounting; 00003 must match end to
# end with no carve-out.
#
# Usage: validate_corpus.sh [work-dir]

set -u
B=/data/evio-lib/build/cpp/bin
# Finding F11: the C++ v6 reader fails past 4 GiB, so the big converted v6
# files are canonized with the Java tool (the canonical form is
# tool-independent — the tools were proven byte-identical at the freeze).
JH=$(ls -d /data/evio-lib/tools/jdk-*)
JCANON="$JH/bin/java -Xmx4g -cp /work/space-evio-lib-23/scripts/java:/work/evio/java/jars/jevio-6.2.0-all.jar EvioCanon"
SRC_DIR=/data/sro_boyarinov_data_2026
CORPUS=/data/evio-lib/corpus
LOGS=/data/evio-lib/logs
W=${1:-/data/evio-lib/tmp/validate}
JAVACONV=/data/evio-lib/tmp/javaconv
mkdir -p $W
fail=0

summary_field() { # <log> <field>
    grep -o "$2=[^ ]*" "$1" | head -1 | cut -d= -f2
}

verdict() { # <label> <ok-bool>
    if [ "$2" = "1" ]; then echo "PASS  $1"; else echo "FAIL  $1"; fail=1; fi
}

for i in 00000 00001 00002 00003; do
    src=$SRC_DIR/sro_000791.evio.$i
    conv=$CORPUS/sro_000791.evio.$i.v6
    convlz4=$CORPUS/sro_000791.evio.$i.v6.lz4
    log=$LOGS/convert_${i}_none.log
    loglz4=$LOGS/convert_${i}_lz4.log
    echo "== file $i =="

    cbe=$(summary_field $log complete_block_events)
    salv=$(summary_field $log salvaged_events)
    total=$(summary_field $log total_events_out)

    # canon runs (cached across reruns by file mtime is overkill; just run)
    [ -s $W/src_$i.canon ]  || $B/evio_canon_cpp --profile content $src  > $W/src_$i.canon  2> $W/src_$i.err
    [ -s $W/conv_$i.canon ] || $JCANON --profile content $conv > $W/conv_$i.canon 2> $W/conv_$i.err
    [ -s $W/lz4_$i.canon ]  || $JCANON --profile content $convlz4 > $W/lz4_$i.canon 2> $W/lz4_$i.err

    srcCount=$(grep -m1 "^eventcount" $W/src_$i.canon | cut -d' ' -f2)
    convCount=$(grep -m1 "^eventcount" $W/conv_$i.canon | cut -d' ' -f2)

    # 1 — counts: converter's own accounting vs canon reads
    verdict "$i counts: stock-source=$srcCount == complete_block_events=$cbe" $([ "$srcCount" = "$cbe" ] && echo 1 || echo 0)
    verdict "$i counts: converted=$convCount == total_out=$total (=$cbe+$salv)" $([ "$convCount" = "$total" ] && echo 1 || echo 0)

    # 2 — prefix equivalence over the complete-block events (00003: full file)
    grep "^event " $W/src_$i.canon > $W/src_$i.events
    grep "^event " $W/conv_$i.canon | head -n "$cbe" > $W/conv_$i.prefix
    if [ "$i" = "00003" ]; then
        diff -q $W/src_$i.events <(grep "^event " $W/conv_$i.canon) > /dev/null && ok=1 || ok=0
        verdict "$i full equality source==converted (clean tail)" $ok
    else
        diff -q $W/src_$i.events $W/conv_$i.prefix > /dev/null && ok=1 || ok=0
        verdict "$i prefix equality over $cbe complete-block events" $ok
    fi

    # LZ4 variant must equal the uncompressed conversion exactly (CONTENT)
    diff -q <(grep -v "^digest" $W/conv_$i.canon) <(grep -v "^digest" $W/lz4_$i.canon) > /dev/null && ok=1 || ok=0
    verdict "$i lz4 variant CONTENT == uncompressed variant" $ok

    # 3 — salvaged tail: the canon read of the converted file already
    # re-parsed every salvaged event through EvioReader (bank-length walk);
    # record their digests for the manifest.
    if [ "$salv" != "0" ]; then
        grep "^event " $W/conv_$i.canon | tail -n "$salv" > $W/salvaged_$i.digests
        echo "INFO  $i salvaged-tail digests recorded ($salv events) -> $W/salvaged_$i.digests"
    fi

    # 4 — independent Java cross-conversion (00000 and 00003 only)
    if [ -f $JAVACONV/sro_000791.evio.$i.v6java ]; then
        [ -s $W/java_$i.canon ] || $JCANON --profile content $JAVACONV/sro_000791.evio.$i.v6java > $W/java_$i.canon 2> $W/java_$i.err
        grep "^event " $W/java_$i.canon | head -n "$cbe" > $W/java_$i.prefix
        diff -q $W/conv_$i.prefix $W/java_$i.prefix > /dev/null 2>&1 && ok=1 || ok=0
        # for 00003 conv_$i.prefix is the whole file since salv=0
        verdict "$i java cross-conversion prefix equality ($cbe events)" $ok
        jorder=$($JCANON --profile full --max-events 1 $JAVACONV/sro_000791.evio.$i.v6java 2>/dev/null | grep -m1 container)
        corder=$($JCANON --profile full --max-events 1 $conv 2>/dev/null | grep -m1 container)
        echo "INFO  $i orders: cpp[$corder] java[$jorder]"
    fi
done

if [ $fail -eq 0 ]; then echo "CORPUS VALIDATION: ALL PASS"; else echo "CORPUS VALIDATION: FAILURES"; exit 1; fi
