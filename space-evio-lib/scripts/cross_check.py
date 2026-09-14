#!/usr/bin/env python3
"""Cross-library equivalence harness — one verdict line per cell.

Run with uv: `uv run --with omegaconf python cross_check.py --tier quick`.
Output (stdout and --out): tab-separated `id  verdict  signature` lines,
verdict in {PASS, FAIL, SKIP}. The gate ledger (gate_expected.yaml) pins
every id: FAIL signatures are hashes of normalized error/diff text, SKIP
cells verify that a documented library rejection still reproduces.

Cell kinds:
  read-full        same physical file, C++ canon vs Java canon, FULL
                   profile (CONTENT + directly-walked container line).
  read-buffer      buffer dumps, CONTENT profile via --buffer, cpp vs java.
  read-shared      C canon (SHARED profile, its only one) vs the C++
                   canon's SHARED output — or vs Java's where the C++
                   reader cannot open the file (HIPO). Files the C
                   library rejects loudly are SKIP cells whose signature
                   pins the rejection text; a segfault is a FAIL cell
                   (pinned XFAIL(F5) in the ledger).
  manifest-digest  canon digest vs the PHASE0 manifest row — the tamper
                   check that two agreeing readers cannot provide. C++
                   canon computes it where it can read; Java covers the
                   C++ holes (gzip, HIPO) and the >=4 GiB corpus (F11).

Cells derive from the golden directory listing + the scope map in
cross_check.yaml; a vanished file vanishes from the run and the ledger's
two-way diff turns red — the listing is not a silent scope.

--files + --kind override runs ad-hoc cells (gate selftest); manifest
rows are looked up by basename, so a mutated scratch copy is checked
against the original's recorded digest.
"""

import argparse
import glob
import hashlib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from omegaconf import OmegaConf

SPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def signature(text):
    """Stable failure signature: paths, addresses and volatile numbers
    normalized before hashing so a moved file or new pointer value does
    not read as a behavior change."""
    norm = re.sub(r"0x[0-9a-fA-F]+", "0xADDR", text)
    norm = re.sub(r":\d+", ":LINE", norm)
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
        self.c_canon = cfg.paths.c_canon

    def canon(self, lib, path, profile, buffer_mode=False):
        """Returns (rc, stdout, stderr). rc < 0 = killed by signal -rc."""
        if lib == "c":
            cmd = [self.c_canon, path]
        elif lib == "cpp":
            cmd = [self.cpp_canon, "--profile", profile] + (["--buffer"] if buffer_mode else []) + [path]
        else:
            cmd = [self.java, "-cp", self.cp, "EvioCanon", "--profile", profile] + (["--buffer"] if buffer_mode else []) + [path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
        return r.returncode, r.stdout, r.stderr


def compare_outputs(label_a, rc_a, out_a, err_a, label_b, rc_b, out_b, err_b):
    """PASS if both tools succeeded with identical output; FAIL otherwise,
    with a signature naming which side broke or how the outputs differ."""
    if rc_a != 0 or rc_b != 0:
        detail = []
        for label, rc, err in ((label_a, rc_a, err_a), (label_b, rc_b, err_b)):
            if rc != 0:
                detail.append(f"{label} rc={rc}: {err.strip()[:400]}")
        return "FAIL", signature("reader error\n" + "\n".join(detail))
    if out_a != out_b:
        diff = [f"{label_a}:{la} {label_b}:{lb}"
                for la, lb in zip(out_a.splitlines(), out_b.splitlines()) if la != lb][:20]
        if len(out_a.splitlines()) != len(out_b.splitlines()):
            diff.append(f"linecount {len(out_a.splitlines())} vs {len(out_b.splitlines())}")
        return "FAIL", signature("digest diff\n" + "\n".join(diff))
    return "PASS", ""


def manifest_rows(space_dir):
    """basename → {"content": digest, "full": digest} from both manifests."""
    rows = {}
    for name in ("manifest.yaml", "corpus.yaml"):
        current = None
        for line in open(os.path.join(space_dir, "golden_manifest", name)):
            stripped = line.strip()
            if stripped.startswith("- path: "):
                current = os.path.basename(stripped[len("- path: "):])
                rows[current] = {}
            elif current and stripped.startswith("digest_content: "):
                rows[current]["content"] = stripped.split(": ")[1]
            elif current and stripped.startswith("digest_full: "):
                rows[current]["full"] = stripped.split(": ")[1]
    return rows


class Harness:
    def __init__(self, cfg):
        self.cfg = cfg
        self.tools = Tools(cfg)
        self.rows = manifest_rows(SPACE)
        s = cfg.scope
        self.cpp_unreadable = set(s.cpp_unreadable)
        self.c_segfault = set(s.c_segfault)
        self.c_reject = set(s.c_reject)

    # -- cell implementations ------------------------------------------------

    def cell_read_full(self, path):
        # Sequential with fail-fast: a corpus-sized Java read costs minutes,
        # so when the C++ side already failed (F11 cells) the cell fails on
        # the C++ error alone. After a fix flips the C++ side, the Java read
        # runs and the comparison decides.
        a = self.tools.canon("cpp", path, "full")
        if a[0] != 0:
            return "FAIL", signature(f"reader error\ncpp rc={a[0]}: {a[2].strip()[:400]}")
        b = self.tools.canon("java", path, "full")
        return compare_outputs("cpp", *a, "java", *b)

    def cell_read_buffer(self, path):
        a = self.tools.canon("cpp", path, "content", buffer_mode=True)
        b = self.tools.canon("java", path, "content", buffer_mode=True)
        return compare_outputs("cpp", *a, "java", *b)

    def cell_read_shared(self, path):
        base = os.path.basename(path)
        if base in self.c_reject:
            # Documented hole: the C library must still reject loudly.
            rc, out, err = self.tools.canon("c", path, "shared")
            if rc > 0 and "error" in (out + err).lower():
                return "SKIP", signature("c loud reject\n" + (out + err).strip()[:400])
            return "FAIL", signature(f"c reject hole changed: rc={rc} out={out[:200]}")
        ref = "java" if base in self.cpp_unreadable else "cpp"
        a = self.tools.canon("c", path, "shared")
        b = self.tools.canon(ref, path, "shared")
        return compare_outputs("c", *a, ref, *b)

    def cell_write_equiv(self, path, reader, anchor):
        """A freshly written output's CONTENT digest equals the anchor —
        the golden basic_le manifest digest (same logical content)."""
        rc, out, err = self.tools.canon(reader, path, "content")
        if rc != 0:
            return "FAIL", signature(f"reader error\n{reader} rc={rc}: {err.strip()[:400]}")
        m = re.search(r"^digest CONTENT sha256=(\w+)", out, re.M)
        if not m:
            return "FAIL", signature("no digest line in canon output")
        if m.group(1) != anchor:
            return "FAIL", signature("write-equiv digest mismatch")
        return "PASS", ""

    def cell_roundtrip(self, path):
        """C++ reads the file and rewrites it (evio_rewrite); Java reads
        the rewrite; CONTENT digests of source and rewrite must agree.
        The source digest comes from the C++ canon except for the C++
        holes (gzip/HIPO), where the rewrite itself already fails."""
        out_path = os.path.join(self.cfg.paths.roundtrip_dir, "rt_" + os.path.basename(path))
        rewriter = os.path.join(self.cfg.paths.build_bin, "evio_rewrite")
        r = subprocess.run([rewriter, path, out_path], capture_output=True, text=True, timeout=7200)
        if r.returncode != 0:
            return "FAIL", signature(f"rewrite error rc={r.returncode}: {r.stderr.strip()[:400]}")
        if not os.path.exists(out_path):
            return "FAIL", signature("rewrite reported success but wrote no file")
        rc_s, out_s, err_s = self.tools.canon("cpp", path, "content")
        rc_r, out_r, err_r = self.tools.canon("java", out_path, "content")
        if rc_s != 0 or rc_r != 0:
            return "FAIL", signature(f"canon error src rc={rc_s} {err_s.strip()[:200]} rt rc={rc_r} {err_r.strip()[:200]}")
        dig_s = re.search(r"^digest CONTENT sha256=(\w+)", out_s, re.M)
        dig_r = re.search(r"^digest CONTENT sha256=(\w+)", out_r, re.M)
        if not dig_s or not dig_r or dig_s.group(1) != dig_r.group(1):
            return "FAIL", signature("roundtrip digest mismatch")
        return "PASS", ""

    def cell_manifest_digest(self, path):
        base = os.path.basename(path)
        row = self.rows.get(base)
        if not row:
            return "FAIL", signature("no manifest row for " + base)
        is_buffer = path.endswith(".dump")
        profile = "content" if is_buffer else "full"
        want = row.get("content" if is_buffer else "full") or row.get("content")
        reader = "java" if (base in self.cpp_unreadable or path.startswith(self.cfg.paths.corpus)) else "cpp"
        rc, out, err = self.tools.canon(reader, path, profile, buffer_mode=is_buffer)
        if rc != 0:
            return "FAIL", signature(f"reader error\n{reader} rc={rc}: {err.strip()[:400]}")
        m = re.search(r"^digest \w+ sha256=(\w+)", out, re.M)
        if not m:
            return "FAIL", signature("no digest line in canon output")
        if m.group(1) != want:
            return "FAIL", signature("manifest digest mismatch")
        return "PASS", ""

    # -- cell enumeration ----------------------------------------------------

    def golden_files(self):
        """Everything under cases/: the cpp/ and java/ generator dirs plus
        top-level files (v13_legacy.evio)."""
        g = self.cfg.paths.golden
        top = [f for f in glob.glob(f"{g}/cases/*") if os.path.isfile(f)]
        return sorted(glob.glob(f"{g}/cases/*/*")) + sorted(top)

    def cells(self, tier):
        """Yields (id, callable) pairs. Ids carry the case directory (cpp/
        java golden generator) so same-named files in both dirs stay
        distinct ledger entries."""
        out = []
        for path in self.golden_files():
            rel = os.path.relpath(path, self.cfg.paths.golden).replace("cases/", "")
            base = os.path.basename(path)
            if path.endswith(".dump"):
                out.append((f"harness/read-buffer/cpp-vs-java/{rel}", lambda p=path: self.cell_read_buffer(p)))
            else:
                out.append((f"harness/read-full/cpp-vs-java/{rel}", lambda p=path: self.cell_read_full(p)))
                ref = "c-vs-java" if base in self.cpp_unreadable else "c-vs-cpp"
                if base in self.c_reject:
                    ref = "c-reject"
                out.append((f"harness/read-shared/{ref}/{rel}", lambda p=path: self.cell_read_shared(p)))
                out.append((f"harness/roundtrip/{rel}", lambda p=path: self.cell_roundtrip(p)))
            out.append((f"harness/manifest-digest/{rel}", lambda p=path: self.cell_manifest_digest(p)))
        # Write equivalence: regenerate the WriterMT matrix (the writer
        # under test runs fresh each gate) and check every output's
        # CONTENT digest against the golden basic_le anchor with both
        # readers; the C tool referees the uncompressed output.
        wm_dir = self.cfg.paths.write_matrix_dir
        gen = os.path.join(self.cfg.paths.build_bin, "write_matrix")
        r = subprocess.run([gen, wm_dir], capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            out.append(("harness/write-equiv/generate", lambda rr=r: ("FAIL", signature("write_matrix rc=%d %s" % (rr.returncode, rr.stderr[:400])))))
        else:
            out.append(("harness/write-equiv/generate", lambda: ("PASS", "")))
            anchor = self.rows["basic_le.evio"]["content"]
            for path in sorted(glob.glob(wm_dir + "/wm_*.evio")):
                base = os.path.basename(path)
                for reader in ("cpp", "java"):
                    out.append((f"harness/write-equiv/read-{reader}/{base}",
                                lambda p=path, rd=reader: self.cell_write_equiv(p, rd, anchor)))
                if "_u_" in base:
                    out.append((f"harness/write-equiv/read-c/{base}", lambda p=path: self.cell_read_shared(p)))

        if tier == "full":
            for path in sorted(glob.glob(self.cfg.paths.corpus + "/*")):
                base = os.path.basename(path)
                out.append((f"harness/read-full/cpp-vs-java/corpus/{base}", lambda p=path: self.cell_read_full(p)))
                out.append((f"harness/manifest-digest/corpus/{base}", lambda p=path: self.cell_manifest_digest(p)))
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "cross_check.yaml"))
    ap.add_argument("--tier", choices=["quick", "full"], default="quick")
    ap.add_argument("--kind", choices=["read-full", "read-buffer", "read-shared", "manifest-digest"])
    ap.add_argument("--files", nargs="*", help="with --kind: run ad-hoc cells on these files (selftest)")
    ap.add_argument("--out", help="also write verdict lines to this file")
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args()

    cfg = OmegaConf.load(args.config)
    h = Harness(cfg)

    if args.files is not None:
        if not args.kind:
            sys.exit("--files requires --kind")
        fn = {"read-full": h.cell_read_full, "read-buffer": h.cell_read_buffer,
              "read-shared": h.cell_read_shared, "manifest-digest": h.cell_manifest_digest}[args.kind]
        cells = [(f"harness/{args.kind}/{os.path.basename(f)}", lambda p=f: fn(p)) for f in args.files]
    else:
        cells = h.cells(args.tier)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        verdicts = list(pool.map(lambda c: c[1](), cells))

    lines = [f"{cid}\t{v}\t{sig}" for (cid, _), (v, sig) in zip(cells, verdicts)]
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
