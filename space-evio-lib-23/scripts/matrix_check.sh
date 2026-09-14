#!/bin/bash
# Item 5 — read cross-check: every canon tool over every golden file it
# should support; pairwise digest comparison. Emits one line per cell:
#   <file> <comparison> OK | DISAGREES | FAILS(<who>) | N-SUPPORTED(<who>)
# The findings ledger interprets non-OK rows.

set -u
B=/data/evio-lib/build/cpp/bin
CTOOL=/data/evio-lib/build/evio_canon_c
JH=$(ls -d /data/evio-lib/tools/jdk-*)
JCANON="$JH/bin/java -Xmx2g -cp /work/space-evio-lib-23/scripts/java:/work/evio/java/jars/jevio-6.2.0-all.jar EvioCanon"
G=/data/evio-lib/golden/cases
W=/data/evio-lib/tmp/matrix
mkdir -p $W

run() { # run <out> <cmd...>
    local out=$1; shift
    "$@" > "$out" 2> "$out.err"
    echo $?
}

check_file() { # check_file <label> <path> <buffer-flag>
    local label=$1 path=$2 bufflag=$3
    local cppc=$W/cpp_content_$label.txt jc=$W/java_content_$label.txt
    local cpps=$W/cpp_shared_$label.txt js=$W/java_shared_$label.txt cs=$W/c_shared_$label.txt

    local rc_cpp rc_java
    rc_cpp=$(run $cppc $B/evio_canon_cpp --profile content $bufflag "$path")
    rc_java=$(run $jc $JCANON --profile content $bufflag "$path")
    if [ "$rc_cpp" != "0" ] && [ "$rc_java" != "0" ]; then
        echo "$label content cpp-vs-java BOTH-FAIL(cpp:$(head -c40 $cppc.err | tr '\n' ' ')|java:$(head -c40 $jc.err | tr '\n' ' '))"
    elif [ "$rc_cpp" != "0" ]; then
        echo "$label content cpp-vs-java FAILS(cpp: $(head -c 60 $cppc.err | tr '\n' ' '))"
    elif [ "$rc_java" != "0" ]; then
        echo "$label content cpp-vs-java FAILS(java: $(head -c 60 $jc.err | tr '\n' ' '))"
    elif diff -q $cppc $jc > /dev/null; then
        echo "$label content cpp-vs-java OK"
    else
        echo "$label content cpp-vs-java DISAGREES"
    fi

    # SHARED three-way (files only; the C tool has no buffer mode)
    if [ -z "$bufflag" ]; then
        rc_cpp=$(run $cpps $B/evio_canon_cpp --profile shared "$path")
        rc_java=$(run $js $JCANON --profile shared "$path")
        local rc_c
        rc_c=$(run $cs $CTOOL "$path")
        if [ "$rc_cpp" = "0" ] && [ "$rc_java" = "0" ]; then
            diff -q $cpps $js > /dev/null && echo "$label shared cpp-vs-java OK" || echo "$label shared cpp-vs-java DISAGREES"
        fi
        if [ "$rc_c" != "0" ]; then
            echo "$label shared c FAILS($(head -c 60 $cs.err | tr '\n' ' ' ; [ $rc_c -gt 128 ] && echo signal-$((rc_c-128))))"
        elif [ "$rc_cpp" = "0" ]; then
            diff -q $cs $cpps > /dev/null && echo "$label shared c-vs-cpp OK" || echo "$label shared c-vs-cpp DISAGREES"
        fi
    fi
}

for f in $G/cpp/*.evio $G/cpp/*.dump; do
    name=$(basename $f)
    case $name in *.dump) buf="--buffer";; *) buf="";; esac
    check_file "cpp_$name" "$f" "$buf"
done
for f in $G/java/*.evio* $G/java/*.dump; do
    name=$(basename $f)
    case $name in *.dump) buf="--buffer";; *) buf="";; esac
    check_file "java_$name" "$f" "$buf"
done
check_file "v13_legacy" "$G/v13_legacy.evio" ""
