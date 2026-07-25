# Lesson: SRO files end with a truncated block; readers must tolerate it

One line: sro_000791.evio.00000 block #7892 (the last) has a header but a cut-off
body - the DAQ writer was interrupted mid-block; treat a short tail as end-of-file,
not as a fatal error.

- First full-file baseline run crashed at 99.9% (frame 86781, 14 min in) because
  SroBlockReader threw on the short body; JANA aborted, the RNTuple footer was
  never committed (output unreadable), and the perf entry was lost.
- Fix (SroBlockReader.cc): a short body or short header counts into
  TruncatedTailBlocks(), the rest of that file is skipped, reading continues with
  the next file. The evio6_file source logs the count at Close. A bad header
  BEFORE EOF still throws - only the tail is forgiven.
- Expect the same tail on the other three sro_000791 split files.
- Related process gotcha: `pgrep -f jana4ml4fpga` matches the monitoring shell's
  own command line (the pattern appears in it). Use `pgrep -x jana4ml4fpga` when
  watching for run completion; two monitors timed out on this self-match.
