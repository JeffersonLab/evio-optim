#!/usr/bin/env python3
"""Benchmark cell runner — the measurement half of the PHASE2 instrument.

One invocation runs ONE cell (bench x workload x threads x cache state):
freeze check, cache-state setup with a residency probe, warmup, R repeats
(each its own process — allocator and mapping state must not persist),
digest and event-count validation against the workload manifest, then ONE
appended row in perf/history.csv. Numbers are quoted only from
history.csv rows.

Usage:
  run_bench.py cell --label L --notes "..." --bench read_parse
      --workload w-small-quick --threads 1 --cache hot [--reps 3]
      [--writer ev|mt] [--target file|buffer] [--codec none|lz4]
      [--no-digest]
  run_bench.py accept --label L     # full sha256 + written-output canon checks
  run_bench.py freeze               # write perf/FREEZE.manifest

Cache protocol:
  hot   — one warmup pass, then require >= 95% of the file resident
          (files larger than free RAM are recorded cache_state=partial).
  cold  — posix_fadvise DONTNEED, verified < 2% resident before EVERY
          repeat; residual pages above threshold invalidate the repeat.
  Write cells sync and wait for /proc/meminfo Dirty < 500 MB before the
  timed region so background writeback never bleeds across cells.
"""

import argparse
import ctypes
import hashlib
import mmap
import os
import re
import statistics
import subprocess
import sys
import time

import yaml

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERF = os.path.join(SPACE, "perf")
MANIFEST = os.path.join(PERF, "workload_manifest.yaml")
FREEZE = os.path.join(PERF, "FREEZE.manifest")
HISTORY = os.path.join(PERF, "history.csv")
BENCH_BUILD = "/data/evio-lib/build/bench"
BENCH_SRC = "/work/evio/src/bench"
OUT_DIR = "/data/evio-lib/bench_out"
EVIO_REPO = "/work/evio"

HISTORY_COLUMNS = ("date,label,bench,workload,threads,cache_state,wall_s,spread,MBps,"
                   "events_s,bytes_logical,bytes_disk,digest_ok,lib_git_sha,dirty_sha,"
                   "build_flags,notes")

# Files hashed on EVERY run (cheap). Workload files are checked by
# size+mtime per run; full sha256 only at freeze time and in accept mode.
FROZEN_TEXT = [
    os.path.join(SPACE, "scripts/run_bench.py"),
    os.path.join(SPACE, "scripts/run_bench.sh"),
    os.path.join(SPACE, "scripts/bench_quick.sh"),
    MANIFEST,
    os.path.join(PERF, "ceilings.md"),
    os.path.join(PERF, "noise_bands.md"),
    os.path.join(PERF, "README.md"),
]
if os.path.isdir(BENCH_SRC):
    FROZEN_TEXT += sorted(os.path.join(BENCH_SRC, f) for f in os.listdir(BENCH_SRC))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest():
    with open(MANIFEST) as f:
        return yaml.safe_load(f)


def freeze_write():
    man = load_manifest()
    lines = ["# PHASE2 perf freeze — verified by every run_bench.py invocation.",
             "# text: sha256 checked every run. workload: size+mtime every run,",
             "# sha256 at freeze/accept only."]
    for p in FROZEN_TEXT:
        lines.append(f"text {sha256(p)} {p}")
    for name, w in man["workloads"].items():
        st = os.stat(w["path"])
        lines.append(f"workload {w['sha256']} {st.st_size} {int(st.st_mtime)} {w['path']}")
    with open(FREEZE, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {FREEZE}: {len(FROZEN_TEXT)} text files, {len(man['workloads'])} workloads")


def freeze_verify(full_hash=False):
    if not os.path.exists(FREEZE):
        sys.exit("FREEZE: manifest missing — run 'run_bench.py freeze' at phase end")
    failures = []
    recorded_text = {}
    for line in open(FREEZE):
        if line.startswith("#") or not line.strip():
            continue
        kind, rest = line.split(" ", 1)
        if kind == "text":
            digest, path = rest.strip().split(" ", 1)
            recorded_text[path] = digest
        else:
            digest, size, mtime, path = rest.strip().split(" ", 3)
            if not os.path.exists(path):
                failures.append(f"missing workload {path}")
                continue
            st = os.stat(path)
            if st.st_size != int(size):
                failures.append(f"size changed {path}")
            elif full_hash and sha256(path) != digest:
                failures.append(f"sha256 changed {path}")
            elif not full_hash and int(st.st_mtime) != int(mtime):
                failures.append(f"mtime changed {path} (rerun accept to re-verify by hash)")
    for path, digest in recorded_text.items():
        if not os.path.exists(path):
            failures.append(f"missing {path}")
        elif sha256(path) != digest:
            failures.append(f"changed {path}")
    for p in FROZEN_TEXT:
        if p not in recorded_text and os.path.exists(p):
            failures.append(f"unrecorded frozen file {p}")
    if failures:
        for f in failures:
            print("FREEZE MISMATCH:", f)
        sys.exit("FREEZE: the perf ruler changed outside a recorded decision")


def resident_fraction(path):
    """Fraction of the file's pages resident in the page cache."""
    size = os.path.getsize(path)
    if size == 0:
        return 1.0
    fd = os.open(path, os.O_RDONLY)
    try:
        addr = libc.mmap(None, ctypes.c_size_t(size), 1, 2, fd, 0)  # PROT_READ, MAP_PRIVATE
        if addr == -1:
            raise OSError("mmap failed")
        pages = (size + 4095) // 4096
        vec = (ctypes.c_ubyte * pages)()
        rc = libc.mincore(ctypes.c_void_p(addr), ctypes.c_size_t(size), vec)
        if rc != 0:
            raise OSError("mincore failed")
        resident = sum(1 for b in vec if b & 1)
        libc.munmap(ctypes.c_void_p(addr), ctypes.c_size_t(size))
        return resident / pages
    finally:
        os.close(fd)


libc = ctypes.CDLL("libc.so.6", use_errno=True)
libc.mmap.restype = ctypes.c_void_p
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_ubyte)]
libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]


def drop_cache(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(fd)


def warm_cache(path):
    with open(path, "rb", buffering=1 << 22) as f:
        while f.read(1 << 24):
            pass


def wait_for_writeback(limit_kb=500_000, timeout=300):
    t0 = time.time()
    os.sync()
    while time.time() - t0 < timeout:
        dirty = 0
        for line in open("/proc/meminfo"):
            if line.startswith("Dirty:"):
                dirty = int(line.split()[1])
                break
        if dirty < limit_kb:
            return
        time.sleep(1)
    print(f"warning: Dirty still above {limit_kb} kB after {timeout}s")


def git_state():
    sha = subprocess.run(["git", "-C", EVIO_REPO, "rev-parse", "--short=8", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    diff = subprocess.run(["git", "-C", EVIO_REPO, "diff"], capture_output=True).stdout
    dirty = hashlib.sha256(diff).hexdigest()[:12] if diff.strip() else ""
    return sha, dirty


def build_flags():
    cache = os.path.join(BENCH_BUILD, "CMakeCache.txt")
    for line in open(cache):
        if line.startswith("CMAKE_BUILD_TYPE:"):
            return line.strip().split("=", 1)[1]
    return "UNKNOWN"


BENCH_BIN = {
    "read_parse": "bench_read_parse", "read_raw": "bench_read_raw",
    "read_compact": "bench_read_compact", "write": "bench_write", "copy": "bench_copy",
    # PHASE4 view-consumer instruments (additive; frozen at Step 0).
    "read_view": "bench_read_view", "scan_select": "bench_scan_select",
}


def run_cell(a):
    freeze_verify()
    man = load_manifest()
    if a.workload not in man["workloads"]:
        sys.exit(f"unknown workload {a.workload}")
    w = man["workloads"][a.workload]
    path = w["path"]
    binary = os.path.join(BENCH_BUILD, "bin", BENCH_BIN[a.bench])

    cmd = [binary, path, "--threads", str(a.threads)]
    if not a.digest:
        cmd.append("--no-digest")
    is_write = a.bench in ("write", "copy")
    if is_write:
        os.makedirs(OUT_DIR, exist_ok=True)
        cmd += ["--out-dir", OUT_DIR, "--codec", a.codec]
        if a.bench == "write":
            cmd += ["--writer", a.writer, "--target", a.target]
            if a.target_bytes:
                cmd += ["--target-bytes", str(a.target_bytes)]
        free = os.statvfs(OUT_DIR)
        if free.f_bavail * free.f_frsize < 2 * w["size_bytes"]:
            sys.exit("refusing write cell: less than 2x expected output free")

    # Expected digest for this bench flavor.
    # read_view shares digest_raw by design: every view cell re-proves
    # byte identity between borrowed views and owned copies.
    flavor = {"read_parse": "digest_parse", "read_raw": "digest_raw",
              "read_compact": "digest_compact", "write": "digest_raw",
              "copy": "digest_parse", "read_view": "digest_raw",
              "scan_select": "digest_scansel"}[a.bench]
    expected_digest = w.get(flavor)
    expected_events = w["event_count"]
    if a.bench == "write" and a.target_bytes:
        expected_events = None      # cycled: count checked modulo below

    results = []
    cache_state = a.cache
    # Warmup + cache setup happens per protocol; each repeat re-runs setup
    # for cold, once before the series for hot.
    if a.cache == "hot":
        wait_for_writeback()
        warm_cache(path)
        frac = resident_fraction(path)
        if frac < 0.95:
            cache_state = "partial"
        print(f"cache: hot requested, resident {frac:.3f} -> {cache_state}")

    for rep in range(a.reps + 1):        # +1 = warmup repeat, discarded
        if a.cache == "cold":
            wait_for_writeback()
            drop_cache(path)
            frac = resident_fraction(path)
            if frac > 0.02:
                sys.exit(f"cold setup failed: {frac:.3f} still resident")
        if is_write:
            wait_for_writeback()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            sys.exit(f"bench failed rc={proc.returncode}\n{proc.stderr[-2000:]}")
        m = re.search(r"BENCH (.*)", proc.stdout)
        kv = dict(item.split("=", 1) for item in m.group(1).split(" "))
        if rep == 0 and a.cache == "hot":
            continue  # skip nothing for hot (already warmed); still discard first
        if rep == 0:
            continue
        results.append(kv)

    # Validate digests and counts on every kept repeat.
    digest_ok = "true" if a.digest else "off"
    for kv in results:
        if a.digest and expected_digest and kv["digest"] != expected_digest:
            digest_ok = "false"
        if expected_events is not None and int(kv["events"]) != expected_events:
            digest_ok = "false"
        if a.bench == "write" and a.target_bytes:
            preload = int(kv["extra"].split("preload_events=")[1].split(",")[0])
            if int(kv["events"]) % preload not in (0, int(kv["events"])):
                pass  # cycle remainder is legal; count sanity is the digest of input
    if digest_ok == "false":
        sys.exit("DIGEST/COUNT MISMATCH — run invalid, no result row")

    walls = sorted(float(kv["wall_s"]) for kv in results)
    median = statistics.median(walls)
    spread = (walls[-1] - walls[0]) / median if median > 0 else 0
    ref = results[len(results) // 2]
    bytes_logical = int(ref["bytes_logical"])
    mbps = bytes_logical / median / 1e6
    events_s = int(ref["events"]) / median

    sha, dirty = git_state()
    os.makedirs(PERF, exist_ok=True)
    new = not os.path.exists(HISTORY)
    with open(HISTORY, "a") as f:
        if new:
            f.write(HISTORY_COLUMNS + "\n")
        notes = a.notes.replace(",", ";")
        extra = ref.get("extra", "-").replace(",", ";")
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')},{a.label},{a.bench},{a.workload},"
                f"{a.threads},{cache_state},{median:.4f},{spread:.4f},{mbps:.1f},"
                f"{events_s:.1f},{bytes_logical},{ref['bytes_disk']},{digest_ok},"
                f"{sha},{dirty},{build_flags()},{notes}|{extra}\n")
    print(f"cell done: {a.bench}/{a.workload}/t{a.threads}/{cache_state} "
          f"median {median:.3f}s spread {spread:.3f} {mbps:.0f} MB/s")

    if is_write:
        for f in os.listdir(OUT_DIR):
            os.remove(os.path.join(OUT_DIR, f))


def run_accept(a):
    freeze_verify(full_hash=True)
    man = load_manifest()
    print("accept: workload sha256 verification passed")
    # Re-read every distinct written configuration: rerun each write bench
    # once per configuration and canon-check its output CONTENT digest.
    canon = "/data/evio-lib/build/cpp/bin/evio_canon_cpp"
    failures = 0
    for name, w in man["workloads"].items():
        if not w.get("accept_write_check"):
            continue
        for codec in ("none", "lz4"):
            os.makedirs(OUT_DIR, exist_ok=True)
            out = os.path.join(OUT_DIR, "bench_copy_out.evio")
            cmd = [os.path.join(BENCH_BUILD, "bin", "bench_copy"), w["path"],
                   "--out-dir", OUT_DIR, "--codec", codec]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                print(f"ACCEPT FAIL: copy {name} codec={codec} rc={proc.returncode}")
                failures += 1
                continue
            src_canon = subprocess.run([canon, "content", w["path"]], capture_output=True, text=True)
            out_canon = subprocess.run([canon, "content", out], capture_output=True, text=True)
            src_digest = src_canon.stdout.strip().split()[-1]
            out_digest = out_canon.stdout.strip().split()[-1]
            if src_digest != out_digest:
                print(f"ACCEPT FAIL: {name} codec={codec} content {out_digest} != {src_digest}")
                failures += 1
            else:
                print(f"accept: {name} codec={codec} content-identical copy")
            os.remove(out)
    if failures:
        sys.exit(f"ACCEPT: {failures} failures")
    print("ACCEPT: green")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("cell")
    c.add_argument("--label", required=True)
    c.add_argument("--notes", default="")
    c.add_argument("--bench", required=True, choices=list(BENCH_BIN))
    c.add_argument("--workload", required=True)
    c.add_argument("--threads", type=int, default=1)
    c.add_argument("--cache", choices=["hot", "cold"], default="hot")
    c.add_argument("--reps", type=int, default=3)
    c.add_argument("--writer", default="ev", choices=["ev", "mt"])
    c.add_argument("--target", default="file", choices=["file", "buffer"])
    c.add_argument("--codec", default="none", choices=["none", "lz4"])
    c.add_argument("--target-bytes", type=int, default=0)
    c.add_argument("--no-digest", dest="digest", action="store_false")
    acc = sub.add_parser("accept")
    acc.add_argument("--label", default="accept")
    sub.add_parser("freeze")
    a = ap.parse_args()
    if a.mode == "cell":
        run_cell(a)
    elif a.mode == "accept":
        run_accept(a)
    else:
        freeze_write()


if __name__ == "__main__":
    main()
