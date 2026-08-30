#!/usr/bin/env python3
"""The correctness net's freeze manifest — net_freeze.manifest.

`generate` records sha256 of every file the gate's verdicts depend on:
the Catch2 test sources, the harness, the lint, the canon tool sources,
the gate scripts, both ledgers, capabilities.yaml, tsan_baseline.txt
and the two PHASE0 data manifests. `verify` (run by run_gate.sh before
every run) recomputes and refuses on any mismatch — a changed ruler is
a broken ruler until the change is its own recorded decision.

The one sanctioned exception (PHASE3's additive-API rule): tests under
src/test/catch_additive/ are hashed and APPENDED here as part of that
experiment's commit; existing entries stay verified unchanged.
gate_additive.yaml itself is tracked like every other file — its update
and this manifest's update travel in the same commit.

Usage: net_freeze.py generate | verify
"""

import glob
import hashlib
import os
import sys

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(SPACE, "net_freeze.manifest")

FIXED_FILES = [
    "scripts/cross_check.py",
    "scripts/cross_check.yaml",
    "scripts/lint_framing.py",
    "scripts/gate_compare.py",
    "scripts/ctest_collect.py",
    "scripts/verify_manifests.py",
    "scripts/tsan_signatures.py",
    "scripts/net_freeze.py",
    "scripts/run_gate.sh",
    "scripts/gate_selftest/run_selftest.sh",
    "scripts/evio_canon_c.c",
    "scripts/java/EvioCanon.java",
    "gate_expected.yaml",
    "gate_additive.yaml",
    "notes/capabilities.yaml",
    "tsan_baseline.txt",
    "golden_manifest/manifest.yaml",
    "golden_manifest/corpus.yaml",
]

GLOBS = [
    "/work/evio/src/test/catch/*.cpp",
    "/work/evio/src/test/catch/*.h",
    "/work/evio/src/test/catch/CMakeLists.txt",
    "/work/evio/src/test/catch_additive/*.cpp",     # PHASE3's additive dir
    "/work/evio/src/utils/cpp/evio_canon_cpp.cpp",
    "/work/evio/src/utils/cpp/canon_sha256.h",
    "/work/evio/src/utils/cpp/golden_trap_set.h",
    "/work/evio/src/utils/cpp/write_matrix.cpp",
    "/work/evio/src/utils/cpp/evio_rewrite.cpp",
]


def file_list():
    files = [os.path.join(SPACE, f) for f in FIXED_FILES]
    for g in GLOBS:
        files.extend(sorted(glob.glob(g)))
    return files


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def generate():
    with open(MANIFEST, "w") as out:
        out.write("# Frozen correctness net — verified by run_gate.sh before every run.\n")
        out.write("# Regenerate ONLY as its own recorded decision (a question number or\n")
        out.write("# the PHASE3 additive-append rule in the commit message).\n")
        for path in file_list():
            out.write(f"{sha256(path)}  {path}\n")
    print(f"wrote {MANIFEST}: {len(file_list())} files")


def verify():
    if not os.path.exists(MANIFEST):
        print("NET FREEZE: manifest missing")
        return 1
    recorded = {}
    for line in open(MANIFEST):
        if line.startswith("#") or not line.strip():
            continue
        digest, path = line.strip().split("  ", 1)
        recorded[path] = digest
    failures = 0
    current = set(file_list())
    for path, digest in recorded.items():
        if not os.path.exists(path):
            print(f"NET FREEZE MISMATCH: missing {path}")
            failures += 1
        elif sha256(path) != digest:
            print(f"NET FREEZE MISMATCH: changed {path}")
            failures += 1
    for path in sorted(current - set(recorded)):
        print(f"NET FREEZE MISMATCH: unrecorded net file {path}")
        failures += 1
    if failures:
        print(f"NET FREEZE: {failures} mismatches — the ruler changed outside a recorded decision")
        return 1
    print(f"NET FREEZE: verified {len(recorded)} files")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("generate", "verify"):
        sys.exit(__doc__)
    sys.exit(generate() if sys.argv[1] == "generate" else verify())
