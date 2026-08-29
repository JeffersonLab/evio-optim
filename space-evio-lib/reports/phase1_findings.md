# PHASE1 findings ledger

Numbering continues from PHASE0 (F1–F14 in reports/phase0_findings.md).
Each entry: what was observed, a minimal reproducer, severity, status.

## F15 — libevio.so exports a main() symbol (C library)

- Observed: linking an executable against the C library can silently
  resolve the program's `main` to the library's copy when the
  executable's own main comes from a static archive later in the link
  line. The hijacked binary runs eviocopy's argument parser: building
  the Catch2 suite produced a test binary that printed
  `?unknown command line arg: --list-tests` instead of running tests.
- Cause: CMakeLists globs `src/libsrc/*.c` into the library target, and
  that glob includes `eviocopy.c` — a standalone utility with `main()`
  (src/libsrc/eviocopy.c:208 prints the message above). The scons build
  has the same glob risk; not verified there.
- Reproducer: `echo 'int main(){return 7;}' > m.c` compiled into
  `libmain.a`; link order `-levio libmain.a` → running the binary
  executes eviocopy's main, exit path differs from 7.
- Severity: low-medium — corrupts downstream link lines undetected;
  no data corruption.
- Workaround used: place the archive providing main before `evio` in
  target_link_libraries (src/test/catch/CMakeLists.txt does this, with
  a comment).
- Status: OPEN (fix candidate: exclude eviocopy.c from the library glob
  and build it as its own executable — item 6 opportunistic tier).
