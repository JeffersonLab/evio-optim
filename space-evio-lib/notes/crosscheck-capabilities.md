> Draft produced by an automated survey (2026-08-29) of the repo, specs and tools.
> Verify any load-bearing claim against the cited source before relying on it.
> Paths written as /home/romanov/dev/evio-optim/... correspond to /work/... in the container.

# EVIO cross-check capability digest (repo: /home/romanov/dev/evio-optim/evio, branch main, evio 6.2.0)

## Capability matrix (evidence = file:line, paths relative to repo root)

| Capability | Java (org.jlab.coda.jevio) | C (src/libsrc, ev_open/ev_read API) | C++ (src/libsrc++) |
|---|---|---|---|
| v4 read | YES — `EvioReader.java:227` dispatches `EvioReaderV4` for version<5 (also v1-3); `EvioCompactReaderV4.java` | YES — `evio.c:2885` accepts versions 1-6 (rejects only 5); v4 read path `evio.c:3466-3492` | YES — `EvioReader.cpp` dispatches `EvioReaderV4.cpp` (same design as Java) |
| v4 write | YES — `EventWriterV4.java:23,30` ("writes evio in version 4 format only") | NO — only one write path, `writeNewHeader` = v6 (`evio.c:5675,5718-5745`); doc: "only writes version 6" `evio.c:2340` | YES — `EventWriterV4.cpp/.h` |
| v6 read uncompressed | YES — `EvioReader.java:235` → `EvioReaderV6` → hipo `Reader`/`RecordInputStream` | YES — v6 file-header parse `evio.c:3010-3033`, record index/pointer table `generatePointerTableV6` `evio.c:4216` | YES — `EvioReaderV6.cpp`, `Reader.cpp`, `RecordInput.cpp` |
| v6 read compressed | YES — `hipo/Compressor.java:29-42` (LZ4 fast/best via net.jpountz) + gzip (`:13-14,50`); used by `RecordInputStream.java:136` | **NO** — hard error: "compressed data cannot be read by C evio lib" `evio.c:3156-3161` (evOpen returns S_EVFILE_BADFILE) and `evio.c:4216-4219`; design note `evio.c:491` | YES — `Compressor.h:67-69` (LZ4, LZ4_BEST; GZIP only if USE_GZIP defined — set by scons `SConstruct:602`, NOT by CMake) |
| v6 write uncompressed | YES — `EventWriter.java:280,307` compressionType=0 | YES — writes v6 file header (`initFileHeader` `evio.c:684-700`, EV_VERSION=6 `evio.h:31`) + v6 record headers with compression word forced 0 (`evio.c:5732-5733`) | YES — `EventWriter.cpp`, `RecordOutput.cpp` |
| v6 write compressed | YES — `EventWriter.java:280` "0=none, 1=lz4 fast, 2=lz4 best, 3=gzip" | NO — no lz4/gzip code anywhere in evio.c; pos[9]=0 always (`evio.c:5733`) | YES (LZ4/LZ4_BEST; gzip only under USE_GZIP → scons builds only) — `Compressor.h:67-69`, `RecordCompressor.h` |
| dictionaries | YES read+write — `EvioXMLDictionary.java:60`, writer takes xmlDictionary `EventWriter.java:269,303`, reader `EvioReader.java:356-359` | PARTIAL — read from **v4 files only** (`evio.c:3478-3492`, stored via evTrim at 3487; `evGetDictionary` `evio.c:7575`). v6 read path explicitly skips it: "// Ignore dictionary" `evio.c:3500`. No write: `evWriteDictionary` exists only in a doc comment `evio.c:72`, no implementation | YES — `EvioXMLDictionary.cpp`, EventWriter dictionary support |
| composite data | YES full — `CompositeData.java:58` (build/parse), `EventBuilder`, XML dump | PARTIAL (helpers, no builder) — `eviofmt.c:82` (format parse), `eviofmtdump.c:84` (dump to XML text), `eviofmtswap.c`, `evioswap.c:88,381` (swap_composite_t) | YES — `CompositeData.cpp/.h` |

**Bottom line for cross-checking:** Java is the reference implementation (everything both ways). The C lib on main can read v4 fully and v6 **only if uncompressed** (it errors out loudly on compressed records), writes v6-uncompressed only, cannot write v4, and ignores v6 dictionaries. Note a stale doc comment at `evio.c:2524` claiming evOpenImpl "only writes version 4" — the code contradicts it (v6 headers, `evio.c:2340,649-700`).

## CLI tools

- **Java:** no application plugin in `build.gradle.kts` (java-library + shadow only), so no gradle run targets. Only real CLI class in the jar: `org.jlab.coda.hipo.Evio6Converter` — `main` at `Evio6Converter.java:137`, usage "converter [n-threads] [c-type] [input file] [out file]" (:149) — converts evio→v6/hipo with selectable compression. Other mains (`Reader`, `FileHeader`, `RecordHeader`, `FileEventIndex`, `RecordInputStream`, `Environment`, `EventBuilder`) are hardcoded-path test mains (verified `Reader.main` opens `clas_000810_324.hipo`). `src/utils/java/evio_merge_files.java` (arg-parsing merge CLI) is **outside** the `src/main/java` source set — not in the jar; compile manually: `javac -cp java/jars/jevio-6.2.0-all.jar src/utils/java/evio_merge_files.java`. No EvioFileTest/ExamineFile/evio2xml exist on main.
- **C:** **none built.** `eviocopy.c` has `main()` (`eviocopy.c:60`) but both CMake (`CMakeLists.txt:105` globs it into the shared lib, no add_executable) and scons (`src/libsrc/SConscript` SharedLibrary only) just compile it into libevio.so. No evio2xml/xml2evio in the tree.
- **C++:** utility executables = glob of `src/utils/cpp/*.cpp` (`CMakeLists.txt:110,156-160`) → single tool **`evio_merge_files`**. With `-DMAKE_EXAMPLES=ON`: `EvioWriteAndReadBack_simple`, `EvioWriteAndReadBack_builder`, `EvioWriteAndReadBack_compact` from `src/test/cpp` (`CMakeLists.txt:114,180`). The C test glob `src/test/c/*.c` (`CMakeLists.txt:115`) is empty — `src/test/c` does not exist (which also breaks `SConstruct:719`).

## Local machine feasibility

- **java:** OpenJDK 26.0.2 installed. **Prebuilt jars work without building:** `java/jars/jevio-6.2.0-all.jar` (fat jar, bundles lz4 net/jpountz + disruptor com/lmax; bytecode major 61 = Java 17; no Main-Class → run `java -cp java/jars/jevio-6.2.0-all.jar org.jlab.coda.hipo.Evio6Converter ...`). Verified: it launches and runs under the local Java 26.
- **gradle:** no system gradle; wrapper `./gradlew` (Gradle 9.1.0) available, but `build.gradle.kts` pins toolchain to **JDK 21** and `settings.gradle.kts` has no foojay toolchain resolver → build fails without installing a JDK 21. Not needed given the jars.
- **scons:** not installed (and scons path is partly broken on main anyway).
- **cmake:** 4.4.2 installed; C/C++ build feasible: Boost 1.92 (thread/filesystem/chrono in /usr/lib) and liblz4 present, Disruptor auto-fetched by default (`DISRUPTOR_FETCH=ON`). Caveat: `find_package(Boost REQUIRED)` at `CMakeLists.txt:66` fires even with `-DC_ONLY=ON` (the C_ONLY guard at :71 is dead code), but Boost is installed here so both `-DC_ONLY=ON` and full builds should configure. CMake-built libeviocc has **no gzip** (USE_GZIP only defined in `SConstruct:602`).