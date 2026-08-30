#!/usr/bin/env python3
"""Verify golden and corpus files against their PHASE0 manifests.

Modes:
  --quick  files exist and sizes match the sizes sidecar (written by the
           first --hash run); missing sidecar downgrades to existence.
  --hash   full sha256 of every manifested file (the Step 0 / --full gate
           check). Writes/refreshes the sizes sidecar on success.

Exit 0 = all verified; 1 = any mismatch (each printed as MISMATCH line).
The manifests are the PHASE0 hand-written YAML; rows are parsed by their
fixed "key: value" indentation, no YAML library needed.
"""

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFESTS = [os.path.join(SPACE, "golden_manifest", "manifest.yaml"),
             os.path.join(SPACE, "golden_manifest", "corpus.yaml")]
SIZES_SIDECAR = os.path.join(SPACE, "golden_manifest", "file_sizes.json")
GOLDEN_ROOT = "/data/evio-lib/golden"


def manifest_rows(path):
    """Yields (file_path, sha256) from a PHASE0 manifest. manifest.yaml rows
    are relative to the golden root; corpus.yaml rows are absolute."""
    current = None
    for line in open(path):
        stripped = line.strip()
        if stripped.startswith("- path: "):
            current = stripped[len("- path: "):]
            if not current.startswith("/"):
                current = os.path.join(GOLDEN_ROOT, current)
        elif stripped.startswith("sha256: ") and current:
            yield current, stripped[len("sha256: "):]
            current = None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return path, h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--quick", action="store_true")
    mode.add_argument("--hash", action="store_true")
    args = ap.parse_args()

    rows = []
    for m in MANIFESTS:
        rows.extend(manifest_rows(m))
    print(f"manifested files: {len(rows)}")

    failures = 0
    missing = [p for p, _ in rows if not os.path.exists(p)]
    for p in missing:
        print(f"MISMATCH missing: {p}")
        failures += 1

    present = [(p, want) for p, want in rows if os.path.exists(p)]

    if args.quick:
        sizes = {}
        if os.path.exists(SIZES_SIDECAR):
            sizes = json.load(open(SIZES_SIDECAR))
        else:
            print("note: sizes sidecar absent, existence check only")
        for p, _ in present:
            if p in sizes and os.path.getsize(p) != sizes[p]:
                print(f"MISMATCH size: {p} ({os.path.getsize(p)} != {sizes[p]})")
                failures += 1
    else:
        with ProcessPoolExecutor(max_workers=8) as pool:
            for (p, want), (_, got) in zip(present, pool.map(sha256_file, [p for p, _ in present])):
                if got != want:
                    print(f"MISMATCH sha256: {p}")
                    print(f"  manifest {want}")
                    print(f"  computed {got}")
                    failures += 1
        if failures == 0:
            json.dump({p: os.path.getsize(p) for p, _ in present},
                      open(SIZES_SIDECAR, "w"), indent=0)
            print(f"sizes sidecar written: {SIZES_SIDECAR}")

    verdict = "MANIFEST VERIFY: ALL PASS" if failures == 0 else f"MANIFEST VERIFY: {failures} FAILURES"
    print(verdict)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
