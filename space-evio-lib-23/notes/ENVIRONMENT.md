# Container environment — facts and setup for evio-lib runs

One-line summary: Ubuntu 24.04 container, 24 cores, 62 GB RAM, no sudo —
JDK installed as a user-space tarball; builds live in /data/evio-lib/build.

## Host facts (verified 2026-08-29)

- Ubuntu 24.04.4 LTS, kernel per host CachyOS; 24 cores (`nproc`), 62 GB RAM.
- /data: 1.9 TB NVMe, 1.5 TB free at phase start.
- No sudo (password required) — system packages cannot be apt-installed.
  User-space tarball installs into /data/evio-lib/tools/ instead.
- Network access works (curl to external hosts OK).
- The survey drafts in notes/ were produced on the user's host machine, not
  this container. Container deltas found: cmake 3.28.3 (not 4.4.2), no Java
  preinstalled, sudo locked. Boost 1.83 (libboost-all-dev) and lz4 headers
  ARE present.

## Toolchain

- gcc/g++ 13.3.0, cmake 3.28.3, uv at /usr/local/bin/uv.
- JDK: Temurin 21 tarball unpacked in /data/evio-lib/tools/jdk-21* —
  set `JAVA_HOME=/data/evio-lib/tools/<jdk-dir>` and use
  `$JAVA_HOME/bin/java`. Reinstall command:
  `curl -sL -o jdk21.tar.gz "https://api.adoptium.net/v3/binary/latest/21/ga/linux/x64/jdk/hotspot/normal/eclipse" && tar xzf jdk21.tar.gz`

## Build (C and C++ libraries)

Configure + build (from anywhere):

```
cmake -S /work/evio -B /data/evio-lib/build/cpp -DMAKE_EXAMPLES=1 -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build /data/evio-lib/build/cpp -j 22
ctest --test-dir /data/evio-lib/build/cpp
```

Logs: /data/evio-lib/logs/cmake_configure.log, cmake_build.log.
MAKE_EXAMPLES=1 is required: the one registered ctest binary
(EvioWriteAndReadBack_builder) is only built under that flag.

Step 0 results (2026-08-29): build clean (warnings only in fetched
Disruptor sources), ctest 1/1 passed. Libraries at
/data/evio-lib/build/cpp/lib/{libeviocc.so, libevio.so}.

## Java jar verification

`Evio6Converter` arg handling differs from the crosscheck draft: 0 args
runs hardcoded defaults (`./clas_000810.evio.324`), 1–3 args print the
usage line, ≥4 args (`n-threads c-type input output`) is the working CLI.
Verified: `$JAVA_HOME/bin/java -cp /work/evio/java/jars/jevio-6.2.0-all.jar
org.jlab.coda.hipo.Evio6Converter x` prints usage; source confirms
(Evio6Converter.java:147-166).

## SRO access proof

scripts/sro_probe.cpp (stock EvioReader, no getEventCount) on
sro_000791.evio.00000: version 4, ENDIAN_LITTLE, 100 events read,
first event tag 0xff60 — matches the survey. Runtime 0.07 s.

## Disk budget (recorded per phase0 step 0.2)

- Source SRO data: 62 GB (read-only, stays).
- Converted corpus, ALL FOUR files (user-approved): uncompressed + LZ4
  variants ≈ 124–155 GB.
- Java cross-conversion validation temporaries: ≈ 31 GB peak, deleted
  after digest comparison.
- PHASE2 headroom reserve: 25 GB.
- Total worst case ≈ 240 GB against 1.5 TB free — fits; the LZ4-only
  fallback is NOT applied.

## Directory layout

- /data/evio-lib/build/ — cmake build trees
- /data/evio-lib/tools/ — user-space JDK
- /data/evio-lib/golden/ — golden corpus files
- /data/evio-lib/corpus/ — converted SRO corpus
- /data/evio-lib/logs/ — build and run logs
- /data/evio-lib/tmp/ — deletable temporaries (validation intermediates)

## PHASE2 additions (2026-08-30)

- Bench build tree: `cmake -S /work/evio -B /data/evio-lib/build/bench
  -DMAKE_BENCH=1 -DMAKE_EXAMPLES=0 -DCMAKE_BUILD_TYPE=RelWithDebInfo`
  (the pinned perf configure line; evio's CMakeLists sets NO default
  build type — an unpinned configure benchmarks -O0).
- Profiling: `perf` is NOT available (no binary, no sudo,
  perf_event_paranoid=2); valgrind 3.x IS installed — callgrind on the
  quick sets is the PHASE3 fallback (Q11 asks for a container fix).
  heaptrack absent.
- Digest library: system libxxhash 0.8.2 (headers + .so).
- Workloads: /data/evio-lib/perf_workloads/ (generated) + the frozen
  corpus files; manifest perf/workload_manifest.yaml.
- Bench outputs (transient): /data/evio-lib/bench_out/.
