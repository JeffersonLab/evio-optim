#!/usr/bin/env python3
"""Extract deduplicated race signatures from a ThreadSanitizer log.

A signature is the warning kind plus the first three evio:: frames of
each stack in the report (symbols only — no line numbers, so a pure
line-shift never reads as a new race). Output: one sorted signature per
line — the format tsan_baseline.txt stores and run_gate.sh --tsan-mt
compares against.

Usage: tsan_signatures.py <tsan-log> [more logs...]
"""

import re
import sys


def signatures(text):
    sigs = set()
    # Reports start with "WARNING: ThreadSanitizer: <kind> ..." and end
    # with the SUMMARY line.
    for m in re.finditer(r"WARNING: ThreadSanitizer: ([^\n(]+).*?(?=SUMMARY:)", text, re.S):
        block = m.group(0)
        kind = m.group(1).strip()
        frames = re.findall(r"#\d+ (evio::[\w:~<>, ]+)\(", block)
        top = list(dict.fromkeys(frames))[:3]
        sigs.add(f"{kind} | " + (" <- ".join(top) if top else "(no evio frames)"))
    return sigs


def main():
    sigs = set()
    for path in sys.argv[1:]:
        sigs |= signatures(open(path, errors="replace").read())
    for s in sorted(sigs):
        print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
