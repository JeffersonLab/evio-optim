#!/usr/bin/env python3
"""Corpus manifest generator — golden_manifest/corpus.yaml.

Rows per converted SRO file: source, converter commit, lib_git_sha,
truncated-tail accounting (from the convert logs), sha256, event count
and canonical digests. CONTENT digests come from the validation canon
outputs; the FULL digest is composed per CANON_FORMAT.md from the
CONTENT lines plus a directly-walked container line (the C++ canon
cannot read >= 4 GiB v6 files — finding F11 — and re-running the Java
canon for one extra line is waste).

Run after validate_corpus.sh has passed.
"""

import hashlib
import os
import re
import struct
import subprocess
import sys

CORPUS = "/data/evio-lib/corpus"
LOGS = "/data/evio-lib/logs"
VALIDATE = "/data/evio-lib/tmp/validate"
OUT = "/work/space-evio-lib-23/golden_manifest/corpus.yaml"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def count_records(path):
    """v6 record count excluding the trailer, per CANON_FORMAT.md."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = struct.unpack("<14I", f.read(56))
        assert head[7] == 0xC0DA0100
        offset = head[2] * 4 + head[4] + ((head[6] + 3) & ~3)
        count = 0
        while offset + 32 <= size:
            f.seek(offset)
            rh = struct.unpack("<8I", f.read(32))
            rec_bytes = rh[0] * 4
            if rec_bytes < 32 or offset + rec_bytes > size:
                break
            if (rh[5] >> 28) & 0xF not in (3, 7):
                count += 1
            offset += rec_bytes
    return count


def summary(log):
    text = open(log).read()
    return dict(re.findall(r"(\w+)=(\S+)", text.splitlines()[-1]))


def canon_lines(canon_path):
    """Returns (eventcount, content_digest, digest-input lines)."""
    lines = []
    content_digest = None
    events = None
    for line in open(canon_path):
        if line.startswith(("dictionary ", "firstevent ", "eventcount ", "event ")):
            lines.append(line)
        if line.startswith("eventcount "):
            events = int(line.split()[1])
        if line.startswith("digest CONTENT"):
            content_digest = line.split("sha256=")[1].strip()
    return events, content_digest, lines


def full_digest(container_line, lines):
    h = hashlib.sha256()
    h.update(container_line.encode())
    for line in lines:
        h.update(line.encode())
    return h.hexdigest()


def main():
    lib_sha = subprocess.run(["git", "-C", "/work/evio", "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
    rows = []
    for i in ("00000", "00001", "00002", "00003"):
        for comp, suffix, logname in (("none", ".v6", f"convert_{i}_none.log"),
                                      ("lz4", ".v6.lz4", f"convert_{i}_lz4.log")):
            path = f"{CORPUS}/sro_000791.evio.{i}{suffix}"
            s = summary(f"{LOGS}/{logname}")
            canon_file = f"{VALIDATE}/conv_{i}.canon" if comp == "none" else f"{VALIDATE}/lz4_{i}.canon"
            events, content_digest, lines = canon_lines(canon_file)
            records = count_records(path)
            container_line = f"container version=6 endian=le records={records}\n"
            rows.append({
                "path": path,
                "source": s["input"],
                "compression": comp,
                "tool": "evio_convert_format @ evio commit d7fd59ec (phase branch)",
                "lib_git_sha": lib_sha,
                "complete_block_events": s["complete_block_events"],
                "salvaged_events": s["salvaged_events"],
                "dropped_bytes": s["dropped_bytes"],
                "declared_tail_bytes": s["declared_tail_bytes"],
                "event_count": events,
                "records": records,
                "sha256": sha256_file(path),
                "digest_content": content_digest,
                "digest_full": full_digest(container_line, lines),
            })
            salv_file = f"{VALIDATE}/salvaged_{i}.digests"
            if comp == "none" and os.path.exists(salv_file):
                rows[-1]["salvaged_digests"] = [l.strip() for l in open(salv_file)]
            print(f"row done: {path}")

    with open(OUT, "w") as f:
        f.write("# Converted SRO corpus manifest — validated per phase0 item 6\n")
        f.write("# (counts, prefix equivalence, salvage checks, Java cross-conversion).\n")
        f.write("# Digests per the frozen CANON_FORMAT.md; striping: the four source\n")
        f.write("# files carry one run striped round-robin at frame granularity\n")
        f.write("# (frame number = file index mod 4); conversion is per stripe.\n")
        f.write(f"lib_git_sha: {lib_sha}\n")
        f.write("files:\n")
        for r in rows:
            f.write(f"  - path: {r['path']}\n")
            for k in ("source", "compression", "tool", "lib_git_sha",
                      "complete_block_events", "salvaged_events", "dropped_bytes",
                      "declared_tail_bytes", "event_count", "records", "sha256",
                      "digest_content", "digest_full"):
                f.write(f"    {k}: {r[k]}\n")
            if "salvaged_digests" in r:
                f.write("    salvaged_digests:\n")
                for line in r["salvaged_digests"]:
                    f.write(f"      - {line}\n")
    print(f"wrote {OUT}: {len(rows)} rows")


if __name__ == "__main__":
    sys.exit(main())
