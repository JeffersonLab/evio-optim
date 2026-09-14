#!/usr/bin/env python3
"""Coverage map: feature-tree leaf → the tests and harness cells covering
it, or the explicit waiver. Written to reports/phase1_coverage.md.

Sources:
- notes/feature_tree.md — the frozen 96-leaf list (leaf number, text,
  scope tag).
- src/test/catch/*.cpp — TEST_CASE tags of the form [leafNN].
- the harness cell table below — cross_check.py cell kinds cover whole
  leaf groups (a FULL-profile digest comparison exercises the container
  and payload leaves of every file it reads).
- the waiver table below — leaves no C++ public API reaches, each
  carrying a finding or question number. The gap counts by reason go
  into phase1_report.md; the user vetoes deferrals between runs.
"""

import glob
import os
import re
import sys

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATCH_DIR = "/work/evio/src/test/catch"
OUT = os.path.join(SPACE, "reports", "phase1_coverage.md")

# Harness coverage: cell-kind prefix -> leaves it exercises. The canon
# FULL/CONTENT digests decode every payload type and walk the container
# per CANON_FORMAT.md, so a green read-full cell over a file covers the
# leaves that file's manifest row lists.
HARNESS_COVERS = {
    "read-full golden set": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 16, 19, 20, 21, 23,
                             25, 26, 28, 29, 30, 31, 32, 34, 35, 36, 37, 43, 44, 45, 46, 47,
                             69, 70, 71, 72, 73, 74, 75, 77, 78, 79, 80, 82, 83, 84, 85, 86,
                             87, 88, 89, 90],
    "read-buffer dumps (leaf 22/33/58 framing)": [22, 33, 58],
    "read-shared C referee": [1, 2, 3, 69, 74],
    "roundtrip cells (v13->v6, v4->v6, dict, first)": [48, 56, 68, 81],
    "write-equiv WriterMT": [35, 36, 42],
    "lint (framing fields)": [1, 6, 7, 8, 11, 12, 14, 19, 20, 21, 23, 26, 39, 41, 43],
    "corpus cells (SRO realistic payloads)": [27, 57],
}

WAIVERS = {
    12: "file-header pad1 nonzero only in HIPO practice; written path covered by lint on hipo_le — remaining write variants deferred (Q10)",
    15: "extended file header: defined by spec, never implemented by any library (capabilities.yaml na) — nothing to call",
    17: "file-level index array: no library writes it; reading covered by hipo_le golden case",
    18: "file user header beyond dictionary/first-event: no public writer emits one (capabilities na)",
    24: "pad2 != 0 is HIPO-only practice; evio writers pin pad2 = 0 (lint checks it)",
    38: "compressed-region layout is validated indirectly (LZ4 round trips + lint arithmetic); direct byte-level check deferred (Q10)",
    40: "mixed compression across records: no writer API emits it; readers covered per-codec",
    49: "split-at-threshold write crashes (F10) — cells return after the fix flips the split test",
    50: "$(ENV) substitution in split names — deferred to the long tail (Q10)",
    51: "%s runType substitution — deferred (Q10)",
    52: "split %d naming covered by the F10 split test's base name; full 8-case matrix deferred (Q10)",
    53: "8-case substitution algorithm — deferred (Q10)",
    54: "splitNumber/splitIncrement stepping — deferred (Q10)",
    55: "split number in file header word 2 — checked implicitly when the F10 fix lands",
    59: None,  # covered by [dict] tests
    64: "dictionary duplicate handling — Java-defined behavior; C++ parse covered by dict round trip (Q6)",
    65: "<description> sub-element — deferred (Q10)",
    66: "matching priority exact->tag-only->range — EvioXMLDictionary unit coverage deferred (Q10)",
    67: "dictionary embedded in larger XML — deferred (Q10)",
    76: "type 0x40 removal is a spec statement, not an API behavior",
    91: "composite swap round trip covered for same-order; opposite-order write blocked by F5 scope in C",
    92: "network/socket transport: no test harness socket peer this phase (Q10)",
    93: "random access via memory map — EvioCompactReader file path dead (F19); revisit after fix",
    94: "v4 first-event write path — EventWriterV4 has no firstEvent argument (capabilities hole)",
    95: "v1-3 write: era closed, no library writes it (matrix hole by design)",
    96: "documented-error taxonomy: the malformed-input tests pin behavior; full error-code table deferred (Q10)",
}


def leaves_from_tree():
    leaves = {}
    for line in open(os.path.join(SPACE, "notes", "feature_tree.md")):
        m = re.match(r"- \[C\*?\] (\d+)\. (.+)", line.strip())
        if m:
            leaves[int(m.group(1))] = m.group(2)
    return leaves


def test_tags():
    covers = {}
    for path in glob.glob(CATCH_DIR + "/*.cpp"):
        src = open(path).read()
        for m in re.finditer(r'TEST_CASE\("([^"]+)",\s*\n?\s*"(\[[^)]+)"\)', src):
            name, tags = m.group(1), m.group(2)
            for leaf in re.findall(r"\[leaf(\d+)\]", tags):
                covers.setdefault(int(leaf), []).append(name)
    return covers


def main():
    leaves = leaves_from_tree()
    tests = test_tags()
    harness = {}
    for label, ls in HARNESS_COVERS.items():
        for l in ls:
            harness.setdefault(l, []).append(label)

    covered_t = covered_h = waived = gaps = 0
    lines = ["# PHASE1 coverage map — leaf → net coverage",
             "",
             "Generated by scripts/coverage_map.py. Tests cite leaves via",
             "[leafNN] tags; harness kinds cover leaf groups (see the script's",
             "table); remaining leaves carry explicit waivers with a finding or",
             "question number.",
             ""]
    for n in sorted(leaves):
        t = tests.get(n, [])
        h = harness.get(n, [])
        w = WAIVERS.get(n)
        if t:
            covered_t += 1
            src = "tests: " + "; ".join(sorted(set(t))[:3])
            if h:
                src += " + harness"
        elif h:
            covered_h += 1
            src = "harness: " + "; ".join(h[:2])
        elif w:
            waived += 1
            src = "WAIVED — " + w
        else:
            gaps += 1
            src = "GAP — no coverage and no waiver"
        lines.append(f"- **{n}.** {leaves[n][:80]} — {src}")

    lines += ["",
              f"Totals: {len(leaves)} leaves — {covered_t} test-covered, "
              f"{covered_h} harness-covered, {waived} waived, {gaps} GAPS.",
              ""]
    open(OUT, "w").write("\n".join(lines))
    print(f"{OUT}: {covered_t} test, {covered_h} harness, {waived} waived, {gaps} gaps")
    return 0 if gaps == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
