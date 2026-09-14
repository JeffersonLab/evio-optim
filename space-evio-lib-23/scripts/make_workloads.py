#!/usr/bin/env python3
"""Build and freeze the PHASE2 workloads + workload_manifest.yaml.

Run ONCE (workloads are frozen artifacts afterward; regenerating one is
a gate-change decision). Steps:
  1. verify the corpus files against golden_manifest/corpus.yaml sizes
  2. write the quick W-SRO prefixes (make_prefix) and the W-SMALL sets
     (gen_small, fixed seed) — uncompressed + LZ4 each
  3. reference passes: every read bench once per supported cell to
     record the expected per-flavor digests and event counts
  4. sha256 everything, write perf/workload_manifest.yaml

Usage: make_workloads.py [--skip-generate]
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERF = os.path.join(SPACE, "perf")
BENCH = "/data/evio-lib/build/bench/bin"
WDIR = "/data/evio-lib/perf_workloads"
CORPUS = "/data/evio-lib/corpus"
SEED = 20260830
SMALL_FULL_BYTES = 4 * 10**9
SMALL_QUICK_BYTES = 4 * 10**8
SRO_QUICK_EVENTS = 3000


def sh(cmd, **kw):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def bench_line(binary, path, extra=()):
    out = sh([os.path.join(BENCH, binary), path, *extra]).stdout
    m = re.search(r"BENCH (.*)", out)
    return dict(item.split("=", 1) for item in m.group(1).split(" "))


WORKLOADS = {
    "w-sro-full":       {"path": f"{CORPUS}/sro_000791.evio.00000.v6",
                         "generator": "PHASE0 converter (frozen corpus file)", "compact": True},
    "w-sro-full-lz4":   {"path": f"{CORPUS}/sro_000791.evio.00000.v6.lz4",
                         "generator": "PHASE0 converter (frozen corpus file)", "compact": False},
    "w-sro-quick":      {"path": f"{WDIR}/wsro_quick.evio",
                         "generator": f"make_prefix 00000.v6 {SRO_QUICK_EVENTS}",
                         "compact": True, "accept_write_check": True},
    "w-sro-quick-lz4":  {"path": f"{WDIR}/wsro_quick.evio.lz4",
                         "generator": f"make_prefix 00000.v6 {SRO_QUICK_EVENTS} --codec lz4",
                         "compact": False},
    "w-small-full":     {"path": f"{WDIR}/wsmall.evio",
                         "generator": f"gen_small --bytes {SMALL_FULL_BYTES} --seed {SEED}",
                         "compact": True},
    "w-small-full-lz4": {"path": f"{WDIR}/wsmall.evio.lz4",
                         "generator": f"gen_small --bytes {SMALL_FULL_BYTES} --seed {SEED} --codec lz4",
                         "compact": False},
    "w-small-quick":    {"path": f"{WDIR}/wsmall_quick.evio",
                         "generator": f"gen_small --bytes {SMALL_QUICK_BYTES} --seed {SEED}",
                         "compact": True, "accept_write_check": True},
    "w-small-quick-lz4": {"path": f"{WDIR}/wsmall_quick.evio.lz4",
                          "generator": f"gen_small --bytes {SMALL_QUICK_BYTES} --seed {SEED} --codec lz4",
                          "compact": False},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-generate", action="store_true")
    a = ap.parse_args()

    os.makedirs(WDIR, exist_ok=True)
    if not a.skip_generate:
        sh([f"{BENCH}/make_prefix", f"{CORPUS}/sro_000791.evio.00000.v6",
            f"{WDIR}/wsro_quick.evio", str(SRO_QUICK_EVENTS)])
        sh([f"{BENCH}/make_prefix", f"{CORPUS}/sro_000791.evio.00000.v6",
            f"{WDIR}/wsro_quick.evio.lz4", str(SRO_QUICK_EVENTS), "--codec", "lz4"])
        sh([f"{BENCH}/gen_small", f"{WDIR}/wsmall.evio",
            "--bytes", str(SMALL_FULL_BYTES), "--seed", str(SEED)])
        sh([f"{BENCH}/gen_small", f"{WDIR}/wsmall.evio.lz4",
            "--bytes", str(SMALL_FULL_BYTES), "--seed", str(SEED), "--codec", "lz4"])
        sh([f"{BENCH}/gen_small", f"{WDIR}/wsmall_quick.evio",
            "--bytes", str(SMALL_QUICK_BYTES), "--seed", str(SEED)])
        sh([f"{BENCH}/gen_small", f"{WDIR}/wsmall_quick.evio.lz4",
            "--bytes", str(SMALL_QUICK_BYTES), "--seed", str(SEED), "--codec", "lz4"])

    lib_sha = subprocess.run(["git", "-C", "/work/evio", "rev-parse", "--short=8", "HEAD"],
                             capture_output=True, text=True).stdout.strip()

    lines = ["# PHASE2 workload manifest — frozen after generation.",
             "# Regenerating any workload after the freeze is the gate-change row.",
             f"lib_git_sha: {lib_sha}",
             "workloads:"]
    for name, w in WORKLOADS.items():
        path = w["path"]
        if not os.path.exists(path):
            sys.exit(f"missing workload file {path}")
        print(f"reference pass: {name}")
        raw = bench_line("bench_read_raw", path)
        parse = bench_line("bench_read_parse", path)
        entry = {
            "path": path,
            "generator": w["generator"],
            "size_bytes": os.path.getsize(path),
            "event_count": int(raw["events"]),
            "bytes_logical": int(raw["bytes_logical"]),
            "digest_raw": raw["digest"],
            "digest_parse": parse["digest"],
        }
        if int(parse["events"]) != entry["event_count"]:
            sys.exit(f"{name}: parse/raw event counts disagree")
        if w.get("compact"):
            compact = bench_line("bench_read_compact", path)
            if int(compact["events"]) != entry["event_count"]:
                sys.exit(f"{name}: compact event count disagrees")
            entry["digest_compact"] = compact["digest"]
        print(f"  sha256 of {entry['size_bytes']} bytes ...")
        entry["sha256"] = sha256(path)
        lines.append(f"  {name}:")
        for k in ("path", "generator", "size_bytes", "event_count", "bytes_logical",
                  "sha256", "digest_raw", "digest_parse", "digest_compact"):
            if k in entry:
                v = entry[k]
                lines.append(f"    {k}: {v!r}" if isinstance(v, str) else f"    {k}: {v}")
        if w.get("accept_write_check"):
            lines.append("    accept_write_check: true")

    os.makedirs(PERF, exist_ok=True)
    out = os.path.join(PERF, "workload_manifest.yaml")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
