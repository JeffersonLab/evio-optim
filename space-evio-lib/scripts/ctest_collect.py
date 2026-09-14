#!/usr/bin/env python3
"""Convert a ctest JUnit XML report into gate results lines.

Usage: ctest_collect.py junit.xml results.tsv

One `ctest/<test name>  verdict  signature` line per testcase:
PASS for passed, SKIP for disabled/skipped, FAIL otherwise, with the
failure signature computed like the harness's (normalized text hash) so
gate_expected.yaml can pin an expected failure's exact shape.
"""

import hashlib
import re
import sys
import xml.etree.ElementTree as ET


def signature(text):
    norm = re.sub(r"Randomness seeded to: \d+", "SEED", text)
    norm = re.sub(r"signal \d+", "signal N", norm)
    norm = re.sub(r"0x[0-9a-fA-F]+", "0xADDR", norm)
    norm = re.sub(r":\d+", ":LINE", norm)
    norm = re.sub(r"(/[\w.+-]+)+", "/PATH", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def main():
    junit, out = sys.argv[1], sys.argv[2]
    root = ET.parse(junit).getroot()
    lines = []
    for case in root.iter("testcase"):
        name = case.get("name")
        status = case.get("status", "")
        if status in ("run", "passed"):
            verdict, sig = "PASS", ""
        elif status in ("disabled", "notrun", "skipped"):
            verdict, sig = "SKIP", signature("skipped " + name)
        else:
            output = "".join(el.text or "" for el in case)
            verdict, sig = "FAIL", signature(f"exit {status}\n" + output[-4000:])
        lines.append(f"ctest/{name}\t{verdict}\t{sig}")
    with open(out, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{len(lines)} ctest results -> {out}")


if __name__ == "__main__":
    sys.exit(main())
