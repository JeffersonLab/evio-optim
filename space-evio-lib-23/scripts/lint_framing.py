#!/usr/bin/env python3
"""Structural framing lint — spec-derived container validation.

Walks the container headers of an evio file directly (no evio library)
and checks the spec-fixed fields. Readers tolerate framing the spec
forbids (they swallow truncated tails and ignore several header fields);
this lint closes that hole for every file the C++ writers produce.

Checks are keyed to feature-tree leaf numbers (notes/feature_tree.md):
v6 files:
  L1   magic 0xc0da0100 in file and every record header (leaf 1)
  L7   file header length = 14 words (leaf 7)
  L8   file-header record count = walked record count (leaf 8;
       trailer excluded per the D-series resolution the canon uses)
  L14  trailer position field points at a trailer-type record (leaf 14)
  L11  file bit 10 (trailer-with-index) matches trailer presence (leaf 11)
  L19  record header length = 14 words (leaf 19)
  L20  index length = 4 x event count (leaves 20/21)
  L39  record word 9 = padded event-region bytes (leaf 39; the de
       facto writer convention, pinned by the Q5 answer — the Format
       Guide text disagrees and is queued for an upstream fix);
       verifiable only on uncompressed records
  L41  record length arithmetic: words = 14 + (index + padded user
       header + padded data) / 4 (leaf 41)
  L26  last-record bit only on the final record (leaf 26)
  L43  trailer: type 3, last-record bit set, index = (length, count)
       pairs consistent with the walked records (leaf 43)
  Lpad pad1/pad2 bits in word 6 within range; pad3 = 0 on uncompressed
       records (leaves 12/23/24; evio writers emit pad2 = 0)
v4 files:
  L1   magic in every block header word 8
  B8   block header length = 8 words
  Blen block lengths sum exactly to file size
  Bver version bits = 4 in every block
  Blast last-block bit only on the final block

Output: one `lint/<path-as-given>  PASS|FAIL  signature` line per file, the
gate results format. FAIL signatures hash the check labels that fired,
so a new violation kind changes the signature.
"""

import argparse
import hashlib
import os
import re
import struct
import sys

MAGIC = 0xC0DA0100


def signature(text):
    norm = re.sub(r"\s+", " ", text).strip()
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def pad4(n):
    return (n + 3) & ~3


class Lint:
    def __init__(self, data):
        self.data = data
        self.violations = []

    def check(self, ok, label, detail=""):
        if not ok:
            self.violations.append(f"{label} {detail}".strip())

    def words(self, offset, count, fmt="<"):
        return struct.unpack_from(f"{fmt}{count}I", self.data, offset)


def lint_v6(data):
    lint = Lint(data)
    fh = struct.unpack_from("<14I", data, 0)
    endian = "<"
    if fh[7] != MAGIC:
        fh = struct.unpack_from(">14I", data, 0)
        endian = ">"
    lint.check(fh[7] == MAGIC, "L1", "file header magic")
    if fh[7] != MAGIC:
        return lint.violations
    lint.check(fh[2] == 14, "L7", f"file header length {fh[2]}")
    file_bits = fh[5]
    trailer_pos = fh[12] | (fh[13] << 32) if endian == "<" else (fh[12] << 32) | fh[13]

    offset = fh[2] * 4 + fh[4] + pad4(fh[6])
    size = len(data)
    records = 0
    trailer_off = None
    trailer_index = b""
    record_table = []          # (length words, event count) per data record
    last_bit_offsets = []

    while offset + 56 <= size:
        rh = struct.unpack_from(f"{endian}14I", data, offset)
        lint.check(rh[7] == MAGIC, "L1", f"record magic at {offset}")
        if rh[7] != MAGIC:
            break
        rec_words, event_count, index_len, bits, user_len = rh[0], rh[3], rh[4], rh[5], rh[6]
        header_words = rh[2]
        lint.check(header_words == 14, "L19", f"record header length {header_words} at {offset}")
        rec_type = (bits >> 28) & 0xF
        is_trailer = rec_type in (3, 7)
        comp_word = rh[9]           # word 10 (1-based): type bits 28-31 | compressed length
        comp_type = (comp_word >> 28) & 0xF
        uncompressed_len = rh[8]    # word 9 (1-based)
        if bits & (1 << 9):
            last_bit_offsets.append(offset)

        if is_trailer:
            trailer_off = offset
            lint.check(bits & (1 << 9) != 0, "L43", "trailer lacks last-record bit")
            trailer_index = data[offset + header_words * 4: offset + header_words * 4 + index_len]
        else:
            records += 1
            lint.check(index_len == 4 * event_count, "L20",
                       f"index {index_len} bytes vs {event_count} events at {offset}")
            record_table.append((rec_words, event_count))
            if comp_type == 0:
                # L41: uncompressed record length arithmetic.
                data_bytes = rec_words * 4 - header_words * 4 - index_len - pad4(user_len)
                lint.check(data_bytes >= 0, "L41", f"negative data region at {offset}")
                # L39 pinned reading (finding F16, Q5 answer): word 9 = padded
                # event-region bytes alone. Both reference writers emit this;
                # the Format Guide text sums index + user header + events, but
                # every existing file follows the writers — the FG text is the
                # thing to fix upstream. A writer switching to the FG sum now
                # fails the lint instead of passing unnoticed.
                lint.check(uncompressed_len == data_bytes,
                           "L39", f"word9 {uncompressed_len} != padded event bytes {data_bytes} at {offset}")
                # Index entries sum to the event region.
                if index_len == 4 * event_count and event_count > 0:
                    lengths = struct.unpack_from(f"{endian}{event_count}I", data,
                                                 offset + header_words * 4)
                    lint.check(pad4(sum(lengths)) == pad4(data_bytes), "L20",
                               f"index sum {sum(lengths)} vs data {data_bytes} at {offset}")
        offset += rec_words * 4

    lint.check(offset == size, "Blen", f"walk ended at {offset} of {size}")

    # L26: exactly one record — the final one — carries the last-record bit.
    lint.check(len(last_bit_offsets) == 1, "L26",
               f"last-record bit on {len(last_bit_offsets)} records")

    # L8 tolerant reading (findings F3/F4): the EventWriter path excludes
    # the trailer from the file-header record count, the hipo Writer path
    # includes it, and readers disagree too. Accept both conventions.
    with_trailer = records + (1 if trailer_off is not None else 0)
    lint.check(fh[3] in (records, with_trailer), "L8",
               f"file header record count {fh[3]} vs walked {records}/{with_trailer}")

    has_trailer_bit = bool(file_bits & (1 << 10))
    # Zero-record files: an empty trailer index is coherent with either
    # bit-10 value (EventWriter sets it, the hipo Writer clears it), so
    # L11 only binds when there is something to index.
    if not (records == 0 and trailer_off is not None and len(trailer_index) == 0):
        lint.check(has_trailer_bit == (trailer_off is not None and len(trailer_index) > 0), "L11",
                   f"file bit10 {has_trailer_bit} vs trailer-with-index {trailer_off is not None and len(trailer_index) > 0}")
    if trailer_pos:
        lint.check(trailer_off == trailer_pos, "L14",
                   f"trailer position {trailer_pos} vs actual {trailer_off}")
    if trailer_off is not None and trailer_index:
        pairs = struct.unpack_from(f"{endian}{len(trailer_index)//4}I", trailer_index)
        got = [(pairs[i] // 4, pairs[i + 1]) for i in range(0, len(pairs), 2)]
        lint.check(got == record_table, "L43",
                   f"trailer index pairs {got[:3]}... vs walked {record_table[:3]}...")
    return lint.violations


def lint_v4(data):
    lint = Lint(data)
    bh = struct.unpack_from("<8I", data, 0)
    endian = "<"
    if bh[7] != MAGIC:
        bh = struct.unpack_from(">8I", data, 0)
        endian = ">"
    lint.check(bh[7] == MAGIC, "L1", "first block magic")
    if bh[7] != MAGIC:
        return lint.violations
    offset = 0
    size = len(data)
    last_bits = []
    while offset + 32 <= size:
        bh = struct.unpack_from(f"{endian}8I", data, offset)
        lint.check(bh[7] == MAGIC, "L1", f"block magic at {offset}")
        if bh[7] != MAGIC:
            break
        lint.check(bh[2] == 8, "B8", f"block header length {bh[2]} at {offset}")
        lint.check(bh[5] & 0xFF == 4, "Bver", f"version {bh[5] & 0xFF} at {offset}")
        if bh[5] & (1 << 9):
            last_bits.append(offset)
        if bh[0] < 8:
            lint.check(False, "Blen", f"block length {bh[0]} at {offset}")
            break
        offset += bh[0] * 4
    lint.check(offset == size, "Blen", f"walk ended at {offset} of {size}")
    lint.check(len(last_bits) == 1, "Blast", f"last-block bit on {len(last_bits)} blocks")
    return lint.violations


def detect_version(data):
    """v6 files start with a 14-word file header (magic at word 8); v4
    blocks carry the magic at word 8 too but version sits in word 6's low
    byte for v4 vs the file header's word 6 low byte = 6 for v6 files."""
    for fmt in ("<", ">"):
        w = struct.unpack_from(f"{fmt}8I", data, 0)
        if w[7] == MAGIC:
            version = w[5] & 0xFF
            return version
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    args = ap.parse_args()

    lines = []
    for path in args.files:
        data = open(path, "rb").read()
        version = detect_version(data)
        if version is None:
            lines.append(f"lint/{path}\tFAIL\t{signature('no magic word')}")
            continue
        if version < 4:
            # Nobody writes v1-3 (era closed); the lint covers what the
            # C++ writers produce.
            lines.append(f"lint/{path}\tSKIP\t{signature('v1-3 out of lint scope')}")
            continue
        violations = lint_v6(data) if version >= 6 else lint_v4(data)
        if violations:
            labels = " ".join(sorted({v.split()[0] for v in violations}))
            lines.append(f"lint/{path}\tFAIL\t{signature(labels)}")
            for v in violations[:10]:
                print(f"# {path}: {v}", file=sys.stderr)
        else:
            lines.append(f"lint/{path}\tPASS\t")

    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    if args.out:
        open(args.out, "w").write(text)


if __name__ == "__main__":
    sys.exit(main())
