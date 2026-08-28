# Beam-test VTP stream tools (2026-08-13)

One line: sro_send/sro_recv (jana4ml4fpga/src/executables/sro_stream_tools) move
evio frames over TCP 6000 VTP-style and save chain-readable files; verified
output-identical to direct file reads.

## Context
Beam test at JLab: one FADC250 + VTP with 9 calorimeter blocks streams frames
on TCP port 6000. Tools emulate the VTP (sender) and capture the stream to an
SRO evio file (receiver) that the evio6_file chain reads. DAQ machine is RHEL
with gcc 4.8 => tools are strict C++11, standalone Makefile, no dependencies.

## Facts established
- Wire protocol from coda_sro.c input thread: [2 cMsg words][8-word record
  header, magic 0xc0da0100][payload]; payload[0]=exclusive length,
  payload[5]=frame number in BOTH raw per-stream records and aggregated sets.
  cMsg word values are read-and-discarded by coda_sro; only presence matters.
- The VTP connects as a TCP client; the receiver listens (dac used port 7001,
  beam test uses 6000).
- sro_recv auto-detects framing (cmsg/record) from magic position in the first
  10 words; bare banks need --framing=raw.
- CODA testers speak cMsg/EMU-domain (2026-08-21, seen at gluonraid4-daq):
  connection opens with ASCII "cMsg is cool" + BE ints {version=6, codaId,
  maxBuf, nSockets, position}; records framed by BE {count, byteLength} around
  the LE record buffer; run transitions arrive as control events (0xffd1
  PRESTART etc.). sro_recv detects this ("emu" mode), logs the handshake and
  control events, and excludes control events from the file by default
  (--keep-control to keep). Use --keep-listening with run-control senders so
  errors/end-of-run do not kill the receiver.
- Receiver output blocks: {total_words, block#, 8, event_count, 0, 4, 0, magic}
  + concatenated payloads, 2 MB target — SroBlockReader reads them unchanged.
- Grand check PASSED: 550 events via TCP vs direct read, bypass finder,
  verify_output.py IDENTICAL (4.4M fadc + 14.0M dcrb hits, equal hashes).
  Backpressure (16 MB buffer) and all framing modes: byte-identical files.
  Soak: 5 GB @ ~1.4 GB/s loopback, 6 GB ring, drained clean.

## Host (non-docker) build of the chain
Docker build at /data/evio-optim/build is dead on host (docker /app paths).
Host build: /data/evio-optim/build-host, installs to
~/dev/evio-optim/jana4ml4fpga/install (CMake default prefix). Run recipe:
LD_LIBRARY_PATH=<install>/lib JANA_PLUGIN_PATH=<install>/plugins.
FETCH_DEPENDENCIES=ON pulled JANA2/spdlog/fmt; system ROOT at /usr/lib/root.

## Open for the real beam test
- Real VTP payloads will be raw per-stream time-slice banks, not aggregated
  frame sets: the capture file needs the planned evio6_file/parser extension
  before the chain can decode hits (transport layer is content-agnostic).
- Exact VTP framing (cmsg words? banner?) unknown until first connect —
  sro_recv captures the first N words of every connection (--dump-first,
  default 100) and prints them in the pyevio hex format (bytes / half-words /
  hex / dec / bits per word), including partial dumps when the connection dies
  or desyncs early. This is the primary on-site diagnosis tool.
