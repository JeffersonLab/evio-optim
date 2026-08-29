#!/usr/bin/env python3
"""Cross-library equivalence harness — emits one verdict line per cell.

Run with uv: `uv run --with omegaconf python cross_check.py --tier quick`.
Output (stdout and --out file): tab-separated `id  verdict  signature`
lines, verdict in {PASS, FAIL, SKIP}. FAIL signatures are the first 16
hex of sha256 over the normalized diff/error text, so the gate ledger
can pin an expected failure's exact shape.

Cell kinds (growing through PHASE1):
  read-full        same physical file, C++ canon vs Java canon, FULL profile.
  manifest-digest  canon FULL digest of a golden file vs its manifest row —
                   the check that catches content tampering (two readers
                   agreeing on mutated bytes still agree with each other).

--files replaces the configured file list (used by the gate selftest to
point cells at mutated scratch copies; manifest rows are looked up by
basename, so a scratch copy checks against the original's digest).
"""

import argparse
import glob
import hashlib
import os
import re
import subprocess
import sys

from omegaconf import OmegaConf


def signature(text):
    """Stable failure signature: paths, addresses and volatile numbers
    normalized before hashing so a reworded path or a new pointer value
    does not read as a behavior change."""
    norm = re.sub(r"0x[0-9a-fA-F]+", "0xADDR", text)
    norm = re.sub(r"(/[\w.+-]+)+", "/PATH", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


class Tools:
    def __init__(self, cfg):
        jdk = sorted(glob.glob(cfg.paths.jdk_glob))
        if not jdk:
            sys.exit("no JDK found under " + cfg.paths.jdk_glob)
        self.java = os.path.join(jdk[-1], "bin", "java")
        self.cp = f"{cfg.paths.java_classes}:{cfg.paths.jar}"
        self.cpp_canon = os.path.join(cfg.paths.build_bin, "evio_canon_cpp")
        self.work = cfg.paths.work_dir
        os.makedirs(self.work, exist_ok=True)

    def canon(self, lib, path, profile):
        """Returns (ok, text): canonical output or the error text."""
        if lib == "cpp":
            cmd = [self.cpp_canon, "--profile", profile, path]
        else:
            cmd = [self.java, "-cp", self.cp, "EvioCanon", "--profile", profile, path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if r.returncode != 0:
            return False, f"{lib} canon rc={r.returncode}: {r.stderr.strip()[:500]}"
        return True, r.stdout


def cell_read_full(tools, path):
    """C++ and Java read the same file to identical FULL canon output."""
    ok_c, out_c = tools.canon("cpp", path, "full")
    ok_j, out_j = tools.canon("java", path, "full")
    if not ok_c or not ok_j:
        err = (out_c if not ok_c else "") + ("\n" + out_j if not ok_j else "")
        return "FAIL", signature("reader error\n" + err)
    if out_c != out_j:
        diff = []
        for lc, lj in zip(out_c.splitlines(), out_j.splitlines()):
            if lc != lj:
                diff.append(f"cpp:{lc} java:{lj}")
                if len(diff) >= 20:
                    break
        return "FAIL", signature("digest diff\n" + "\n".join(diff))
    return "PASS", ""


def manifest_digests(space_dir):
    """basename → digest_full from the two PHASE0 manifests."""
    digests = {}
    for name in ("manifest.yaml", "corpus.yaml"):
        current = None
        for line in open(os.path.join(space_dir, "golden_manifest", name)):
            stripped = line.strip()
            if stripped.startswith("- path: "):
                current = os.path.basename(stripped[len("- path: "):])
            elif stripped.startswith("digest_full: ") and current:
                digests[current] = stripped[len("digest_full: "):]
    return digests


def cell_manifest_digest(tools, path, want):
    """Canon FULL digest of the file equals the manifest's recorded digest."""
    ok, out = tools.canon("cpp", path, "full")
    if not ok:
        return "FAIL", signature("reader error\n" + out)
    m = re.search(r"^digest FULL sha256=(\w+)", out, re.M)
    if not m:
        return "FAIL", signature("no digest line in canon output")
    if m.group(1) != want:
        return "FAIL", signature("manifest digest mismatch")
    return "PASS", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "cross_check.yaml"))
    ap.add_argument("--tier", choices=["quick", "full"], default="quick")
    ap.add_argument("--kind", choices=["read-full", "manifest-digest"], default="read-full")
    ap.add_argument("--files", nargs="*", help="override the configured file list (selftest)")
    ap.add_argument("--out", help="also write verdict lines to this file")
    args = ap.parse_args()

    cfg = OmegaConf.load(args.config)
    tools = Tools(cfg)
    space_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    if args.files is not None:
        files = args.files
    else:
        files = list(cfg.read_equiv.quick)
        if args.tier == "full":
            files += list(cfg.read_equiv.full)

    lines = []
    digests = manifest_digests(space_dir) if args.kind == "manifest-digest" else {}
    for f in files:
        path = f if f.startswith("/") else os.path.join(cfg.paths.golden, f)
        base = os.path.basename(path)
        if args.kind == "read-full":
            verdict, sig = cell_read_full(tools, path)
            lines.append(f"harness/read-full/cpp-vs-java/{base}\t{verdict}\t{sig}")
        else:
            if base not in digests:
                lines.append(f"harness/manifest-digest/{base}\tFAIL\t{signature('no manifest row')}")
                continue
            verdict, sig = cell_manifest_digest(tools, path, digests[base])
            lines.append(f"harness/manifest-digest/{base}\t{verdict}\t{sig}")

    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
