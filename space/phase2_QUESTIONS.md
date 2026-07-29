# Phase II questions (answer inline; work continues on other subsystems meanwhile)

## Q1. May I change the output RNTuple schema? (writer is at its flat-schema floor)

After v1 (lazy parse) + v2 (zstd-1) the writer is the largest component
(1.6 s of 2.8 s / 500 blocks) and its cost is pure per-hit Fill machinery:
8.56 M hit rows x ~9-11 scalar fields = 75 M field-appends at ~21 ns each -
about RNTuple's intrinsic per-field cost. Compression, checksums, page sizes
are all already cheap.

The big remaining single-thread lever is schema batching: one row per FRAME
with `std::vector<...>` fields (e.g. fadc_charge as a vector of the frame's
charges), which replaces 75 M virtual field-appends with ~tens of bulk vector
appends per frame (memcpy speed). Expected several-fold writer gain. Same
logical content, and uproot reads jagged columns fine - but every existing
analysis script (phase1_ecal.py, frame_display.py, ...) and verify_output.py
would need a read-side update, and the flat 3-table layout you approved in
Phase I would change.

**Allowed to switch the output schema to per-frame vector columns (I would
update verify_output.py + analysis readers and regenerate the reference in the
same experiment), or is the flat row-per-hit layout part of the output
contract?**

Answer:

*(Update 2026-07-25, after v5-v8: probably moot - the parallel writer scales
across threads and the cold-cache chain is disk-bound at the kernel's 3.0 GB/s
buffered-read ceiling. Schema batching would only matter if single-thread
writing or >4 GB/s per stream becomes a requirement.)*
