#!/usr/bin/env python3
"""Golden-set manifest generator.

Walks the generated golden cases, computes sha256 and canonical digests
(CONTENT and FULL via the frozen canon tools), and writes
space-evio-lib/golden_manifest/manifest.yaml. Regenerable: the manifest
in git makes tampering with /data/evio-lib/golden visible.

Digest tool selection: C++ canon by default; Java canon for gzip (the
cmake C++ build has no gzip — finding F12). Buffer dumps use --buffer
and carry CONTENT digests only.

Usage: manifest_gen.py
"""

import glob
import hashlib
import os
import subprocess
import sys

GOLDEN = "/data/evio-lib/golden"
CASES_DIRS = {"cpp": f"{GOLDEN}/cases/cpp", "java": f"{GOLDEN}/cases/java"}
CANON_CPP = "/data/evio-lib/build/cpp/bin/evio_canon_cpp"
JAVA_HOME = glob.glob("/data/evio-lib/tools/jdk-*")[0]
CANON_JAVA = [f"{JAVA_HOME}/bin/java", "-cp",
              "/work/space-evio-lib-23/scripts/java:/work/evio/java/jars/jevio-6.2.0-all.jar",
              "EvioCanon"]
OUT = "/work/space-evio-lib-23/golden_manifest/manifest.yaml"

# case name -> (description, feature leaves covered — numbers from feature_tree.md)
CASES = {
    "basic_le.evio":    ("v6 uncompressed LE, 18-event trap set", "2,4,16,17,18,19,26,74,75,77,78,79,80,83,84,85,86,87,89"),
    "basic_be.evio":    ("v6 uncompressed BE, same content", "1,3,16,17,18,19,26,74,82"),
    "lz4_le.evio":      ("v6 LZ4", "36,37"),
    "lz4best_le.evio":  ("v6 LZ4_BEST", "36,38"),
    "gzip_le.evio":     ("v6 gzip, Java-only writer (F12)", "36,39"),
    "dict_le.evio":     ("v6 with dictionary", "41,42,43"),
    "first_le.evio":    ("v6 with first event", "47,48"),
    "dictfirst_le.evio": ("v6 dictionary + first event together", "41,42,43,47,48"),
    "manyrec_le.evio":  ("many records (2 events/record)", "16,20"),
    "zeroev_le.evio":   ("zero-event file (hipo Writer — F9)", "21"),
    "deepnest_le.evio": ("12-deep bank nesting", "72,75"),
    "hugeev_le.evio":   ("one 40 MB event exceeding the record buffer", "22"),
    "append_le.evio":   ("written, closed, reopened in append mode", "13"),
    "split_le_1.evio.0": ("split output, file 0 (Java-only — F10)", "14,15"),
    "split_le_1.evio.1": ("split output, file 1 (Java-only — F10)", "14,15"),
    "v4_le.evio":       ("v4 container LE (EventWriterV4)", "90,91,93,96"),
    "v4_be.evio":       ("v4 container BE", "90,91,93,96"),
    "v4dict_le.evio":   ("v4 container with dictionary in first block", "90,91,92,93,96"),
    "buffer_evw_le.dump": ("EventWriter-to-buffer record stream", "33"),
    "buffer_evw_dict_le.dump": ("EventWriter-to-buffer with dictionary in record user header", "22,33,58"),
    "writer_traileridx_le.evio": ("hipo Writer, trailer WITH index", "23,24"),
    "writer_noidx_le.evio": ("hipo Writer, trailer WITHOUT index", "23,25"),
    "hipo_le.evio":     ("HIPO-flavored file header", "8"),
    "v13_legacy.evio":  ("v1-3 legacy: 8192-word blocks, spanning event (python generator)", "95"),
}

JAVA_ONLY = {"gzip_le.evio", "split_le_1.evio.0", "split_le_1.evio.1"}
GENERATOR = {
    "cpp": "evio/src/utils/cpp/golden_gen.cpp (golden_gen <dir>)",
    "java": "space-evio-lib/scripts/java/GoldenGen.java (java GoldenGen <dir>)",
    "python": "space-evio-lib/scripts/gen_v13.py",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon(path, use_java, buffer_mode):
    digests = {}
    for profile in (["content"] if buffer_mode else ["content", "full"]):
        cmd = (CANON_JAVA if use_java else [CANON_CPP]) + ["--profile", profile]
        if buffer_mode:
            cmd.append("--buffer")
        cmd.append(path)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            return None, f"canon failed: {result.stderr.strip()[:120]}"
        for line in result.stdout.splitlines():
            if line.startswith("eventcount "):
                digests["events"] = int(line.split()[1])
            if line.startswith("digest "):
                digests[line.split()[1]] = line.split("sha256=")[1]
    return digests, None


def main():
    lib_sha = subprocess.run(["git", "-C", "/work/evio", "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
    rows = []
    problems = []
    for gen in ("cpp", "java"):
        base = CASES_DIRS[gen]
        for name in sorted(os.listdir(base)):
            if name not in CASES:
                problems.append(f"unexpected file not in case table: {gen}/{name}")
                continue
            if gen == "cpp" and name in JAVA_ONLY:
                problems.append(f"java-only case unexpectedly present in cpp dir: {name}")
                continue
            path = f"{base}/{name}"
            desc, leaves = CASES[name]
            # gzip: C++ has no gzip (F12); hipo: C++ EvioReader refuses HIPO headers by design
            use_java = name.startswith("gzip") or name.startswith("hipo")
            buffer_mode = name.endswith(".dump")
            digests, err = canon(path, use_java, buffer_mode)
            if err:
                problems.append(f"{gen}/{name}: {err}")
                continue
            rows.append({
                "path": f"cases/{gen}/{name}",
                "case": name,
                "description": desc,
                "generator": GENERATOR[gen],
                "seed": "deterministic fixed content (no seed)",
                "lib_git_sha": lib_sha,
                "leaves": leaves,
                "sha256": sha256_file(path),
                "event_count": digests.get("events"),
                "digest_content": digests.get("CONTENT"),
                "digest_full": digests.get("FULL", "n/a (buffer dump)"),
            })
    # the python-generated v1-3 sample sits at the golden root
    v13 = f"{GOLDEN}/cases/v13_legacy.evio"
    digests, err = canon(v13, False, False)
    if err:
        problems.append(f"v13_legacy: {err}")
    else:
        desc, leaves = CASES["v13_legacy.evio"]
        rows.append({
            "path": "cases/v13_legacy.evio",
            "case": "v13_legacy.evio",
            "description": desc,
            "generator": GENERATOR["python"],
            "seed": "deterministic fixed content (no seed)",
            "lib_git_sha": "n/a (spec-derived, no library involved)",
            "leaves": leaves,
            "sha256": sha256_file(v13),
            "event_count": digests.get("events"),
            "digest_content": digests.get("CONTENT"),
            "digest_full": digests.get("FULL"),
        })

    with open(OUT, "w") as f:
        f.write("# Golden-set manifest — regenerable via golden_gen, GoldenGen and\n")
        f.write("# gen_v13.py; digests per the frozen CANON_FORMAT.md.\n")
        f.write(f"lib_git_sha: {lib_sha}\n")
        f.write(f"golden_root: {GOLDEN}\n")
        f.write("files:\n")
        for r in rows:
            f.write(f"  - path: {r['path']}\n")
            for k in ("case", "description", "generator", "seed", "lib_git_sha",
                      "leaves", "sha256", "event_count", "digest_content", "digest_full"):
                f.write(f"    {k}: {r[k]}\n")
    print(f"wrote {OUT}: {len(rows)} rows")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
