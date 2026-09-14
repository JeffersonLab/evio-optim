#!/usr/bin/env python3
"""Deterministic evio v1-3 legacy sample generator (feature leaf 95).

Written from the spec (Users Guide ch. 10, "Versions 1-3"): fixed
8192-word blocks, 8-word headers {Block Length, Block Number,
Header Length, Start, End, Version, Reserved, Magic}, events SPAN block
boundaries; Start is the word offset (from block start) of the first
event header starting in the block; End is the number of valid words.
No library can write this era — this generator exists so the v1-3 read
branch stays covered.

Layout (little-endian, version 3, 2 blocks of 8192 words):
  block 1: ev1 (6 words, uint32 bank) + first 8178 words of ev2
  block 2: remaining 824 words of ev2 (9002 words total, spans the
           boundary) + ev3 (6 words) + zero padding; End = 838

Usage: gen_v13.py <output-file>
"""

import struct
import sys

BLOCK_WORDS = 8192
MAGIC = 0xC0DA0100
VERSION = 3


def bank(tag, num, data_words):
    """uint32 bank: [length, tag|type|num, data...]; length excludes itself."""
    header2 = (tag << 16) | (0x01 << 8) | num
    return [len(data_words) + 1, header2] + data_words


def main(path):
    ev1 = bank(0x601, 1, [11, 22, 33, 44])
    ev2 = bank(0x602, 2, [(i * 2654435761) & 0xFFFFFFFF for i in range(9000)])
    ev3 = bank(0x603, 3, [7, 8, 9, 10])
    assert len(ev1) == 6 and len(ev2) == 9002 and len(ev3) == 6

    body1_capacity = BLOCK_WORDS - 8
    block1_events = ev1 + ev2[: body1_capacity - len(ev1)]
    spill = ev2[body1_capacity - len(ev1):]
    assert len(spill) == 824

    block2_payload = spill + ev3
    end2 = 8 + len(block2_payload)
    block2_events = block2_payload + [0] * (BLOCK_WORDS - end2)

    header1 = [BLOCK_WORDS, 1, 8, 8, BLOCK_WORDS, VERSION, 0, MAGIC]
    # Start of block 2 points at ev3 — the first event HEADER in the block.
    header2 = [BLOCK_WORDS, 2, 8, 8 + len(spill), end2, VERSION, 0, MAGIC]

    words = header1 + block1_events + header2 + block2_events
    assert len(words) == 2 * BLOCK_WORDS

    with open(path, "wb") as f:
        f.write(struct.pack("<%dI" % len(words), *words))
    print(f"wrote {path}: 3 events, event 2 spans the block boundary, {len(words) * 4} bytes")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: gen_v13.py <output-file>")
    main(sys.argv[1])
