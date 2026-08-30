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

## F16 — v6 writers set record word 9 to the event region only; spec text and D10 say more

- Observed: every uncompressed record both reference writers produce
  (C++ EventWriter/Writer and Java EventWriter across the whole golden
  set) carries word 9 = padded event-region bytes. The Format Guide
  text — and PHASE0 decision D10 following it — defines word 9 as
  uncompressed index + user header + event bytes. Example
  (basic_le.evio, record at offset 56): index 72, user header 0, events
  624; word 9 = 624, the FG sum would be 696.
- Readers ignore the field (verified: no read path consumes word 9 in
  either library), so the discrepancy is latent until something trusts
  the spec text.
- Severity: low — documentation/spec consistency; no data corruption.
- Workaround: scripts/lint_framing.py check L39 accepts either reading
  (tolerant per the ambiguity rule); QUESTIONS.md asks which reading to
  enforce strictly.
- Status: OPEN (spec clarification, not a code fix candidate this phase).

## F17 — C++ EventWriter writes no file at all for zero events, reporting success

- Observed: EventWriter opened on a path, zero writeEvent calls, then
  close() — the process exits cleanly and NO file exists afterward
  (reproduced via evio_rewrite on the zeroev_le golden case: "rewrote 0
  events", exit 0, no output file). The three libraries now have three
  distinct zero-event behaviors: C++ EventWriter writes nothing
  silently, Java EventWriter throws an NPE in close() (F9), and the
  hipo Writer path writes a valid header-only file (the golden
  zeroev_le case).
- Why it matters: a DAQ run that happens to record zero events leaves
  no file and no error — indistinguishable from a failed run.
- Severity: medium — silent data-path inconsistency on a legal use.
- Reproducer: evio_rewrite <any-zero-event-file> out.evio; or any
  EventWriter open/close pair with no events.
- Status: OPEN (item 6 candidate alongside F9 — the zero-event contract
  should be pinned by one test per writer).
